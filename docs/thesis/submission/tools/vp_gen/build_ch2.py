"""Build the Chapter 2 figures changed by the microservice split (ADR 0015):
generator -> XML -> fresh .vpp -> SVG -> fix_vp_svg -> PNG, as build_tk.py does.

    python build_ch2.py                 # the figures listed below into assets/vp
    python build_ch2.py --png <dir>     # PNG somewhere else (preview)

Needs Visual Paradigm CE 18.x (headless command line) and Edge for svg2png.py.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from build_tk import HERE, SUBMISSION, vp

# generator, its output, and the diagrams of it that this build exports
CH2 = ["H2_1_kien_truc_microservice", "H2_2_phan_ra_chuc_nang", "H2_3_use_case_tong_quan",
       "H2_4_uc_xac_thuc_nguoi_dung", "H2_5_uc_quan_ly_tai_lieu", "H2_6_uc_nap_tai_lieu", "H2_5b_uc_quan_tri_tai_lieu", "H2_7_uc_hoi_dap_tim_kiem",
       "H2_8_uc_giam_sat_tri_thuc", "H2_8b_uc_van_phong", "H2_12_hoat_dong_vong_doi_phien_ban", "H2_14_erd_postgresql",
       "H2_14b_erd_workplace"]
EXTRA = ["TK_trien_khai", "HD_dang_nhap", "HD_tai_len_nap", "HD_hoi_dap", "HD_tim_kiem", "HD_xoa_tai_lieu",
         "HD_quan_ly_nguoi_dung", "HD_nghi_phep", "TT_phien_ban", "TT_nhiem_vu_nap", "TT_don_nghi", "TT_yeu_cau_it",
         "CSDL_qdrant_redis"]
SEQUENCES = ["H2_9_tuan_tu_dang_nhap", "H2_10_tuan_tu_tai_len_nap", "H2_11_tuan_tu_hoi_dap",
             "SQ_quan_ly_nguoi_dung", "SQ_phien_ban_moi", "SQ_thu_lai_nap_lai", "SQ_tim_kiem", "SQ_xoa_tai_lieu",
             "SQ_nghi_phep", "SQ_yeu_cau_it"]


def export(xml: Path, diagrams: list[str], work: Path, svg_dir: Path) -> None:
    """Import into a fresh project and export every diagram ("*" in a list file: the
    Java launcher would expand a bare * into file names), then keep the wanted ones.
    Exporting by name finds the diagrams of ch2.xml but not those of ch2_extra.xml
    or of the sequence files, so it is not used."""
    project = work / (xml.stem + ".vpp")
    names = work / "all_diagrams.txt"
    names.write_text("*\n", encoding="utf-8")
    out = work / ("all_" + xml.stem)
    out.mkdir(exist_ok=True)
    vp("com.vp.cmd.ImportXML", "-project", str(project), "-file", str(xml))
    vp("com.vp.cmd.ExportDiagramImage", "-project", str(project), "-out", str(out),
       "-diagram", "@" + str(names), "-type", "svg")
    for name in diagrams:
        if (out / f"{name}.svg").exists():
            shutil.copy2(out / f"{name}.svg", svg_dir / f"{name}.svg")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--png", default=str(SUBMISSION / "assets/vp"))
    args = parser.parse_args()

    tmp = Path(tempfile.gettempdir()) / "eakwp_ch2"
    shutil.rmtree(tmp, ignore_errors=True)
    for sub in ("svg", "fixed", "seq"):
        (tmp / sub).mkdir(parents=True)

    run = lambda *cmd, cwd=None: subprocess.run([sys.executable, *cmd], cwd=cwd, check=True)  # noqa: E731
    run(str(HERE / "ch2_diagrams.py"), cwd=tmp)                       # -> tmp/ch2.xml
    run(str(HERE / "ch2_extra.py"), str(tmp / "ch2_extra.xml"))
    run(str(HERE / "seq_specs.py"), str(tmp / "seq"))

    export(tmp / "ch2.xml", CH2, tmp, tmp / "svg")
    export(tmp / "ch2_extra.xml", EXTRA, tmp, tmp / "svg")
    for name in SEQUENCES:                                            # one project per sequence diagram
        export(tmp / "seq" / f"{name}.xml", [name], tmp, tmp / "svg")

    wanted = set(CH2 + EXTRA + SEQUENCES)
    got = {svg.stem for svg in (tmp / "svg").glob("*.svg")}
    if got != wanted:
        sys.exit(f"Visual Paradigm exported {sorted(got)}, expected {sorted(wanted)}; figures unchanged.")
    for svg in (tmp / "svg").glob("*.svg"):
        shutil.copy2(svg, HERE / "vp_svg" / svg.name)
    run(str(HERE / "fix_vp_svg.py"), str(tmp / "svg"), str(tmp / "fixed"), *sorted(wanted))
    run(str(HERE / "svg2png.py"), str(tmp / "fixed"), args.png)


if __name__ == "__main__":
    main()
