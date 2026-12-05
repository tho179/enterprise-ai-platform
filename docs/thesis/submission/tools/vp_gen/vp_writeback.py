"""Write the layout of the printed figures back into the Visual Paradigm XML.

fix_vp_svg.py moves shapes, enlarges text, re-routes connectors and leaves notes out of the
SVG that Visual Paradigm exported, so a project imported from the generator's XML does not
look like the figure in the thesis. Visual Paradigm keeps the XML ids in the SVG
(model-id="shape-<model id>", "connector-<model id>": the id of the model element a
shape or connector shows), so the final position of every shape and
connector can be put back into the XML; a project imported from the patched XML then opens
in Visual Paradigm the way the figure is printed, and can be edited there.

    # 1. fix_vp_svg.py records the layout of each diagram it finishes
    python fix_vp_svg.py <svg_in> <svg_out> [names...] --record layout.json
    # 2. patch the XML the diagrams were imported from
    python vp_writeback.py <in.xml> layout.json <out.xml>
    # 3. compare a re-export of the patched project with the printed figures
    python vp_writeback.py --check layout.json <exported_svg_dir>
"""
from __future__ import annotations

import json
import math
import shutil
import statistics
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

NS = "http://www.visual-paradigm.com/product/vpuml/modelexporter"
ET.register_namespace("", NS)


def _q(tag):
    return f"{{{NS}}}{tag}"


def _id(group, prefix):
    mid = group.get("model-id") or ""
    return mid[len(prefix):] if mid.startswith(prefix) else None


def _box(b):
    return [round(b.x0, 2), round(b.y0, 2), round(b.x1, 2), round(b.y1, 2)] if b else None


def _font(shape):
    sizes = [size for el, ox, oy, size, w in shape.texts() if (el.text or "").strip()]
    return max(sizes) if sizes else None


def _polyline(conn):
    pts = []
    for p, q in conn.segments():
        if not pts or math.dist(pts[-1], p) > 0.5:
            pts.append(p)
        pts.append(q)
    return [[round(x, 2), round(y, 2)] for x, y in pts]


class Recorder:
    """fix_vp_svg hook: record every finished diagram (before finalize) into a JSON file."""

    def __init__(self, path: Path):
        self.path = path
        self.data: dict = {}
        path.write_text("{}", encoding="utf-8")

    def __call__(self, d):
        import fix_vp_svg as fx
        raw = fx.Diagram(d.path)            # the diagram as Visual Paradigm exported it
        rec = {"raw": {}, "raw_font": {}, "final": {}, "font": {}, "caption": {}, "conns": {}, "dropped": []}
        for s in raw.shapes:
            sid = _id(s.g, "shape-")
            if sid:
                rec["raw"][sid] = _box(s.box)
                rec["raw_font"][sid] = _font(s)
        kept = set()
        for s in d.shapes:
            sid = _id(s.g, "shape-")
            if sid:
                kept.add(sid)
                rec["final"][sid] = _box(s.box)
                rec["font"][sid] = _font(s)
                if s.caption is not None:      # an actor's name, drawn below it
                    rec["caption"][sid] = _box(d.group_box(s.caption))
        rec["dropped"] = sorted(set(rec["raw"]) - kept)
        for c in d.conns:
            cid = _id(c.g, "connector-")
            if cid:
                label = d.group_box(c.label) if c.label is not None else None
                rec["conns"][cid] = {"points": _polyline(c), "label": _box(label)}
        self.data[d.path.stem] = rec
        self.path.write_text(json.dumps(self.data, ensure_ascii=False), encoding="utf-8")


def _offset(rec, shapes):
    """XML coordinates minus SVG coordinates, from the shapes as VP exported them."""
    dx, dy = [], []
    for sid, b in rec["raw"].items():
        el = shapes.get(sid)
        if el is not None and b:
            dx.append(float(el.get("x")) - b[0])
            dy.append(float(el.get("y")) - b[1])
    return (statistics.median(dx), statistics.median(dy)) if dx else (0.0, 0.0)


