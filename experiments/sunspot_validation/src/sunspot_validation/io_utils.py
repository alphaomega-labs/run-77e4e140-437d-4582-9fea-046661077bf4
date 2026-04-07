from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def write_csv_and_tex(df: pd.DataFrame, csv_path: Path, tex_path: Path, rename_map: dict[str, str]) -> None:
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    tex_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False)
    display_df = df.rename(columns=rename_map)
    tex_text = display_df.to_latex(index=False, float_format=lambda x: f"{x:0.4f}")
    tex_path.write_text(tex_text, encoding="utf-8")


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")


def append_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=True) + "\n")
