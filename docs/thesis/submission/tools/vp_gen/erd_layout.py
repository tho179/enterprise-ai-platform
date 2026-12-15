"""Placement and routing of the entity-relationship diagrams, by the router of the class
diagrams (compact.py): every foreign key is a line of its own, horizontal and vertical
runs only, none through a table. The layout function of a diagram sets the corners
(compact's line, stack, beside); ch2_diagrams.py turns the result into Visual Paradigm
tables and relationships.
"""
from __future__ import annotations

from types import SimpleNamespace

import compact
from compact import Design, Net

HEADER, ROW, FOOT = 16, 18, 8      # as Visual Paradigm draws a table at this font


def table_size(title: str, cols) -> tuple[int, int]:
    """As wide as its longest column name and type; `N` marks a nullable column."""
    from PIL import ImageFont
    font, bold = ImageFont.truetype("times.ttf", 11), ImageFont.truetype("timesbd.ttf", 11)

    def kind(c):
        return f"{c[1]}(36)" if c[1] == "char" else f"{c[1]}({c[2]})" if c[2] else c[1]
    names = max((bold if c[3] else font).getlength(c[0]) for c in cols)
    types = max((bold if c[3] else font).getlength(kind(c)) for c in cols)
    width = 24 + names + 25 + types + (42 if any(c[4] for c in cols) else 14)
    return int(max(width, font.getlength(title) + 24)), HEADER + ROW * len(cols) + FOOT


class ErdDesign(Design):
    """The tables of one diagram; `place(self)` sets the corner of each one."""

    cache, ports, clear = {}, {}, 8     # read by compact.Design, not used by the tables

    def __init__(self, name):
        self.name = name
        self.nets, self.box, self.frames = [], {}, []
        self.order, self.place = [], None
        self.enter = {}
        self.loops, self.names, self.selfs = [], [], []

    def table(self, key, w, h):
        self.order.append(key)
        self.box[key] = [0, 0, w, h]

    def relation(self, parent, child, label):
        if parent == child:
            net = SimpleNamespace(a=parent, b=child, label=label, points=None, at=None)
            self.selfs.append(net)
        else:
            net = Net("Association", parent, child, label)
            net.at = None
            self.nets.append(net)
        return net

    def size(self, key):
        return self.box[key][2], self.box[key][3]

    def _draw(self):
        for net in self.nets:
            net.points = self._clean(net.points)
            net.conn = SimpleNamespace(label_xy=None, name_at=None)
        for net in self.selfs:
            net.points, net.at = self.loop_at(net.a, net.label)
        for net in self.nets:
            if net.label:
                self._label(net)
                net.at = net.conn.name_at

    def build(self):
        self.place(self)
        x0, y0 = min(b[0] for b in self.box.values()), min(b[1] for b in self.box.values())
        self.shift(self.order, 64 - x0, 64 - y0)
        self._frames()
        self.route()
        self._draw()
        return self

    def preview(self, path, scale=1.0):
        from PIL import Image, ImageDraw, ImageFont
        g = compact.G
        im = Image.new("RGB", (int(self.nx * g * scale), int(self.ny * g * scale)), "white")
        dr, font = ImageDraw.Draw(im), ImageFont.truetype("times.ttf", int(13 * scale))
        for k, (x, y, w, h) in self.box.items():
            dr.rectangle([v * scale for v in (x, y, x + w, y + h)], fill="#FFC080", outline="black")
            dr.text(((x + w / 2) * scale, y * scale), k, font=font, fill="black", anchor="ma")
        for n in [*self.nets, *self.selfs]:
            pts = self._bare(n.points)
            dr.line([c * scale for p in pts for c in p], fill="black", width=2)
            x, y = pts[-1]
            dr.ellipse([v * scale for v in (x - 4, y - 4, x + 4, y + 4)], fill="black")
            if n.at:
                dr.text((n.at[0] * scale, n.at[1] * scale), n.label, font=font, fill="#A00000", anchor="mm")
        im.save(path)
