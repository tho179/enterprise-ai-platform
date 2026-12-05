"""Class diagrams with real attribute/operation compartments in Visual Paradigm.

Headless VP draws the member compartments only when the class shape asks for
a fit (requestFitSize) and the members are owned (composite) Attribute /
Operation models. Stereotypes (`«Service»`, `«boundary»`...) are Stereotype
models referenced by the class; boundary/control/entity get VP's robustness
icons. Shapes sit inside Package shapes (layers, modules) as ChildShapes.
"""
from __future__ import annotations

from xml.sax.saxutils import quoteattr as q

import vpgen
from code_model import ClassModel, Member, _split_params
from vpgen import BLUE, Element, Project, Shape, new_id

SIGN = {"private": "private", "public": "public", "protected": "protected"}
MAX_PARAMS = 3


def _sprop(name, value):
    return f'\n\t\t\t\t<StringProperty displayName="{name}" name="{name}" value={q(value)}/>'


def _refs(name, els):
    inner = "".join(f"<ModelRef id={q(e.id)}/>" for e in els)
    return f'\n\t\t\t\t<ModelRefsProperty displayName="{name}" name="{name}">{inner}</ModelRefsProperty>'


class MemberEl(Element):
    """An owned Attribute or Operation; the type goes in a TextModelProperty."""

    def __init__(self, kind, member: Member, parent: Element):
        super().__init__(kind, member.name, parent)
        self.member = member

    def xml(self, depth=2) -> str:
        pad = "\t" * depth
        params = ""
        if self.kind == "Operation" and getattr(self, "params", None):
            def param(text):
                # "maDon: UUID" -> parameter maDon of type UUID (VP shows "maDon : UUID")
                n, _, t = (s.strip() for s in text.partition(":"))
                typ = (f'<TextModelProperty displayName="Type" name="type"><StringValue value={q(t)}/>'
                       f'</TextModelProperty>') if t else ""
                return (f'\n{pad}\t\t<Model composite="true" considerDefaultProperties="true" displayModelType="Parameter" '
                        f'id={q(new_id())} modelType="Parameter" name={q(n)}>\n{pad}\t\t\t<ModelProperties>'
                        f'<StringProperty displayName="Name" name="name" value={q(n)}/>{typ}</ModelProperties>'
                        f'\n{pad}\t\t</Model>')
            params = f"\n{pad}\t<ChildModels>" + "".join(param(n) for n in self.params) + f"\n{pad}\t</ChildModels>"
        tprop = "type" if self.kind == "Attribute" else "returnType"
        typ = (f'\n{pad}\t\t<TextModelProperty displayName="Type" name="{tprop}">'
               f'<StringValue value={q(self.member.type)}/></TextModelProperty>') if self.member.type else ""
        return (
            f'{pad}<Model composite="true" considerDefaultProperties="true" displayModelType={q(self.kind)} '
            f'id={q(self.id)} modelType={q(self.kind)} name={q(self.name)}>\n'
            f'{pad}\t<ModelProperties>\n'
            f'{pad}\t\t<StringProperty displayName="Name" name="name" value={q(self.name)}/>'
            f'\n{pad}\t\t<StringProperty displayName="Visibility" name="visibility" value={q(self.member.visibility)}/>{typ}\n'
            f'{pad}\t</ModelProperties>{params}\n{pad}</Model>'
        )


def short_signature(name: str) -> str:
    """ask(query, top_k, document_id, min_score, ...) -> ask(query, top_k, document_id, …)."""
    if "(" not in name:
        return name
    head, args = name.split("(", 1)
    params = [p.strip() for p in _split_params(args[:-1] if args.endswith(")") else args) if p.strip()]
    if len(params) > MAX_PARAMS:
        params = params[:MAX_PARAMS] + ["…"]
    return f"{head}({', '.join(params)})"