def patch(xml_in: Path, layout: dict, xml_out: Path, font_name: str | None = "Times New Roman") -> list[str]:
    tree = ET.parse(xml_in)
    root = tree.getroot()
    done = []
    for diagram in root.iter(_q("Diagram")):
        rec = layout.get(diagram.get("name"))
        if rec is None:
            continue
        # keyed by model element; an element drawn twice in one diagram is left as it is
        shapes, parent, seen = {}, {}, set()
        for holder in diagram.iter():
            for child in holder:
                if child.tag == _q("Shape"):
                    mid = child.get("model")
                    if mid in seen:
                        shapes.pop(mid, None)
                    else:
                        seen.add(mid)
                        shapes[mid] = child
                        parent[mid] = holder
        ox, oy = _offset(rec, shapes)
        for sid, fb in rec["final"].items():
            el, rb = shapes.get(sid), rec["raw"].get(sid)
            if el is None or not fb or not rb:
                continue
            if _fits(el):   # VP sized it to its text on import: the XML size was only a guess
                w, h = fb[2] - fb[0], fb[3] - fb[1]
            else:
                w = float(el.get("width")) + (fb[2] - fb[0]) - (rb[2] - rb[0])
                h = float(el.get("height")) + (fb[3] - fb[1]) - (rb[3] - rb[1])
            # move each shape by its own shift: the SVG box is not always the whole shape
            # (a lifeline's box is only its icon), so XML x - SVG x differs from shape to shape
            mx, my = round(fb[0] - rb[0]), round(fb[1] - rb[1])
            el.set("x", str(round(float(el.get("x")) + mx)))
            el.set("y", str(round(float(el.get("y")) + my)))
            cap = el.find(_q("Caption"))
            if cap is not None and cap.get("side") == "None":     # caption in diagram coordinates
                cb = rec.get("caption", {}).get(sid)
                if cb:
                    cw = max(float(cap.get("width")), cb[2] - cb[0] + 8)
                    cap.set("x", str(round((cb[0] + cb[2]) / 2 + ox - cw / 2)))
                    cap.set("y", str(round(cb[1] + oy - 2)))
                    cap.set("width", str(round(cw)))
                else:
                    cap.set("x", str(round(float(cap.get("x")) + mx)))
                    cap.set("y", str(round(float(cap.get("y")) + my)))
            el.set("width", str(max(1, round(w))))
            el.set("height", str(max(1, round(h))))
            font = el.find(_q("ElementFont"))
            new, old = rec["font"].get(sid), rec["raw_font"].get(sid)
            if font is not None and new and old and abs(new - old) > 0.1:
                font.set("size", str(round(new)))
        # notes the printed figure leaves out, and connectors attached to them
        by_id = {el.get("id"): el for el in diagram.iter(_q("Shape"))}
        gone_models = {sid for sid in rec["dropped"] if sid in shapes}
        gone = {shapes[m].get("id") for m in gone_models}
        for m in gone_models:
            parent[m].remove(shapes[m])
        conns = diagram.find(_q("Connectors"))
        for c in list(conns if conns is not None else []):
            if c.get("from") in gone or c.get("to") in gone:
                conns.remove(c)
                continue
            r = rec["conns"].get(c.get("model"))
            if not r or len(r["points"]) < 2:
                continue
            pts = [(round(x + ox), round(y + oy)) for x, y in r["points"]]
            # VP draws a connector from its "from" shape: put the points in that order
            ends = [by_id.get(c.get("from")), by_id.get(c.get("to"))]
            if all(e is not None for e in ends):
                centre = [(float(e.get("x")) + float(e.get("width")) / 2, float(e.get("y")) + float(e.get("height")) / 2) for e in ends]
                forward = math.dist(pts[0], centre[0]) + math.dist(pts[-1], centre[1])
                if forward > math.dist(pts[0], centre[1]) + math.dist(pts[-1], centre[0]):
                    pts.reverse()
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            c.set("x", str(min(xs)))
            c.set("y", str(min(ys)))
            c.set("width", str(max(1, max(xs) - min(xs))))
            c.set("height", str(max(1, max(ys) - min(ys))))
            points = c.find(_q("Points"))
            if points is not None:
                for p in list(points):
                    points.remove(p)
                for x, y in pts:
                    ET.SubElement(points, _q("Point"), {"x": str(x), "y": str(y)})
            cap = c.find(_q("Caption"))
            if cap is not None and r["label"]:
                lb = r["label"]
                cap.set("x", str(round(lb[0] + ox)))
                cap.set("y", str(round(lb[1] + oy)))
                cap.set("width", str(max(20, round(lb[2] - lb[0]) + 8)))
                cap.set("height", str(max(16, round(lb[3] - lb[1]) + 4)))
        _keep_on_canvas(diagram)
        if font_name:   # the thesis prints every figure in Times New Roman
            for f in diagram.iter(_q("ElementFont")):
                f.set("name", font_name)
            # a class keeps requestFitSize: VP fits it around the narrower Times New Roman text, so
            # it opens a little smaller than printed, same top-left corner (turning fitting off
            # makes VP draw boundary/control/entity classes as empty boxes)
        done.append(diagram.get("name"))
    tree.write(xml_out, encoding="UTF-8", xml_declaration=True)
    return done


