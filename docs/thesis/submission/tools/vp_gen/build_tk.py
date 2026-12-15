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


def record_sizes(svg_dir: Path) -> None:
    """The class boxes as Visual Paradigm fitted them, for tk_design.py's next layout."""
    import json
    from fix_vp_svg import Diagram
    import tk_design
    sizes = tk_design._sizes()
    for svg in [*svg_dir.glob("TK*.svg"), *svg_dir.glob("PT*.svg")]:
        seen, out = {}, {}
        for s in Diagram(svg).shapes:
            if s.kind == "Class" and s.box is not None:
                k = seen.get(s.name, 0)
                seen[s.name] = k + 1
                out[f"{s.name}#{k}"] = [round(s.box.w), round(s.box.h)]
        sizes[svg.stem] = out
    tk_design.SIZES.write_text(json.dumps(sizes, indent=1, sort_keys=True), encoding="utf-8")


def check_routes(xml: Path, svg_dir: Path, routed=None) -> None:
    """Visual Paradigm sometimes drops a bend of a routed connector and pulls its end to a
    corner of the class: put back the route of every connector of a routed diagram whose
    bends are not all in the exported drawing; report those that cannot be redrawn."""
    import math
    import re
    import statistics
    from fix_vp_svg import DESIGN_ROUTED, Diagram, get_tr, model_lines, restore_route, set_tr
    text = xml.read_text(encoding="utf-8")
    for block in re.findall(r'<Diagram [^>]*name="([^"]+)"[^>]*>(.*?)</Diagram>', text, re.S):
        name, body = block
        if name not in (routed or DESIGN_ROUTED) or not (svg_dir / f"{name}.svg").exists():
            continue
        ours = [[(int(x), int(y)) for x, y in re.findall(r'<Point x="(-?\d+)" y="(-?\d+)"/>', pts)]
                for pts in re.findall(r"<Points>(.*?)</Points>", body)]
        d = Diagram(svg_dir / f"{name}.svg")
        drawn = [[k.segments()[0][0]] + [q for _, q in k.segments()] for k in d.conns]
        dx = statistics.median(o[0][0] - v[0][0] for o, v in zip(ours, drawn))
        dy = statistics.median(o[0][1] - v[0][1] for o, v in zip(ours, drawn))

        def straight(o):
            """The axis that keeps its value along a line drawn as one straight run, else None."""
            return next((i for i in (0, 1) if len(o) == 3 and o[0][i] == o[2][i]), None)

        def off_by(o, k):
            """How far a straight line stands from its place: Visual Paradigm moves some to the top of a class."""
            i = straight(o)
            p, q = max(k.segments(), key=lambda g: math.dist(*g))      # the shaft, not the head
            return (o[0][i] - (dx, dy)[i]) - (p[i] + q[i]) / 2

        def moved(o, v, k):
            if straight(o) is not None:
                return abs(off_by(o, k)) > 3
            return any(all(abs(p[0] - q[0] - dx) > 2 or abs(p[1] - q[1] - dy) > 2 for q in v) for p in o[1:-1])
        bad = [(o, k) for o, v, k in zip(ours, drawn, d.conns) if moved(o, v, k)]
        arrow = {id(k): m.get("arrow") for k, m in model_lines(d)} if bad else {}
        for o, k in bad:
            if restore_route(k, [(x - dx, y - dy) for x, y in o], arrow[id(k)]):
                print(f"route put back in {name}: {o}")
            elif straight(o) is not None:           # a line with a diamond: the whole of it moves
                t, by = list(get_tr(k.g) or (0.0, 0.0)), off_by(o, k)
                t[straight(o)] += by
                set_tr(k.g, *t)
                print(f"line moved by {by:.0f} px in {name}: {o}")
            else:
                print(f"ROUTE LOST in {name}: {o}", file=sys.stderr)
        if bad:
            d.write(svg_dir / f"{name}.svg")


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

    record_sizes(tmp / "svg")
    check_routes(tmp / "tk.xml", tmp / "svg")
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
