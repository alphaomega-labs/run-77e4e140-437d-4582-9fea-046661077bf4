from __future__ import annotations

import argparse
from pathlib import Path

from sunspot_validation.figure_audit import run_figure_audit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Rasterize figure PDFs and write readability audit report.")
    parser.add_argument("--iter-tag", type=str, required=True, help="Iteration tag, for example iter_1")
    parser.add_argument(
        "--workspace-root",
        type=Path,
        default=Path("."),
        help="Workspace root path",
    )
    return parser


def main() -> None:
    args = build_parser().parse_args()
    figure_dir = args.workspace_root / "paper" / "figures" / args.iter_tag
    output_dir = args.workspace_root / "experiments" / "sunspot_validation" / args.iter_tag / "figure_checks"
    pdf_paths = [
        figure_dir / "fig_c1_event_dynamics.pdf",
        figure_dir / "fig_c2_lattice_heatmap.pdf",
        figure_dir / "fig_c3_calibration_utility.pdf",
    ]
    run_figure_audit(pdf_paths=pdf_paths, output_path=output_dir / "figure_readability_report.json")


if __name__ == "__main__":
    main()
