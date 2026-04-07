from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FigureAuditResult:
    pdf_path: str
    png_path: str
    status: str
    size_bytes: int
    message: str


def rasterize_pdf(pdf_path: Path, png_path: Path) -> FigureAuditResult:
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["pdftoppm", "-singlefile", "-png", str(pdf_path), str(png_path.with_suffix(""))]
    proc = subprocess.run(cmd, check=False, capture_output=True, text=True)
    if proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "pdftoppm failed").strip()
        return FigureAuditResult(
            pdf_path=str(pdf_path),
            png_path=str(png_path),
            status="fail",
            size_bytes=0,
            message=msg,
        )

    if not png_path.exists():
        return FigureAuditResult(
            pdf_path=str(pdf_path),
            png_path=str(png_path),
            status="fail",
            size_bytes=0,
            message="Expected rasterized PNG was not created.",
        )

    size_bytes = png_path.stat().st_size
    if size_bytes < 50_000:
        return FigureAuditResult(
            pdf_path=str(pdf_path),
            png_path=str(png_path),
            status="warn",
            size_bytes=size_bytes,
            message="Rasterized PNG is unusually small; inspect labels/legends manually.",
        )

    return FigureAuditResult(
        pdf_path=str(pdf_path),
        png_path=str(png_path),
        status="pass",
        size_bytes=size_bytes,
        message="Rasterized successfully.",
    )


def run_figure_audit(pdf_paths: list[Path], output_path: Path) -> list[FigureAuditResult]:
    results: list[FigureAuditResult] = []
    for pdf_path in pdf_paths:
        png_path = output_path.parent / f"{pdf_path.stem}.png"
        results.append(rasterize_pdf(pdf_path=pdf_path, png_path=png_path))

    output = {
        "report_type": "figure_readability_audit",
        "results": [r.__dict__ for r in results],
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    return results
