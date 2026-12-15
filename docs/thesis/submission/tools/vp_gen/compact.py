"""Class diagrams laid out so that related classes stand side by side and lines are short.

A diagram states where each class stands (columns and stacks), and the router looks for
each line on its own:

* a line may leave and enter a class on any of its four sides;
* two classes that face each other are joined by one straight line;
* any other line is the cheapest orthogonal path (A*) where length costs 1 a pixel, a
  bend BEND and a crossing CROSS; it never runs through a class, on top of another line
  or along it closer than NEAR;
* the lines are then taken out and routed again, one at a time, until none gets shorter.

Visual Paradigm fits each class box to its text: build_tk.py records the real sizes in
vp_sizes.json after each build, so the second build anchors every line on the real box.
"""
from __future__ import annotations

import heapq
import json
import re
from pathlib import Path

import numpy as np

from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member

FONT = 13
SIZES = Path(__file__).with_name("vp_sizes.json")

G = 8                       # routing grid, px
MARGIN, STUB = 14, 26       # kept free round a class; the straight start of a line
NEAR, APART = 13, 30        # parallel lines: never closer than NEAR, better APART (the multiplicities)
BEND, CROSS = 70, 420
HEAD, FOOT, PAD = 44, 18, 18


def snap(v):
    return int(round(v / G)) * G


# A JPA entity class is drawn under its business name (ChatSessionEntity as ChatSession),
# the name of its class in the analysis; its attributes, types and relations stay those
# of the code. pt_bce.CODE_CLASS maps the business name back to the code class.
_BUSINESS = re.compile(r"\b(AiAuditLog|Approval|ChatCitation|ChatMessage|ChatSession|DocumentChunk|Document"
                       r"|DocumentVersion|IngestionTask|LeaveRequest|Notification|PasswordResetRequest"
                       r"|QaSuggestion|Ticket)Entity\b")


def business(text: str) -> str:
    return _BUSINESS.sub(r"\1", text)


def plain(model: ClassModel) -> ClassModel:
    """The design class without the Spring stereotype code_model reads off the annotation,
    entity classes under their business names."""
    def b(members):
        return [Member(business(m.name), business(m.type), m.visibility) for m in members]
    return ClassModel(business(model.name), "", b(model.attributes), b(model.operations), model.source)


