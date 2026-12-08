"""Build the class diagrams: tk_diagrams.py -> XML -> fresh .vpp -> SVG -> PNG, and the
editable project assets/vp/du_an/EAKWP_lop_phan_tich_thiet_ke.vpp laid out as the PNGs.

    python build_tk.py                 # all PT_* and TK2_* figures into assets/vp
    python build_tk.py --only TK2_2    # one figure
    python build_tk.py --png <dir>     # PNG somewhere else (preview)

Needs Visual Paradigm CE 18.x (headless command line) and Edge for svg2png.py.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SUBMISSION = HERE.parents[1]
# Any installed Visual Paradigm CE (18.0 and 18.1 both work), newest first.
VP = max(Path(r"C:\Program Files").glob("Visual Paradigm CE *"), default=Path(r"C:\Program Files\Visual Paradigm CE 18.1"))
# Editable Visual Paradigm projects, laid out as the printed figures (vp_writeback.py).
PROJECTS = SUBMISSION / "assets/vp/du_an"


def vp(command: str, *args: str) -> None:
    """Run a VP command-line tool from its bin directory (it resolves paths from there)."""
    if not (VP / "jre/bin/java.exe").exists():
        sys.exit(f"Visual Paradigm not found at {VP}")
    result = subprocess.run(
        [str(VP / "jre/bin/java.exe"), "-cp", r"..\lib\*;..\ormlib\*", command, *args],
        cwd=VP / "bin", capture_output=True, text=True, errors="replace",
    )
    bad = [line for line in (result.stdout + result.stderr).splitlines()
           if any(word in line for word in ("Exception", "CommunityExpired", "not found"))]
    if any("CommunityExpired" in line or "Community expired" in line for line in (result.stdout + result.stderr).splitlines()):
        sys.exit("Visual Paradigm Community licence expired: open Visual Paradigm once and renew the free key.")
    if bad:
        print("VP warning:", *bad[:3], sep="\n  ", file=sys.stderr)


def verify_or_stop() -> None:
    """Every build first checks the diagrams against the code (verify_diagrams.py) and stops on a mismatch."""
    if subprocess.run([sys.executable, str(HERE / "verify_diagrams.py")]).returncode != 0:
        sys.exit("diagrams differ from the code: fix them (the code is right) before building")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--only", default="")
    parser.add_argument("--png", default=str(SUBMISSION / "assets/vp"))
    args = parser.parse_args()
    verify_or_stop()

    tmp = Path(tempfile.gettempdir()) / "eakwp_tk"
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "svg").mkdir(parents=True)
    (tmp / "fixed").mkdir()

    subprocess.run([sys.executable, str(HERE / "tk_diagrams.py"), str(tmp / "tk.xml"), str(tmp / "names.txt")],
                   check=True)
    # A fresh project (class names must not clash with the Chapter 2 project), built
    # in the temp folder, only to export the figures.
    fresh = tmp / "tk.vpp"
    vp("com.vp.cmd.ImportXML", "-project", str(fresh), "-file", str(tmp / "tk.xml"))
    vp("com.vp.cmd.ExportDiagramImage", "-project", str(fresh), "-out", str(tmp / "svg"),
       "-diagram", "@" + str(tmp / "names.txt"), "-type", "svg")
    if not any((tmp / "svg").glob("*.svg")):
        sys.exit("Visual Paradigm exported no diagram; the project and figures are unchanged.")

    for svg in (tmp / "svg").glob("*.svg"):
        if svg.stem.startswith(args.only):
            shutil.copy2(svg, HERE / "vp_svg" / svg.name)
    prefixes = [args.only] if args.only else ["TK2_", "TK3_", "PT_"]
    subprocess.run([sys.executable, str(HERE / "fix_vp_svg.py"), str(tmp / "svg"), str(tmp / "fixed"), *prefixes,
                    "--record", str(tmp / "layout.json")], check=True)
    subprocess.run([sys.executable, str(HERE / "svg2png.py"), str(tmp / "fixed"), args.png], check=True)
    from vp_writeback import save_projects
    save_projects({"EAKWP_lop_phan_tich_thiet_ke": tmp / "tk.xml"}, tmp / "layout.json", PROJECTS, tmp / "editable")


if __name__ == "__main__":
    main()