def _fits(shape) -> bool:
    props = shape.find(_q("DiagramElementProperties"))
    return props is not None and any(p.get("name") == "requestFitSize" and p.get("value") == "true"
                                     for p in props.findall(_q("BooleanProperty")))


def _keep_on_canvas(diagram, margin=20):
    """The new layout may reach left of or above the origin (fix_vp_svg puts actors further
    out); move the whole diagram so that nothing is cut off when VP exports or prints it."""
    xs, ys = [], []
    for el in diagram.iter():
        if el.tag in (_q("Shape"), _q("Connector"), _q("Point")) or (el.tag == _q("Caption") and el.get("side") == "None"):
            if el.get("x") is not None:
                xs.append(float(el.get("x")))
                ys.append(float(el.get("y")))
    if not xs:
        return
    dx, dy = max(0.0, margin - min(xs)), max(0.0, margin - min(ys))
    if not dx and not dy:
        return
    for el in diagram.iter():
        if el.tag in (_q("Shape"), _q("Connector"), _q("Point")) or (el.tag == _q("Caption") and el.get("side") == "None"):
            if el.get("x") is not None:
                el.set("x", str(round(float(el.get("x")) + dx)))
                el.set("y", str(round(float(el.get("y")) + dy)))


def save_projects(xmls: dict[str, Path], layout_json: Path, out_dir: Path, work: Path) -> None:
    """Patch each generator XML with the printed layout and import it into a fresh project
    out_dir/<name>.vpp, the file to open in Visual Paradigm to edit those diagrams."""
    from build_tk import vp
    layout = json.loads(layout_json.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    for name, xml in xmls.items():
        patched = work / f"{name}.xml"
        patch(xml, layout, patched)
        fresh = work / f"{name}.vpp"           # ImportXML adds to an existing project: start empty
        for old in work.glob(f"{name}.vpp*"):
            old.unlink()
        vp("com.vp.cmd.ImportXML", "-project", str(fresh), "-file", str(patched))
        if not fresh.exists():
            sys.exit(f"Visual Paradigm did not create {fresh}")
        shutil.copy2(fresh, out_dir / fresh.name)
        print("editable project:", out_dir / fresh.name)


def check(layout: dict, exported: Path) -> dict[str, float]:
    """Largest distance (px) between a shape in a re-exported SVG and the same shape in
    the printed figure, after the one offset that best aligns the two."""
    import fix_vp_svg as fx
    worst = {}
    for name, rec in layout.items():
        svg = exported / f"{name}.svg"
        if not svg.exists():
            continue
        d = fx.Diagram(svg)
        got = {_id(s.g, "shape-"): _box(s.box) for s in d.shapes}
        pairs = [(rec["final"][k], got[k]) for k in rec["final"] if got.get(k) and rec["final"][k]]
        if not pairs:
            continue
        dx = statistics.median(g[0] - f[0] for f, g in pairs)
        dy = statistics.median(g[1] - f[1] for f, g in pairs)
        worst[name] = max(max(abs(g[0] - dx - f[0]), abs(g[1] - dy - f[1]), abs(g[2] - dx - f[2]), abs(g[3] - dy - f[3]))
                          for f, g in pairs)
    return worst


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        for name, px in sorted(check(json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), Path(sys.argv[3])).items()):
            print(f"{name}: {px:.1f} px")
    else:
        names = patch(Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")), Path(sys.argv[3]))
        print("patched:", ", ".join(names))
