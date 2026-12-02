"""Build the Chapter 3-5 figures that have a generator (ch34_diagrams.py, ch5_diagrams.py),
plus the Chapter 4 figures kept only as Visual Paradigm SVG in vp_svg/:
generator -> XML -> fresh .vpp -> SVG -> fix_vp_svg -> PNG, as build_ch2.py does.

    python build_ch345.py                 # into assets/vp
    python build_ch345.py --png <dir>     # PNG somewhere else (preview)
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build_ch2 import export
from build_tk import HERE, SUBMISSION

CH34 = ["H3_1_bi_encoder", "H4_1_nam_lop_tri_thuc", "H4_2_pipeline_xay_kb", "H4_4_truy_xuat_lai"]
CH5 = ["H5_1_kien_truc_tac_tu", "H5_2_vong_lap_tac_tu"]
SVG_ONLY = ["H4_2_kien_truc_kb", "H4_6_kb_output_mot_trang", "H4_7_rag_noi_kb"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--png", default=str(SUBMISSION / "assets/vp"))
    args = parser.parse_args()

    tmp = Path(tempfile.gettempdir()) / "eakwp_ch345"
    shutil.rmtree(tmp, ignore_errors=True)
    for sub in ("svg", "fixed"):
        (tmp / sub).mkdir(parents=True)
    run = lambda *cmd, cwd=None: subprocess.run([sys.executable, *cmd], cwd=cwd, check=True)  # noqa: E731
    run(str(HERE / "ch34_diagrams.py"), str(tmp / "ch34.xml"))
    run(str(HERE / "ch5_diagrams.py"), cwd=tmp)                        # -> tmp/ch5.xml
    export(tmp / "ch34.xml", CH34, tmp, tmp / "svg")
    export(tmp / "ch5.xml", CH5, tmp, tmp / "svg")
    got = {svg.stem for svg in (tmp / "svg").glob("*.svg")}
    if got != set(CH34 + CH5):
        sys.exit(f"Visual Paradigm exported {sorted(got)}, expected {sorted(CH34 + CH5)}; figures unchanged.")
    for svg in (tmp / "svg").glob("*.svg"):
        shutil.copy2(svg, HERE / "vp_svg" / svg.name)
    for name in SVG_ONLY:
        shutil.copy2(HERE / "vp_svg" / f"{name}.svg", tmp / "svg" / f"{name}.svg")
    run(str(HERE / "fix_vp_svg.py"), str(tmp / "svg"), str(tmp / "fixed"), *sorted(CH34 + CH5 + SVG_ONLY))
    run(str(HERE / "svg2png.py"), str(tmp / "fixed"), args.png)


if __name__ == "__main__":
    main()