def _sizes() -> dict:
    try:
        return json.loads(SIZES.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


class Net:
    """One line of a diagram, from class a to class b. `source`: what holds it in the code (a
    field, the path of a request); it is checked there and not printed. `label` is printed."""

    def __init__(self, kind, a, b, label="", mult=None, ends=None, source="", use=False, part=False):
        self.kind, self.a, self.b, self.label = kind, a, b, label
        self.mult, self.ends, self.source = mult, ends, source
        self.use = use                      # a class calling another one, not a stored relation
        self.held = part                    # a component inside a page
        self.points = self.conn = None


class Design:
    """The classes are put with add(); `place(self)` sets the corner of each one."""

    tilt = 0                                # see _uncross; erd_layout.ErdDesign has its own __init__

    def __init__(self, project, name):
        self.p, self.name = project, name
        self.cd = ClassDiagram(project, name, font=FONT)
        self.models: dict[str, ClassModel] = {}
        self.nets: list[Net] = []
        self.cache = _sizes().get(name, {})
        self.box = {}                       # key -> [x, y, w, h]
        self.frames = []                    # (label, keys): a package drawn round those classes
        self.order, self.place = [], None
        self.enter = {}                     # (a, b) -> the sides of b where the line a - b may end
        self.clear = 8                      # the name of a line to any other line, up and down
        self.ports = {}                     # (class, other class) -> (side, px from its corner): a fixed end
        self.selfs = []                     # relations of a class with itself, see loop()
        self.loops, self.names = [], []      # lines of the self associations; (text, x, y, half width)

    # ------------------------------------------------------------------ content
    def rel(self, a, b, ma, mb, source, agg=""):
        """A relation between entities: the multiplicities at its ends, the diamond on a, no name."""
        self.nets.append(Net("Association", a, b, mult=(ma, mb), ends=({"agg": agg} if agg else {}, {}),
                             source=source))

    def use(self, a, b, source=""):
        """a works through b: a plain association, no arrow and no multiplicity."""
        self.nets.append(Net("Association", a, b, source=source, use=True))

    def part(self, whole, part):
        """part stands inside whole, which makes it and ends it: a composition."""
        self.nets.append(Net("Association", whole, part, ends=({"agg": "Composited"}, {}), part=True))

    def frame(self, label, *keys):
        self.frames.append((label, keys))

    def loop(self, key, ma, mb, side="right", at=16, tall=48):
        """A relation of a class with itself: on `side`, from `at` px of its corner. The other
        lines keep clear of it. Visual Paradigm misplaces a loop on the left edge of a class."""
        self.selfs.append((key, ma, mb, side, at, tall))

    # ------------------------------------------------------------------ sizes
    def size(self, key):
        m = self.models[key]
        same = [k for k in self.order if self.models[k].name == m.name]
        cached = self.cache.get(f"{m.name}#{same.index(key)}")
        w, h = estimate(m, "", True, FONT)
        if cached and abs(cached[1] - h) <= 4:      # else the class has other rows than when it was measured
            # 2 px over the fitted size: given exactly that size, Visual Paradigm drops the
            # end points of the dependencies into the class and pulls them to its corner
            return cached[0] + 2, cached[1] + 2
        return max(int(w * (0.82 if w < 350 else 0.9)), int(len(m.name) * 8.2 + 26)), h

    # ------------------------------------------------------------------ placing
    def add(self, **models):
        for k, m in models.items():
            self.models[k] = plain(m)
            self.order.append(k)

    def corners(self, at):
        """Each class at its place: {class: (x, y)}."""
        def place(d):
            for k in d.order:
                d.box[k][:2] = at[k]
        self.place = place

    def w(self, k):
        return self.box[k][2]

    def h(self, k):
        return self.box[k][3]

    def right(self, *ks):
        return max(self.box[k][0] + self.box[k][2] for k in ks)

    def low(self, *ks):
        return max(self.box[k][1] + self.box[k][3] for k in ks)

    def mid(self, *ks):
        return (min(self.box[k][1] for k in ks) + self.low(*ks)) / 2

    def stack(self, x, y, *keys, gap=56, align="left"):
        """One under another from (x, y); a number between two keys replaces the gap. Returns the right edge."""
        names = [k for k in keys if isinstance(k, str)]
        width = max(self.w(k) for k in names)
        step = 0
        for k in keys:
            if not isinstance(k, str):
                step = k
                continue
            dx = {"left": 0, "center": (width - self.w(k)) / 2, "right": width - self.w(k)}[align]
            y += step
            self.box[k][0], self.box[k][1] = snap(x + dx), snap(y)
            y = self.box[k][1] + self.h(k)
            step = gap
        return self.right(*names)

    def line(self, x, y, *keys, gap=70, align="top"):
        """Side by side from (x, y); returns the bottom edge."""
        names = [k for k in keys if isinstance(k, str)]
        tall = max(self.h(k) for k in names)
        step = 0
        for k in keys:
            if not isinstance(k, str):
                step = k
                continue
            x += step
            dy = {"top": 0, "middle": (tall - self.h(k)) / 2, "bottom": tall - self.h(k)}[align]
            self.box[k][0], self.box[k][1] = snap(x), snap(y + dy)
            x = self.box[k][0] + self.w(k)
            step = gap
        return self.low(*names)

    def beside(self, key, *others):
        """Move key up or down to the middle of the others."""
        self.box[key][1] = snap(self.mid(*others) - self.h(key) / 2)

    def shift(self, keys, dx=0, dy=0):
        for k in keys:
            self.box[k][0] += snap(dx)
            self.box[k][1] += snap(dy)

    # ------------------------------------------------------------------ building
    def build(self):
        for k in self.order:
            w, h = self.size(k)
            self.box[k] = [0, 0, w, h]
        self.place(self)
        x0, y0 = min(b[0] for b in self.box.values()), min(b[1] for b in self.box.values())
        self.shift(self.order, 64 - x0, 64 - y0)
        self._frames()
        for key, _, _, side, at, tall in self.selfs:
            x, y, w, h = self.box[key]
            if side == "right":
                a, b, e = snap(y + at), snap(y + at + tall), x + w
                self.loops.append([(e, a), (e + 40, a), (e + 40, b), (e, b)])
            else:
                a, b, e, out = snap(x + at), snap(x + at + tall), *((y, -36) if side == "top" else (y + h, 36))
                self.loops.append([(a, e), (a, e + out), (b, e + out), (b, e)])
        self.route()
        self._draw()
        return self.cd

    def _frames(self):
        self.frame_box = []
        for label, keys in self.frames:
            x0 = min(self.box[k][0] for k in keys) - PAD
            y0 = min(self.box[k][1] for k in keys) - HEAD
            self.frame_box.append((label, keys, x0, y0, self.right(*keys) + PAD, self.low(*keys) + FOOT))

    # ------------------------------------------------------------------ routing
    def route(self):
        boxes = list(self.box.values())
        ext = [(f[2], f[3], f[4], f[5]) for f in self.frame_box]
        self.nx = (max([b[0] + b[2] for b in boxes] + [e[2] for e in ext]) + 80) // G + 1
        self.ny = (max([b[1] + b[3] for b in boxes] + [e[3] for e in ext]) + 80) // G + 1
        self.solid = np.zeros((self.nx, self.ny), bool)
        for x, y, w, h in boxes:
            self.solid[max(0, -(-(x - MARGIN) // G)):(x + w + MARGIN) // G + 1,
                       max(0, -(-(y - MARGIN) // G)):(y + h + MARGIN) // G + 1] = True
        # no line runs along the edge or through the title of a package
        self.h_off = np.zeros_like(self.solid)
        self.v_off = np.zeros_like(self.solid)
        for x0, y0, x1, y1 in ext:
            xs, ys = slice(max(0, x0 // G), x1 // G + 2), slice(max(0, y0 // G), y1 // G + 2)
            for y in (y0, y0 + 16, y1):
                self.h_off[xs, max(0, round((y - 9) / G)):round((y + 9) / G) + 1] = True
            for x in (x0, x1):
                self.v_off[max(0, round((x - 9) / G)):round((x + 9) / G) + 1, ys] = True
        nets = self.nets
        for n in nets:
            n.points = None
        nets_by_need = sorted(nets, key=self._distance)
        cost = {}
        for turn in range(6):
            changed = False
            for n in nets_by_need:
                old = (n.points, cost.get(id(n), 1e9))
                n.points = None
                now = self._recost(old[0], n) if old[0] else 1e9
                pts, c = self._best(n)
                if pts is None or c >= now - 1:
                    n.points, cost[id(n)] = old[0], now
                else:
                    n.points, cost[id(n)], changed = pts, c, True
                if n.points is None:
                    raise SystemExit(f"{self.name}: no way for the line {n.a} - {n.b}")
            if not changed:
                break
        while self._uncross():
            pass

    def _uncross(self):
        """Two lines that cross may each be the cheapest while the other stands: take both
        out and route them again, in either order, the first one as high or as low as it goes
        at no extra length (`tilt`). True when that removed a crossing."""
        before = self.score()
        for i, n in enumerate(self.nets):
            for m in self.nets[i + 1:]:
                if not any((p[0] == q[0]) != (s[0] == t[0]) and self._crosses(p, q, s, t)
                           for p, q in zip(n.points, n.points[1:]) for s, t in zip(m.points, m.points[1:])):
                    continue
                old = n.points, m.points
                for first, second, tilt in ((a, b, t) for t in (0, 0.002, -0.002) for a, b in ((n, m), (m, n))):
                    n.points = m.points = None
                    self.tilt = tilt
                    first.points = self._best(first)[0]
                    self.tilt = 0
                    second.points = first.points and self._best(second)[0]
                    if n.points and m.points and self.score()[2] < before[2]:
                        return True
                n.points, m.points = old
        return False

    def _distance(self, n):
        (ax, ay, aw, ah), (bx, by, bw, bh) = self.box[n.a], self.box[n.b]
        return max(0, bx - ax - aw, ax - bx - bw) + max(0, by - ay - ah, ay - by - bh)

    def _others(self, net):
        return [(p, q) for pts in (*(n.points for n in self.nets if n is not net and n.points), *self.loops)
                for p, q in zip(pts, pts[1:])]

    def _fields(self, net):
        """Where a horizontal or a vertical step of this line is forbidden, and what it costs."""
        h_no, v_no = self.solid | self.h_off, self.solid | self.v_off
        h_c, v_c = np.zeros(self.solid.shape), np.zeros(self.solid.shape)
        if self.tilt:
            h_c += (self.tilt * np.arange(self.ny) + max(0, -self.tilt) * self.ny)[None, :]

        def cells(lo, hi, grow):
            lo, hi = sorted((lo, hi))
            return slice(max(0, int(-(-(lo - grow) // G))), int((hi + grow) // G) + 1)
        for (x0, y0), (x1, y1) in self._others(net):
            if y0 == y1:
                xs = cells(x0, x1, NEAR)
                h_no[xs, cells(y0, y0, NEAR)] = True
                h_c[xs, cells(y0, y0, APART - 8)] += 2.0
                v_c[cells(x0, x1, 4), cells(y0, y0, G // 2)] += CROSS
            else:
                ys = cells(y0, y1, NEAR)
                v_no[cells(x0, x0, NEAR), ys] = True
                v_c[cells(x0, x0, APART), ys] += 2.0
                h_c[cells(x0, x0, G // 2), cells(y0, y1, 4)] += CROSS
        for n in self.nets:                  # the ends of a line carry a head and a multiplicity
            if n is net or not n.points:
                continue
            for e, o in ((n.points[0], n.points[1]), (n.points[-1], n.points[-2])):
                d = 34
                tx = e[0] + (d if o[0] > e[0] else -d if o[0] < e[0] else 0)
                ty = e[1] + (d if o[1] > e[1] else -d if o[1] < e[1] else 0)
                xs, ys = cells(e[0], tx, 10 if ty == e[1] else 24), cells(e[1], ty, 10)
                h_c[xs, ys] += 60
                v_c[xs, ys] += 60
        return h_no, v_no, h_c, v_c

    def _sides(self, k, net):
        """(side, coordinates along it) of a class: the places where this line may meet it."""
        x, y, w, h = self.box[k]
        port = self.ports.get((k, net.b if k == net.a else net.a))
        if port:
            side, at = port
            return {**dict.fromkeys(("left", "right", "top", "bottom"), []),
                    side: [snap((y if side in ("left", "right") else x) + at)]}
        xs = [c for c in range(-(-(x + 12) // G) * G, int(x + w - 11), G)]
        ys = [c for c in range(-(-(y + 12) // G) * G, int(y + h - 11), G)]
        return {"left": ys, "right": ys, "top": xs, "bottom": xs}

    def _off_middle(self, k, side, c):
        """Ends crowd the corners only where the middle is taken."""
        x, y, w, h = self.box[k]
        m, half = (y + h / 2, h / 2) if side in ("left", "right") else (x + w / 2, w / 2)
        return 22 * abs(c - m) / half

    def _best(self, net):
        fields = self._fields(net)
        straight = self._straight(net, fields)
        if straight[0] is not None and straight[1] < self._distance(net) + CROSS:
            return straight
        # Visual Paradigm misplaces a line that joins two left edges: one end stands elsewhere
        paths = [self._search(net, fields, no_left) for no_left in (net.a, net.b)]
        return min((straight, *paths), key=lambda r: r[1])

    def _walk_cost(self, p, q, fields):
        """Cost of the cells between two points on one axis; None where forbidden."""
        h_no, v_no, h_c, v_c = fields
        if p[1] == q[1]:
            lo, hi = sorted((p[0], q[0]))
            s = (slice(-(-lo // G), hi // G + 1), p[1] // G)
            return None if h_no[s].any() else float(h_c[s].sum())
        lo, hi = sorted((p[1], q[1]))
        s = (p[0] // G, slice(-(-lo // G), hi // G + 1))
        return None if v_no[s].any() else float(v_c[s].sum())

    def _straight(self, net, fields):
        h_no, v_no, h_c, v_c = fields
        best = (None, 1e9)
        (ax, ay, aw, ah), (bx, by, bw, bh) = self.box[net.a], self.box[net.b]
        sa, sb = self._sides(net.a, net), self._sides(net.b, net)
        back = {"right": "left", "left": "right", "bottom": "top", "top": "bottom"}
        allowed = self.enter.get((net.a, net.b), tuple(back))
        # the cells round the two classes themselves are free for a line between them
        for d, (p, q) in {"right": (ax + aw, bx), "left": (ax, bx + bw)}.items():
            if (d == "right") != (p < q) or abs(p - q) < 20 or back[d] not in allowed:
                continue
            for c in sorted(set(sa[d]) & set(sb[back[d]])):
                self._try(net, (p, c), (q, c), fields, best := list(best), d)
                best = tuple(best)
        for d, (p, q) in {"bottom": (ay + ah, by), "top": (ay, by + bh)}.items():
            if (d == "bottom") != (p < q) or abs(p - q) < 20 or back[d] not in allowed:
                continue
            for c in sorted(set(sa[d]) & set(sb[back[d]])):
                self._try(net, (c, p), (c, q), fields, best := list(best), d)
                best = tuple(best)
        return best

    def _try(self, net, p, q, fields, best, side):
        if any(self._hits(p, q, k) for k in self.order if k not in (net.a, net.b)):
            return
        for s, t in self._others(net):
            if self._along(p, q, s, t):
                return
        h_no, v_no, h_c, v_c = fields
        (x0, x1), (y0, y1) = sorted((p[0], q[0])), sorted((p[1], q[1]))
        sl = (slice(x0 // G, x1 // G + 1), slice(y0 // G, y1 // G + 1))
        extra = float((h_c if p[1] == q[1] else v_c)[sl].sum())
        if (self.h_off if p[1] == q[1] else self.v_off)[sl].any():
            return
        i = 1 if p[1] == q[1] else 0
        back = {"left": "right", "right": "left", "top": "bottom", "bottom": "top"}[side]
        c = abs(p[0] - q[0]) + abs(p[1] - q[1]) + extra + \
            self._off_middle(net.a, side, p[i]) + self._off_middle(net.b, back, q[i])
        if c < best[1]:
            best[0], best[1] = [p, q], c

    def _hits(self, p, q, k, grow=10):
        x, y, w, h = self.box[k]
        return min(p[0], q[0]) < x + w + grow and max(p[0], q[0]) > x - grow \
            and min(p[1], q[1]) < y + h + grow and max(p[1], q[1]) > y - grow

    @staticmethod
    def _along(p, q, s, t):
        """p-q runs beside s-t, closer than NEAR."""
        for i in (0, 1):
            if p[i] == q[i] and s[i] == t[i] and abs(p[i] - s[i]) < NEAR:
                j = 1 - i
                return min(p[j], q[j]) < max(s[j], t[j]) + NEAR and max(p[j], q[j]) > min(s[j], t[j]) - NEAR
        return False

    def _ends(self, net, k, no_left):
        """Starts of a line at class k: (cell, direction away from the class, cost, point on the edge)."""
        x, y, w, h = self.box[k]
        out = []
        others = self._others(net)
        for side, cs in self._sides(k, net).items():
            if side == "left" and k == no_left or k == net.b and side not in self.enter.get((net.a, net.b), (side,)):
                continue
            for c in cs:
                if side in ("left", "right"):
                    e = (x if side == "left" else x + w, c)
                    far = e[0] - STUB if side == "left" else e[0] + STUB
                    cell = (far // G if side == "left" else -(-far // G), c // G)
                    d = (-1, 0) if side == "left" else (1, 0)
                else:
                    e = (c, y if side == "top" else y + h)
                    far = e[1] - STUB if side == "top" else e[1] + STUB
                    cell = (c // G, far // G if side == "top" else -(-far // G))
                    d = (0, -1) if side == "top" else (0, 1)
                if not (0 <= cell[0] < self.nx and 0 <= cell[1] < self.ny) or self.solid[cell]:
                    continue
                tip = (cell[0] * G, cell[1] * G)
                if any(self._hits(e, tip, o, 6) for o in self.order if o != k) or \
                        any(self._along(e, tip, s, t) for s, t in others):
                    continue
                crossed = sum(1 for s, t in others if self._crosses(e, tip, s, t))
                out.append((cell, d, STUB + crossed * CROSS + self._off_middle(k, side, c), e))
        return out

    @staticmethod
    def _crosses(p, q, s, t):
        return min(p[0], q[0]) <= max(s[0], t[0]) and max(p[0], q[0]) >= min(s[0], t[0]) \
            and min(p[1], q[1]) <= max(s[1], t[1]) and max(p[1], q[1]) >= min(s[1], t[1])

    def _search(self, net, fields, no_left):
        h_no, v_no, h_c, v_c = fields
        goal = {}
        for cell, d, c, e in self._ends(net, net.b, no_left):
            goal[(cell, (-d[0], -d[1]))] = min(goal.get((cell, (-d[0], -d[1])), (1e9, None)), (c, e))
        if not goal:
            return None, 1e9
        gx0, gx1 = min(c[0] for c, _ in goal), max(c[0] for c, _ in goal)
        gy0, gy1 = min(c[1] for c, _ in goal), max(c[1] for c, _ in goal)

        def left(c):
            return G * (max(0, gx0 - c[0], c[0] - gx1) + max(0, gy0 - c[1], c[1] - gy1))
        heap, best, back, start = [], {}, {}, {}
        for cell, d, c, e in self._ends(net, net.a, no_left):
            if c < best.get((cell, d), 1e9):
                best[(cell, d)], start[(cell, d)] = c, e
                heapq.heappush(heap, (c + left(cell), c, cell, d))
        end = (1e9, None)
        while heap:
            f, c, cell, d = heapq.heappop(heap)
            if f >= end[0]:
                break
            if c > best[(cell, d)]:
                continue
            for g in ((cell, d),):
                if g in goal and c + goal[g][0] < end[0]:
                    end = (c + goal[g][0], g)
            for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if nd == (-d[0], -d[1]):
                    continue
                turn = nd != d
                if turn:
                    state, nc = (cell, nd), c + BEND
                    if (cell, nd) in goal and nc + goal[(cell, nd)][0] < end[0] and nc < best.get(state, 1e9):
                        best[state], back[state] = nc, (cell, d)
                        end = (nc + goal[(cell, nd)][0], state)
                to = (cell[0] + nd[0], cell[1] + nd[1])
                if not (0 <= to[0] < self.nx and 0 <= to[1] < self.ny):
                    continue
                no, cc = (h_no, h_c) if nd[0] else (v_no, v_c)
                if no[to] or (turn and no[cell]):
                    continue
                nc = c + G + cc[to] + (BEND if turn else 0)
                if nc < best.get((to, nd), 1e9):
                    best[(to, nd)], back[(to, nd)] = nc, (cell, d)
                    start.pop((to, nd), None)
                    heapq.heappush(heap, (nc + left(to), nc, to, nd))
        if end[1] is None:
            return None, 1e9
        s, cells = end[1], []
        pts = [goal[s][1]]
        while True:
            pts.append((s[0][0] * G, s[0][1] * G))
            if s not in back or s in start:
                break
            s = back[s]
        pts.append(start[s])
        return self._bare(pts[::-1]), end[0]

    @staticmethod
    def _bare(pts):
        out = []
        for p in pts:
            if out and p == out[-1]:
                continue
            if len(out) >= 2 and (out[-2][0] == out[-1][0] == p[0] or out[-2][1] == out[-1][1] == p[1]):
                out[-1] = p
            else:
                out.append(p)
        return out

    def _recost(self, pts, net):
        """The cost of a line already drawn, among the others as they stand now."""
        others = self._others(net)
        c = BEND * (len(pts) - 2) + sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(pts, pts[1:]))
        for p, q in zip(pts, pts[1:]):
            for s, t in others:
                if self._along(p, q, s, t):
                    return 1e8
                if (p[0] == q[0]) != (s[0] == t[0]) and self._crosses(p, q, s, t):
                    c += CROSS
        for k, e, o in ((net.a, pts[0], pts[1]), (net.b, pts[-1], pts[-2])):
            side = ("left" if o[0] < e[0] else "right") if o[1] == e[1] else ("top" if o[1] < e[1] else "bottom")
            c += self._off_middle(k, side, e[1] if side in ("left", "right") else e[0])
        return c + self._fields_on(pts, net)

    def _fields_on(self, pts, net):
        _, _, h_c, v_c = self._fields(net)
        c = 0.0
        for p, q in zip(pts, pts[1:]):
            (x0, x1), (y0, y1) = sorted((p[0], q[0])), sorted((p[1], q[1]))
            f = (h_c if y0 == y1 else v_c)[x0 // G:x1 // G + 1, y0 // G:y1 // G + 1]
            c += float((f % 20).sum())       # nearness only: crossings and ends are counted above
        return c

    # ------------------------------------------------------------------ drawing
    def _draw(self):
        parent = {}
        for n, (label, keys, x0, y0, x1, y1) in enumerate(self.frame_box):
            pkg = self.cd.package(f"pkg{n}", label, x0, y0, x1 - x0, y1 - y0)
            for k in keys:
                parent[k] = pkg
        for k in self.order:
            x, y, w, h = self.box[k]
            self.cd.cls(k, self.models[k], x, y, w, h, stereotype="", fit=True, parent=parent.get(k))
        for net in self.nets:
            self._connect(net)
        for (key, ma, mb, *_), pts in zip(self.selfs, self.loops):
            self.cd.link("Association", key, key, "", points=pts)
            rel = self.p.relations[-1]
            rel.mult, rel.ends = (ma, mb), ({}, {})
        for net in self.nets:
            if net.label:
                self._label(net)

    def _label(self, net):
        """The name of a line above or under a horizontal run, or beside a vertical one:
        the free spot nearest the middle of its longest run."""
        text = net.label
        half = int(2.7 * len(text)) + 2
        pts = self._bare(net.points)
        lines = [(p, q) for n in self.nets if n is not net for p, q in zip(n.points, n.points[1:])]
        lines += [(p, q) for lp in self.loops for p, q in zip(lp, lp[1:])]
        for _, _, x0, y0, x1, y1 in self.frame_box:
            lines += [((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x0, y1), (x1, y1))]
        taken = [(x - 2, y - 2, x + w + 2, y + h + 2) for x, y, w, h in self.box.values()] + \
            [(cx - hw, cy - 9, cx + hw, cy + 9) for _, cx, cy, hw in self.names]

        def free(cx, cy):
            x0, y0, x1, y1 = cx - half - 3, cy - self.clear, cx + half + 3, cy + self.clear
            return not any(x0 < b[2] and x1 > b[0] and y0 < b[3] and y1 > b[1] for b in taken) and \
                not any(min(p[0], q[0]) < x1 and max(p[0], q[0]) > x0 and min(p[1], q[1]) < y1
                        and max(p[1], q[1]) > y0 for p, q in lines)
        runs = [(abs(p[0] - q[0]) + abs(p[1] - q[1]), p, q) for p, q in zip(pts, pts[1:])]
        longest, spots = max(r[0] for r in runs), []
        for size, p, q in runs:
            flat = p[1] == q[1]
            lo, hi = sorted((p[0], q[0])) if flat else sorted((p[1], q[1]))
            mid, reach = (lo + hi) / 2, (half + 8 if flat else 10)
            for v in range(int(lo + reach), int(hi - reach) + 1, 3):
                for side in (-1, 1):
                    at = (v, p[1] + 11 * side) if flat else (p[0] - side * (half + 8), v)
                    if free(*at):
                        end = min(v - lo, hi - v) - (half if flat else 8)      # the multiplicity stands there
                        spots.append((abs(v - mid) + (longest - size) * 0.5 + (6 if side > 0 else 0)
                                      + (200 if end < 26 else 0), at))
        if not spots:
            print(f"{self.name}: no free spot for the name {text!r} of {net.a} - {net.b}")
            _, p, q = max(runs)
            spots = [(0, ((p[0] + q[0]) // 2 + half + 8, (p[1] + q[1]) // 2))]
        cx, cy = min(spots)[1]
        self.names.append((text, cx, cy, half))
        net.conn.label_xy = (int(cx) - (int(7.4 * len(text)) + 16) // 2, int(cy) - 9)
        net.conn.name_at = (cx, cy)

    def loop_at(self, key, name, side=None):
        """The points and the name of a self association, on a stretch of the right or bottom edge
        (or of `side`) where no other line ends and nothing stands beside it. Visual Paradigm
        misplaces a loop on the left edge of a class it fits to its text."""
        x, y, w, h = self.box[key]
        half = int(2.7 * len(name)) + 2
        lines = [(p, q) for pts in [*(n.points for n in self.nets), *self.loops] for p, q in zip(pts, pts[1:])]
        boxes = [b for k, b in self.box.items() if k != key]

        def clear(x0, y0, x1, y1):
            return not any(x0 < bx + bw and x1 > bx and y0 < by + bh and y1 > by for bx, by, bw, bh in boxes) and \
                not any(min(p[0], q[0]) < x1 and max(p[0], q[0]) > x0 and min(p[1], q[1]) < y1
                        and max(p[1], q[1]) > y0 for p, q in lines) and \
                not any(x0 < cx + hw and x1 > cx - hw and y0 < cy + 9 and y1 > cy - 9 for _, cx, cy, hw in self.names)

        def spots():
            for sd in ((side,) if side else ("right", "bottom")):
                for tall in (56, 48, 40):
                    if sd == "bottom":
                        for xa in range(snap(x + w - 24 - tall), int(x + 16), -G):
                            if clear(xa - 14, y + h + 2, xa + tall + 14 + 2 * half, y + h + 50):
                                yield [(xa, y + h), (xa, y + h + 36), (xa + tall, y + h + 36), (xa + tall, y + h)], \
                                    (xa + tall + 8 + half, y + h + 28)
                        continue
                    edge, out = (x + w, 40) if sd == "right" else (x, -40)
                    for ya in range(snap(y + 16), int(y + h - tall - 8), G):
                        far = edge + out + (2 * half + 12) * (1 if out > 0 else -1)
                        x0, x1 = sorted((edge + (2 if out > 0 else -2), far))
                        if clear(x0, ya - 16, x1, ya + tall + 16):
                            yield [(edge, ya), (edge + out, ya), (edge + out, ya + tall), (edge, ya + tall)], \
                                (edge + out + (6 + half) * (1 if out > 0 else -1), ya + tall // 2)
        pts, (cx, cy) = next(spots(), (None, (0, 0)))
        if pts is None:
            raise SystemExit(f"{self.name}: no room for the loop of {key}")
        self.loops.append(pts)
        self.names.append((name, cx, cy, half))
        return pts, (cx, cy)

    @staticmethod
    def _clean(pts):
        out = []
        for p in pts:
            if out and p == out[-1]:
                continue
            if len(out) >= 2 and (out[-2][0] == out[-1][0] == p[0] or out[-2][1] == out[-1][1] == p[1]):
                out[-1] = p
                continue
            out.append(p)
        if len(out) == 2:          # Visual Paradigm re-anchors a connector of two points
            (x0, y0), (x1, y1) = out
            out.insert(1, ((x0 + x1) // 2, (y0 + y1) // 2))
        return out

    def _connect(self, net):
        pts = self._clean(net.points)
        net.conn = self.cd.link(net.kind, net.a, net.b,
                                net.label, points=pts)
        net.points = pts
        if net.kind == "Association":
            rel = self.p.relations[-1]
            rel.mult, rel.ends = net.mult, net.ends

    # ------------------------------------------------------------------ measuring
    def score(self):
        """(total length, bends, crossings) of the lines, to compare two layouts."""
        length = bends = cross = 0
        bare = [self._bare(n.points) for n in self.nets]
        for i, pts in enumerate(bare):
            length += sum(abs(p[0] - q[0]) + abs(p[1] - q[1]) for p, q in zip(pts, pts[1:]))
            bends += len(pts) - 2
            for other in bare[i + 1:]:
                cross += sum(1 for p, q in zip(pts, pts[1:]) for s, t in zip(other, other[1:])
                             if (p[0] == q[0]) != (s[0] == t[0]) and self._crosses(p, q, s, t))
        return length, bends, cross

    def preview(self, path, scale=1.0):
        """A quick picture without Visual Paradigm, to try a layout."""
        from PIL import Image, ImageDraw, ImageFont
        from classgen import _lines
        w, h = self.nx * G, self.ny * G
        im = Image.new("RGB", (int(w * scale), int(h * scale)), "white")
        dr = ImageDraw.Draw(im)
        f, b = ImageFont.truetype("times.ttf", int(13 * scale)), ImageFont.truetype("timesbd.ttf", int(13 * scale))
        s = lambda *v: [x * scale for x in v]  # noqa: E731
        for _, _, x0, y0, x1, y1 in self.frame_box:
            dr.rectangle(s(x0, y0, x1, y1), outline="gray")
        for k, (x, y, bw, bh) in self.box.items():
            dr.rectangle(s(x, y, x + bw, y + bh), fill="#7ACFF5", outline="black")
            dr.text(s(x + bw / 2, y + 2), self.models[k].name, font=b, fill="black", anchor="ma")
            for i, t in enumerate(_lines(self.models[k])):
                dr.text(s(x + 4, y + 22 + 15.5 * i), t, font=f, fill="black")
        for pts in self.loops:
            dr.line([c * scale for p in pts for c in p], fill="black", width=2)
        for n in self.nets:
            pts = self._bare(n.points)
            dr.line([c * scale for p in pts for c in p], fill="#007000" if n.use else "black", width=2)
            if n.mult:
                for m, (x, y) in zip(n.mult, (pts[0], pts[-1])):
                    dr.text(s(x + 3, y - 14), m, font=f, fill="blue")
        for text, cx, cy, _ in self.names:
            dr.text(s(cx, cy), text, font=f, fill="#A00000", anchor="mm")
        im.save(path)
