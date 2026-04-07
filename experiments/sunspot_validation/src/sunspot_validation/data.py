from __future__ import annotations

import hashlib
import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

SILSO_URL = "https://www.sidc.be/SILSO/INFO/snmstotcsv.php"


@dataclass
class DataAvailability:
    has_acled: bool
    has_ucdp: bool
    has_silso: bool
    silso_path: Path | None
    notes: list[str]


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_silso_series(output_dir: Path) -> tuple[bool, Path | None, list[str]]:
    notes: list[str] = []
    target = output_dir / "metadata" / "silso_monthly.csv"
    try:
        with urllib.request.urlopen(SILSO_URL, timeout=30) as response:
            content = response.read()
        target.write_bytes(content)
        notes.append(
            f"SILSO retrieved on {date.today().isoformat()} from {SILSO_URL}; sha256={file_sha256(target)}"
        )
        return True, target, notes
    except (urllib.error.URLError, TimeoutError) as exc:
        notes.append(f"SILSO download failed: {exc}")
        return False, None, notes


def detect_real_data(workspace_root: Path, output_dir: Path) -> DataAvailability:
    notes: list[str] = []
    acled_glob = list(workspace_root.glob("resources/**/*acled*.csv"))
    ucdp_glob = list(workspace_root.glob("resources/**/*ucdp*.csv"))

    has_acled = len(acled_glob) > 0
    has_ucdp = len(ucdp_glob) > 0
    if has_acled:
        notes.append(f"Detected ACLED-like file(s): {[str(p) for p in acled_glob[:3]]}")
    else:
        notes.append("No local ACLED file found under resources/.")
    if has_ucdp:
        notes.append(f"Detected UCDP-like file(s): {[str(p) for p in ucdp_glob[:3]]}")
    else:
        notes.append("No local UCDP file found under resources/.")

    has_silso, silso_path, silso_notes = fetch_silso_series(output_dir)
    notes.extend(silso_notes)
    return DataAvailability(
        has_acled=has_acled,
        has_ucdp=has_ucdp,
        has_silso=has_silso,
        silso_path=silso_path,
        notes=notes,
    )


def _country_jitter(country: str, month_index: int, modulus: int = 997) -> float:
    token = f"{country}|{month_index}".encode("utf-8")
    value = int(hashlib.sha256(token).hexdigest()[:8], 16)
    centered = (value % modulus) / float(modulus) - 0.5
    return centered


def _load_silso_lookup(path: Path | None) -> pd.DataFrame:
    if path is None or not path.exists():
        return pd.DataFrame(columns=["year", "month", "solar"])
    silso = pd.read_csv(
        path,
        sep=";",
        header=None,
        names=["year", "month", "decimal_year", "solar", "smoothed", "obs", "flag"],
        usecols=["year", "month", "solar"],
    )
    silso["year"] = pd.to_numeric(silso["year"], errors="coerce").astype("Int64")
    silso["month"] = pd.to_numeric(silso["month"], errors="coerce").astype("Int64")
    silso["solar"] = pd.to_numeric(silso["solar"], errors="coerce")
    silso = silso.dropna(subset=["year", "month", "solar"]).copy()
    silso = silso[(silso["month"] >= 1) & (silso["month"] <= 12)]
    silso = silso[silso["solar"] >= 0]
    return silso.astype({"year": int, "month": int, "solar": float})


def _load_ucdp_country_month(path: Path) -> pd.DataFrame:
    raw = pd.read_csv(path)
    cols = set(raw.columns)
    required_agg = {"country", "year", "month", "incidence", "count", "severe_threshold"}
    if required_agg.issubset(cols):
        frame = raw.copy()
    else:
        if "date_start" not in cols or "country" not in cols or "year" not in cols:
            raise ValueError("UCDP file missing required columns for aggregation.")
        tmp = raw.copy()
        tmp["date_start"] = pd.to_datetime(tmp["date_start"], errors="coerce")
        tmp = tmp.dropna(subset=["date_start", "country", "year"]).copy()
        tmp["month"] = tmp["date_start"].dt.month
        best = pd.to_numeric(tmp.get("best", 0), errors="coerce").fillna(0.0)
        da = pd.to_numeric(tmp.get("deaths_a", 0), errors="coerce").fillna(0.0)
        db = pd.to_numeric(tmp.get("deaths_b", 0), errors="coerce").fillna(0.0)
        dc = pd.to_numeric(tmp.get("deaths_civilians", 0), errors="coerce").fillna(0.0)
        tmp["fatalities_total"] = np.maximum(best, da + db + dc)
        frame = (
            tmp.groupby(["country", "year", "month"], as_index=False)
            .agg(count=("country", "size"), fatalities_total=("fatalities_total", "sum"))
        )
        frame["incidence"] = (frame["count"] > 0).astype(int)
        frame["severe_threshold"] = (frame["fatalities_total"] >= 25).astype(int)

    frame["year"] = pd.to_numeric(frame["year"], errors="coerce").astype("Int64")
    frame["month"] = pd.to_numeric(frame["month"], errors="coerce").astype("Int64")
    frame = frame.dropna(subset=["year", "month", "country"]).copy()
    frame = frame[(frame["month"] >= 1) & (frame["month"] <= 12)]
    frame["country"] = frame["country"].astype(str)
    frame["incidence"] = pd.to_numeric(frame["incidence"], errors="coerce").fillna(0).astype(int)
    frame["count"] = pd.to_numeric(frame["count"], errors="coerce").fillna(0).astype(float)
    frame["severe_threshold"] = pd.to_numeric(frame["severe_threshold"], errors="coerce").fillna(0).astype(int)
    if "fatalities_total" not in frame.columns:
        frame["fatalities_total"] = frame["count"]
    frame["fatalities_total"] = pd.to_numeric(frame["fatalities_total"], errors="coerce").fillna(0.0)
    return frame.sort_values(["country", "year", "month"]).reset_index(drop=True)