class ClassDiagram:
    """One VP class diagram; coordinates are absolute, packages hold their classes."""

    def __init__(self, project: Project, name: str, font: int = 13):
        self.p = project
        self.d = project.diagram(name, "ClassDiagram")
        self.font = font
        self.shapes: dict[str, Shape] = {}
        # Each diagram is its own namespace: VP renames a second "DocumentService"
        # in one namespace to "DocumentService2".
        self.root = Element("Package", f"ns_{name}")
        project.elements.append(self.root)
        stereos = project.__dict__.setdefault("_stereotypes", {})
        self._stereos = stereos

    def stereotype(self, name: str, base: str = "Class") -> Element:
        key = (name, base)
        if key not in self._stereos:
            self._stereos[key] = self.p.el("Stereotype", name, extra=_sprop("baseType", base))
        return self._stereos[key]

    def package(self, key, label, x, y, w, h, fill=vpgen.WHITE, parent: Shape | None = None) -> Shape:
        el = Element("Package", label, parent.el if parent else self.root)
        shape = Shape(el, x, y, w, h, fill=fill, font=self.font + 1, bold=True,
                      caption=(10, 32, max(60, w - 20), 22))
        self.d.add(shape, parent)
        self.shapes[key] = shape
        return shape

    def cls(self, key, model: ClassModel | str, x, y, w=None, h=None, stereotype=None,
            members=True, parent: Shape | None = None, fill=BLUE, types: dict | None = None,
            fit: bool | None = None) -> Shape:
        """A class box. With members=True VP sizes it to fit its compartments."""
        if isinstance(model, str):
            model = ClassModel(model)
        stereo = stereotype if stereotype is not None else model.stereotype
        extra = _refs("stereotypes", [self.stereotype(stereo)]) if stereo else ""
        el = Element("Class", model.name, parent.el if parent else self.root, extra=extra)
        if members:
            for a in model.attributes:
                typ = (types or {}).get(a.name, a.type)
                MemberEl("Attribute", Member(a.name, typ, a.visibility), el)
            for o in model.operations:
                name, _, args = short_signature(o.name).partition("(")
                op = MemberEl("Operation", Member(name, o.type, o.visibility), el)
                op.params = [a.strip() for a in _split_params(args[:-1] if args.endswith(")") else args) if a.strip()]
        fit = (members and bool(model.attributes or model.operations)) if fit is None else fit
        w = w or 200
        h = h or (44 if not fit else 40 + 18 * (len(model.attributes) + len(model.operations)))
        shape = Shape(el, x, y, w, h, fill=fill, font=self.font, fit=bool(fit))
        self.d.add(shape, parent)
        self.shapes[key] = shape
        return shape

    def bce(self, key, kind, name, x, y, parent: Shape | None = None) -> Shape:
        """Analysis class drawn as VP's boundary / control / entity icon."""
        # VP draws the robustness icon with a circle 0.4 x the shape width at the
        # top of the shape; a 70 x 28 shape puts the circle on the shape centre,
        # which is where connectors are anchored.
        shape = self.cls(key, ClassModel(name), x, y, 70, 28, stereotype=kind, members=False, parent=parent)
        width = max(110, int(7.6 * len(name)) + 10)
        shape.caption = (x + 35 - width // 2, y + 34, width, 20)     # absolute, below the icon
        return shape

    def actor(self, key, name, x, y) -> Shape:
        el = self.p.el("Actor", name)
        shape = Shape(el, x, y, 40, 70, font=self.font, caption=(x - 40, y + 74, 120, 20))
        self.d.add(shape)
        self.shapes[key] = shape
        return shape

    def link(self, kind, a, b, label="", points=None):
        """kind: Dependency | Association | Generalization | Realization | Usage."""
        sa, sb = self.shapes[a], self.shapes[b]
        rel = self.p.rel(kind, sa.el, sb.el, label)
        return self.d.connect(rel, sa, sb, points=points)


def seed(value: int) -> None:
    """Ids must not collide with the base .vpp: one seed per generated file."""
    vpgen._rng.seed(value)


# ------------------------------------------------------------- layout
CHAR_W = 6.7      # measured on VP's SVG: Dialog 13 px is 6.5 units per character
ROW_H = 17


def _lines(model: ClassModel, types=None):
    sign = {"private": "-", "public": "+", "protected": "#", "package": "~"}
    out = []
    for a in model.attributes:
        typ = (types or {}).get(a.name, a.type)
        out.append(f"{sign[a.visibility]}{a.name}" + (f" : {typ}" if typ else ""))
    for o in model.operations:
        sig = short_signature(o.name)
        sig = sig if "(" in sig else sig + "()"          # VP adds the parentheses
        out.append(f"{sign[o.visibility]}{sig}" + (f" : {o.type}" if o.type else ""))
    return out


def estimate(model: ClassModel, stereotype: str, members: bool, font=13, types=None) -> tuple[int, int]:
    k = font / 13
    lines = _lines(model, types) if members else []
    def width(text: str) -> float:          # capitals are ~30% wider in Dialog
        return sum(1.3 if c.isupper() else 1.0 for c in text)

    chars = max([width(model.name) * 1.12, len(stereotype) + 4] + [width(l) for l in lines])
    w = int(chars * CHAR_W * k) + 14
    h = int(((36 if stereotype else 22)
             + ((ROW_H * len(model.attributes) + 6) if members and model.attributes else 0)
             + ((ROW_H * len(model.operations) + 6) if members and model.operations else 0)) * k)
    if not (members and lines):
        h = max(h, int(48 * k))
    return max(w, 120), h


class Band:
    """A layer: a package drawn across the diagram, its classes left to right.

    grid=True: the i-th class sits in column i shared by every grid band, so a
    Repository stands right above the Entity it manages."""

    def __init__(self, key, label, items, gap=26, grid=False, bottom=0):
        self.key, self.label, self.items, self.gap, self.grid = key, label, items, gap, grid
        self.bottom = bottom          # room under the classes for around() connectors


def layout_bands(cd: ClassDiagram, bands: list[Band], x0=10, y0=10, width=None, band_gap=40, pad=16, title_h=52):
    """Place every band below the previous one; returns (width, bottom).

    items: (key, model, opts); opts: stereotype, members, types, dx (extra gap before)."""
    sizes = {}
    for band in bands:
        for key, model, opts in band.items:
            stereo = opts.get("stereotype", model.stereotype)
            sizes[key] = estimate(model, stereo, opts.get("members", True), cd.font, opts.get("types"))
    grid = [b for b in bands if b.grid]
    cols = max((len(b.items) for b in grid), default=0)
    col_w = [max(sizes[b.items[i][0]][0] for b in grid if i < len(b.items)) for i in range(cols)]
    grid_gap = max((b.gap for b in grid), default=26)
    grid_w = sum(col_w) + grid_gap * (cols - 1) if cols else 0

    def row_w(b):
        if b.grid:
            return grid_w
        return sum(sizes[k][0] + o.get("dx", 0) for k, _, o in b.items) + b.gap * (len(b.items) - 1)

    width = max(width or 0, max(row_w(b) for b in bands) + 2 * pad)
    y = y0
    for band in bands:
        h = max(sizes[k][1] for k, _, _ in band.items) + title_h + pad + band.bottom
        pkg = cd.package(band.key, band.label, x0, y, width, h)
        x = x0 + pad + (width - 2 * pad - row_w(band)) // 2
        for i, (key, model, opts) in enumerate(band.items):
            w, hh = sizes[key]
            if band.grid:
                cx = x + sum(col_w[:i]) + grid_gap * i + col_w[i] // 2
                left = cx - w // 2
            else:
                x += opts.get("dx", 0)
                left = x
                x += w + band.gap
            cd.cls(key, model, left, y + title_h, w, hh, stereotype=opts.get("stereotype"),
                   members=opts.get("members", True), parent=pkg, types=opts.get("types"))
        y += h + band_gap
    return width, y


def down(cd: ClassDiagram, a: str, b: str, kind="Dependency", label=""):
    """Connector from the bottom of `a` to the top of `b` (adjacent layers)."""
    sa, sb = cd.shapes[a], cd.shapes[b]
    ax = min(max(sb.cx(), sa.x + 12), sa.x + sa.w - 12)
    bx = min(max(sa.cx(), sb.x + 12), sb.x + sb.w - 12)
    if sa.x <= sb.cx() <= sa.x + sa.w:
        ax = bx = sb.cx() if sb.x <= sb.cx() <= sb.x + sb.w else ax
    return cd.link(kind, a, b, label, points=[(ax, sa.y + sa.h), (bx, sb.y)])


def side(cd: ClassDiagram, a: str, b: str, kind="Association", label=""):
    """Horizontal connector between neighbours of one layer."""
    sa, sb = cd.shapes[a], cd.shapes[b]
    y = min(sa.y + sa.h, sb.y + sb.h) - 0
    y = (max(sa.y, sb.y) + min(sa.y + sa.h, sb.y + sb.h)) // 2
    left, right = (sa, sb) if sa.x < sb.x else (sb, sa)
    pts = [(left.x + left.w, y), (right.x, y)]
    if left is sb:
        pts.reverse()
    return cd.link(kind, a, b, label, points=pts)


def around(cd: ClassDiagram, a: str, b: str, kind="Dependency", label="", below=None):
    """Connector between two classes of one layer that are not stacked:
    down from `a`, along the space under the layer, up into the bottom of `b`.

    VP re-anchors horizontal connectors to the top edge of a fitted class, so
    a same-layer link must leave and enter vertically. Each call gets its own
    depth and leaves `a` off-centre towards `b`, so two links never merge."""
    sa, sb = cd.shapes[a], cd.shapes[b]
    used = cd.__dict__.setdefault("_around", {})
    level = used.get(a, 0) + used.get(b, 0)
    used[a] = used.get(a, 0) + 1
    used[b] = used.get(b, 0) + 1
    depth = below if below is not None else 14 + 14 * level
    gap_y = max(sa.y + sa.h, sb.y + sb.h) + depth
    ax = sa.x + int(sa.w * (0.7 if sb.cx() > sa.cx() else 0.3))
    bx = sb.x + int(sb.w * (0.3 if sb.cx() > sa.cx() else 0.7))
    pts = [(ax, sa.y + sa.h), (ax, gap_y), (bx, gap_y), (bx, sb.y + sb.h)]
    conn = cd.link(kind, a, b, label, points=pts)
    if label:
        width = int(7.4 * len(label)) + 16
        conn.label_xy = ((ax + bx) // 2 - width // 2, gap_y - 19)
    return conn


def no_types(model: ClassModel) -> ClassModel:
    """Operations without return types (UML allows omitting them): controllers
    all return ResponseEntity<...>, which only widens the box."""
    for o in model.operations:
        o.type = ""
    return model