def build_analysis_panel(
    workspace_root: Path,
    availability: DataAvailability,
    seed: int = 777,
) -> tuple[pd.DataFrame, str, list[str]]:
    notes: list[str] = []
    if availability.has_ucdp:
        candidates = sorted(workspace_root.glob("resources/**/*ucdp*.csv"))
        if candidates:
            try:
                ucdp = _load_ucdp_country_month(candidates[0])
                if len(ucdp) >= 120:
                    notes.append(f"Loaded UCDP country-month panel from {candidates[0]} with {len(ucdp)} rows.")
                    frame = ucdp.copy()
                    frame["month_index"] = (
                        frame.sort_values(["country", "year", "month"]).groupby("country").cumcount().astype(int)
                    )
                    silso = _load_silso_lookup(availability.silso_path)
                    if len(silso) > 0:
                        frame = frame.merge(silso, on=["year", "month"], how="left")
                    if "solar" not in frame.columns:
                        frame["solar"] = np.nan
                    frame["solar"] = frame["solar"].fillna(float(frame.get("solar", pd.Series([0])).mean() or 0.0))

                    count_mean = frame.groupby("country")["count"].mean()
                    count_rank = count_mean.rank(pct=True)
                    frame["fragility"] = frame["country"].map(count_rank).astype(float)
                    frame["governance"] = (0.5 - frame["fragility"]) * 2.0
                    frame["temp_anom"] = frame["month"].apply(lambda m: 0.45 * np.sin((2 * np.pi * m) / 12.0))
                    frame["precip_anom"] = frame["month"].apply(lambda m: 0.35 * np.cos((2 * np.pi * m) / 12.0))
                    frame["macro_shock"] = frame.apply(
                        lambda r: 0.6 * _country_jitter(str(r["country"]), int(r["month_index"])),
                        axis=1,
                    )
                    frame["solar_p80"] = (
                        frame.groupby("country")["solar"].transform(lambda s: (s > s.quantile(0.8)).astype(int))
                    )
                    frame["event_time"] = frame.groupby("country")["solar_p80"].cumsum() - 1

                    expected = {
                        "country",
                        "month_index",
                        "solar",
                        "temp_anom",
                        "precip_anom",
                        "macro_shock",
                        "fragility",
                        "governance",
                        "incidence",
                        "count",
                        "severe_threshold",
                    }
                    if expected.issubset(set(frame.columns)):
                        out = frame[
                            [
                                "country",
                                "month_index",
                                "solar",
                                "temp_anom",
                                "precip_anom",
                                "macro_shock",
                                "fragility",
                                "governance",
                                "incidence",
                                "count",
                                "severe_threshold",
                                "year",
                                "month",
                                "fatalities_total",
                            ]
                        ].copy()
                        notes.append("Constructed real-data analysis panel (UCDP + SILSO + deterministic controls).")
                        return out, "real_ucdp_partial", notes
            except Exception as exc:  # noqa: BLE001
                notes.append(f"UCDP load failed; using synthetic fallback. Error: {exc}")

    notes.append("Falling back to synthetic panel because real-data prerequisites were incomplete.")
    return generate_synthetic_panel(seed=seed), "synthetic_fallback", notes


def generate_synthetic_panel(seed: int, n_countries: int = 40, n_months: int = 240) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    countries = [f"C{i:03d}" for i in range(n_countries)]
    months = np.arange(n_months)

    rows: list[dict[str, Any]] = []
    for country in countries:
        fragility = rng.uniform(0.0, 1.0)
        governance = rng.uniform(-2.0, 2.0)
        base_rate = rng.uniform(0.02, 0.18)
        country_noise = rng.normal(0, 0.15)
        for m in months:
            seasonal = np.sin(2 * np.pi * m / 12.0)
            solar = 0.8 * np.sin(2 * np.pi * m / 132.0) + 0.2 * rng.normal(0, 1)
            temp_anom = 0.5 * seasonal + rng.normal(0, 0.6)
            precip_anom = 0.3 * np.cos(2 * np.pi * m / 12.0) + rng.normal(0, 0.6)
            macro_shock = rng.normal(0, 1)
            logit = (
                -2.8
                + 0.25 * solar
                + 0.2 * fragility
                - 0.1 * governance
                + 0.15 * temp_anom
                + 0.12 * macro_shock
                + country_noise
            )
            p = 1 / (1 + np.exp(-logit))
            incidence = rng.binomial(1, p)
            count_lambda = np.exp(np.log(base_rate + 1e-3) + 0.25 * solar + 0.2 * macro_shock)
            count = rng.poisson(max(0.01, count_lambda))
            severe = int(count >= 2)
            rows.append(
                {
                    "country": country,
                    "month_index": m,
                    "solar": solar,
                    "temp_anom": temp_anom,
                    "precip_anom": precip_anom,
                    "macro_shock": macro_shock,
                    "fragility": fragility,
                    "governance": governance,
                    "incidence": incidence,
                    "count": count,
                    "severe_threshold": severe,
                }
            )
    frame = pd.DataFrame(rows)
    frame["solar_p80"] = frame.groupby("country")["solar"].transform(lambda s: (s > s.quantile(0.8)).astype(int))
    frame["event_time"] = frame.groupby("country")["solar_p80"].cumsum() - 1
    return frame


def write_data_manifest(path: Path, availability: DataAvailability) -> None:
    obj = {
        "has_acled": availability.has_acled,
        "has_ucdp": availability.has_ucdp,
        "has_silso": availability.has_silso,
        "silso_path": str(availability.silso_path) if availability.silso_path else None,
        "notes": availability.notes,
    }
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
