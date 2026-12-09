"""Design class diagrams as the textbook draws them (GiaotrinhPT_TK, ch. 6.2, Hình 6.6).

* every class is a design class: no stereotype, typed attributes, operations with typed
  parameters and return types, all read from the code (code_model.py);
* a screen (React page, panel, dialog) keeps the components of its analysis class
  (pt_bce.SCREENS) and gets their types (PAGE_TYPES);
* a field holding another class of the diagram is a one-way association: solid line,
  open arrow at the class it refers to, multiplicities at both ends (the field also stays
  in the attribute compartment, as in Hình 6.6);
* a use that is not a field (an HTTP call, a parameter, a returned type, the entity a
  repository stores) is a dependency: dashed line, open arrow;
* a repository extends JpaRepository: generalization, hollow triangle at the parent;
* relations between entities are those of the analysis (pt_bce.RELS): the field that
  holds them, multiplicities, the composition diamond on the whole.

Layout: classes stand in rows. Every connector leaves the bottom of the upper class and
enters the top of the lower one (or the bottom of a class of the same row), and runs
horizontally only in the channel between two rows. In each channel the horizontal runs
get levels from the vertical-constraint graph of channel routing: a run that has an end
inside the span of another run must lie above it (an upper end) or below it (a lower
end), so two connectors cross only where the order of their ends makes it unavoidable.
A connector that skips a row passes it through the gap between two classes.

Visual Paradigm fits each class box to its text: build_tk.py records the real sizes in
vp_sizes.json after each build, so the second build anchors every line on the real box.
"""
from __future__ import annotations

import json
from pathlib import Path

from classgen import ClassDiagram, estimate
from code_model import ClassModel, Member
import pt_bce

FONT = 13
SIZES = Path(__file__).with_name("vp_sizes.json")

# Room in a channel: from the upper class to the first run, between runs, from the
# last run to the lower class (the multiplicities stand beside the vertical ends). With a
# last segment shorter than about 50 px Visual Paradigm drops the last bend of a line that
# comes in from the right and pulls its end to the corner of the class.
TOP, STEP, BOTTOM, EMPTY = 24, 13, 64, 70
HEAD, FOOT, PAD = 52, 18, 18     # a package round a group of classes: title, bottom, sides

# ----------------------------------------------------------------------------- models
# Types of the screen components named in pt_bce.SCREENS: the Ant Design component of a
# form field, the declared type of a state or query result, Button for an action.
PAGE_TYPES = {
    "UploadPage": {"documentCode": "Input", "title": "Input", "category": "Radio.Group",
                   "authority": "Radio.Group", "sensitivity": "Radio.Group", "allowedRoles": "Checkbox.Group",
                   "ownerEmail": "Input", "file": "File | null", "task": "UploadTicket | null", "upload": "Button"},
    "ReviewQueuePage": {"pending": "PendingReview[]", "approve": "Button"},
    "GovernancePanel": {"reason": "Input.TextArea", "approve": "Button", "reject": "Button"},
    "ChatPage": {"input": "string", "messages": "ChatMessage[]", "sessions": "ChatSession[]", "send": "Button",
                 "rate": "Button", "startNewChat": "Button", "selectSession": "Button", "openCitation": "Button"},
    "CitationModal": {"citation": "Citation", "pdf": "PdfState", "onClose": "() => void"},
    "LoginPage": {"email": "Input", "password": "Input.Password", "note": "Input.TextArea",
                  "error": "string | null", "submit": "Button", "sendForgot": "Button"},
    "ChangePasswordForm": {"currentPassword": "Input.Password", "newPassword": "Input.Password",
                           "confirmPassword": "Input.Password", "error": "string | null", "submit": "Button"},
    "LeavePage": {"range": "StableRangePicker", "reason": "Input.TextArea", "statusFilter": "string",
                  "balance": "LeaveBalance", "filteredLeaves": "LeaveRequest[]", "create": "Button",
                  "cancel": "Button"},
    "ApprovalsPage": {"pending": "LeaveRequest[]", "history": "LeaveRequest[]", "comment": "Input.TextArea",
                      "decision": "Button"},
    "TicketsPage": {"title": "Input", "description": "Input.TextArea", "category": "Radio.Group",
                    "priority": "Radio.Group", "attachment": "File | null", "classification": "Classification | null",
                    "filtered": "Ticket[]", "create": "Button", "classify": "Button", "reopen": "Button"},
    "TicketQueuePage": {"query": "string", "priorityFilter": "string", "category": "Radio.Group",
                        "priority": "Radio.Group", "comment": "Input.TextArea", "note": "Input.TextArea",
                        "filtered": "Ticket[]", "assign": "Button", "reclassify": "Button", "resolve": "Button",
                        "close": "Button"},
}


# Visual Paradigm reads "Radio.Group" as the class Group in a package Radio and prints only
# "Group"; fix_vp_svg.restore_dotted_types writes the full name back into the figure. (A
# look-alike dot, U+2024, makes Visual Paradigm move the box off its place.)


def page(name: str) -> ClassModel:
    path, comps = pt_bce.SCREENS[name]
    attrs = [Member(f"{pre}{code[0].upper()}{code[1:]}", PAGE_TYPES[name][code], "private")
             for pre, code in comps]
    return ClassModel(name, "", attrs, [], f"frontend/src/{path}")


# The methods a repository inherits from Spring Data's JpaRepository<T, ID>; a diagram
# shows those its services call (verify_diagrams.py checks each against the code).
JPA_OPS = {
    "save": ("save(entity: T)", "T"),
    "saveAll": ("saveAll(entities: Iterable<T>)", "List<T>"),
    "findById": ("findById(id: ID)", "Optional<T>"),
    "findAllById": ("findAllById(ids: Iterable<ID>)", "List<T>"),
    "findAll": ("findAll()", "List<T>"),
    "delete": ("delete(entity: T)", "void"),
}
JPA = "JpaRepository<T, ID>"


def jpa(*ops: str) -> ClassModel:
    return ClassModel(JPA, "", [], [Member(JPA_OPS[o][0], JPA_OPS[o][1], "public") for o in ops],
                      "org.springframework.data.jpa.repository.JpaRepository")


def plain(model: ClassModel) -> ClassModel:
    """The design class without the Spring stereotype code_model reads off the annotation."""
    return ClassModel(model.name, "", list(model.attributes), list(model.operations), model.source)


def _sizes() -> dict:
    try:
        return json.loads(SIZES.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


# ----------------------------------------------------------------------------- routing
class End:
    """Where a connector meets one side of a channel: a pin on a class edge, or a via
    (the connector passing a row through the gap between two classes)."""

    def __init__(self, key=None, side=None, row=None):
        self.key, self.side, self.row = key, side, row      # side: "top" | "bottom"; row: of a via
        self.x = 0
        self.far = 0.0

    @property
    def via(self):
        return self.key is None


class Hop:
    """A connector (or several generalizations to one parent) inside one channel."""

    def __init__(self, ch, tops, bots, nets):
        self.ch, self.tops, self.bots, self.nets = ch, tops, bots, nets
        self.level = None
        self.height = 1

    def xs(self):
        return [e.x for e in self.tops + self.bots]

    def span(self):
        xs = self.xs()
        return min(xs), max(xs)

    def straight(self):
        return len(self.tops) == 1 and len(self.bots) == 1 and abs(self.tops[0].x - self.bots[0].x) <= 1


class Net:
    def __init__(self, kind, a, b, label="", mult=None, ends=None, named=False):
        self.kind, self.a, self.b, self.label = kind, a, b, label
        self.mult, self.ends, self.named = mult, ends, named
        self.hops: list[Hop] = []
        self.first = self.last = None      # End on the upper class, End on the lower class
        self.conn = None


def _order(n, edges):
    """A vertex order that keeps as many edges (u before v) as it can (Eades, Lin, Smyth)."""
    left, right = [], []
    alive = set(range(n))
    out = {i: set() for i in range(n)}
    inc = {i: set() for i in range(n)}
    for u, v in edges:
        out[u].add(v)
        inc[v].add(u)
    while alive:
        changed = True
        while changed:
            changed = False
            for v in sorted(alive):
                if not (out[v] & alive):
                    right.insert(0, v)
                    alive.discard(v)
                    changed = True
                elif not (inc[v] & alive):
                    left.append(v)
                    alive.discard(v)
                    changed = True
        if alive:
            v = max(sorted(alive), key=lambda u: len(out[u] & alive) - len(inc[u] & alive))
            left.append(v)
            alive.discard(v)
    return left + right


def assign_levels(hops, gap=10):
    """Levels of the horizontal runs in one channel (0 = highest); returns the count."""
    runs = [h for h in hops if not h.straight()]
    n = len(runs)
    spans = [h.span() for h in runs]
    edges = set()
    for i, hi in enumerate(runs):
        for j, (lo, up) in enumerate(spans):
            if i == j:
                continue
            if any(lo < e.x < up for e in hi.tops):
                edges.add((i, j))                       # i above j
            if any(lo < e.x < up for e in hi.bots):
                edges.add((j, i))                       # j above i
    order = _order(n, edges)
    pos = {v: k for k, v in enumerate(order)}
    keep = [(u, v) for u, v in edges if pos[u] < pos[v]]
    preds = {v: [u for u, w in keep if w == v] for v in range(n)}
    level = {}
    for v in order:
        lv = max([level[u] + runs[v].height for u in preds[v]] or [runs[v].height - 1])
        while any(abs(l2 - lv) < max(runs[v].height, runs[u].height) and
                  spans[u][0] - gap < spans[v][1] and spans[v][0] - gap < spans[u][1]
                  for u, l2 in level.items()):
            lv += 1
        level[v] = lv
    for v, h in enumerate(runs):
        h.level = level[v]
    return max(level.values()) + 1 if level else 0


class Design:
    """One design class diagram: rows of classes, connectors routed in the channels."""

    def __init__(self, project, name, gap=50, x0=10, y0=10):
        self.p, self.name = project, name
        self.cd = ClassDiagram(project, name, font=FONT)
        self.rows: list[tuple[list, int]] = []
        self.models: dict[str, ClassModel] = {}
        self.nets: list[Net] = []
        self.gap, self.x0, self.y0 = gap, x0, y0
        self.cache = _sizes().get(name, {})
        self.box = {}                  # key -> [x, y, w, h]
        self.frames = []               # (label, keys): a package drawn round those classes
        # nest the links between two classes of one row inside the links that leave the
        # row: on an edge, the nearer the other end of such a link, the further out its pin
        self.nest_same_row = False

    # ------------------------------------------------------------------ content
    def row(self, *items, gap=None):
        """items: (key, model) or (key, model, extra space before it)."""
        out = []
        for it in items:
            key, model = it[0], it[1]
            self.models[key] = plain(model)
            out.append((key, it[2] if len(it) > 2 else 0))
        self.rows.append((out, gap or self.gap))

    def field(self, a, b, many=False, ma="1"):
        """a has a field of type b (or a collection of b): one-way association a -> b."""
        self.nets.append(Net("Association", a, b, mult=(ma, "0..*" if many else "1"),
                             ends=({"nav": "false"}, {"nav": "true"})))

    def rel(self, a, b, ma, mb, name, agg=""):
        """A relation of the analysis (pt_bce.RELS): named by its field, diamond on a."""
        self.nets.append(Net("Association", a, b, name, mult=(ma, mb),
                             ends=({"agg": agg} if agg else {}, {}), named=True))

    def dep(self, a, b, label=""):
        self.nets.append(Net("Dependency", a, b, label))

    def gen(self, child, parent):
        self.nets.append(Net("Generalization", child, parent))

    def frame(self, label, *keys):
        self.frames.append((label, keys))

    # ------------------------------------------------------------------ sizes
    def size(self, key):
        m = self.models[key]
        same = [k for k in self.order if self.models[k].name == m.name]
        cached = self.cache.get(f"{m.name}#{same.index(key)}")
        if cached:
            # 2 px over the fitted size: given exactly that size, Visual Paradigm drops the
            # end points of the dependencies into the class and pulls them to its corner
            return cached[0] + 2, cached[1] + 2
        w, h = estimate(m, "", True, FONT)
        return max(int(w * 0.82), int(len(m.name) * 8.2 + 26)), h

    # ------------------------------------------------------------------ layout
    def build(self):
        self.order = [k for r, _ in self.rows for k, _ in r]
        self.rowof = {k: i for i, (r, _) in enumerate(self.rows) for k, _ in r}
        for k in self.order:
            w, h = self.size(k)
            self.box[k] = [0, 0, w, h]
        self._place_x()
        self._hops()
        self._vias()
        self._pins()
        levels = {c: assign_levels([h for h in self.all_hops if h.ch == c]) for c in range(len(self.rows))}
        self._place_y(levels)
        self._draw()
        return self.cd

    def _place_x(self):
        widths = []
        for r, gap in self.rows:
            widths.append(sum(self.box[k][2] + dx for k, dx in r) + gap * (len(r) - 1))
        self.width = max(widths)
        for (r, gap), rw in zip(self.rows, widths):
            x = self.x0 + (self.width - rw) // 2
            for k, dx in r:
                x += dx
                self.box[k][0] = x
                x += self.box[k][2] + gap

    def cx(self, k):
        b = self.box[k]
        return b[0] + b[2] / 2

    def _hops(self):
        """Split each connector into its hops, one per channel it crosses."""
        self.all_hops = []
        gens = {}
        for net in self.nets:
            ra, rb = self.rowof[net.a], self.rowof[net.b]
            if ra == rb:
                ea, eb = End(net.a, "bottom"), End(net.b, "bottom")
                net.first, net.last = ea, eb
                net.hops = [Hop(ra, [ea, eb], [], [net])]
                self.all_hops += net.hops
                continue
            up, lo = (net.a, net.b) if ra < rb else (net.b, net.a)
            r0, r1 = min(ra, rb), max(ra, rb)
            first = End(up, "bottom")
            if net.kind == "Generalization":
                # one triangle: every generalization to a parent from one row shares its pin
                key = (net.b, r0, r1)
                if key in gens:
                    hop = gens[key]
                    hop.tops.append(first)
                    hop.nets.append(net)
                    net.first, net.last, net.hops = first, hop.bots[0], [hop]
                    continue
            ends = [first] + [End(row=r) for r in range(r0 + 1, r1)] + [End(lo, "top")]
            net.first, net.last = ends[0], ends[-1]
            net.hops = [Hop(r0 + i, [ends[i]], [ends[i + 1]], [net]) for i in range(len(ends) - 1)]
            if net.kind == "Generalization" and r1 == r0 + 1:
                gens[(net.b, r0, r1)] = net.hops[0]
            self.all_hops += net.hops
        for net in self.nets:
            if net.named:                       # the name stands above the run: two levels
                for h in net.hops:
                    h.height = 2

    def _vias(self):
        """A connector passing a row goes through the gap nearest its straight line."""
        by_row = {}
        for net in self.nets:
            if len(net.hops) < 2:
                continue
            ends = [net.hops[0].tops[0]] + [h.bots[0] for h in net.hops]
            x0, x1 = self.cx(ends[0].key), self.cx(ends[-1].key)
            for i, e in enumerate(ends[1:-1], 1):
                e.far = x0 + (x1 - x0) * i / (len(ends) - 1)
                by_row.setdefault(e.row, []).append(e)
        for r, vias in by_row.items():
            keys = sorted((k for k, _ in self.rows[r][0]), key=lambda k: self.box[k][0])
            edges = [self.x0 - 40] + [v for k in keys for v in (self.box[k][0], self.box[k][0] + self.box[k][2])] \
                + [self.x0 + self.width + 40]
            gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
            slot = {}
            for e in vias:
                g = min(gaps, key=lambda g: 0 if g[0] <= e.far <= g[1] else min(abs(e.far - g[0]), abs(e.far - g[1])))
                slot.setdefault(g, []).append(e)
            for (lo, hi), es in slot.items():
                es.sort(key=lambda e: e.far)
                for i, e in enumerate(es):
                    e.x = int(lo + (hi - lo) * (i + 1) / (len(es) + 1))

    def _pins(self):
        sides = {}
        for h in self.all_hops:
            for e in h.tops + h.bots:
                if not e.via:
                    sides.setdefault((e.key, e.side), [])
                    if e not in sides[(e.key, e.side)]:
                        sides[(e.key, e.side)].append(e)
        for e in (e for es in sides.values() for e in es):
            e.x = self.cx(e.key)

        def other(e):
            for h in self.all_hops:
                if e in h.tops or e in h.bots:
                    rest = [o for o in h.tops + h.bots if o is not e and (e in h.bots) != (o in h.bots)]
                    if not rest:            # a link inside one row: the other class of the row
                        rest = [o for o in h.tops if o is not e]
                    return sum(o.x for o in rest) / len(rest)
            return e.x

        same_row = {id(e) for h in self.all_hops if not h.bots for e in h.tops}

        for _ in range(3):
            for (k, side), es in sides.items():
                for e in es:
                    e.far = other(e)
                    if self.nest_same_row and id(e) in same_row:
                        d = e.far - self.cx(e.key)
                        e.far = (1e6 - abs(d)) * (1 if d >= 0 else -1)
                es.sort(key=lambda e: (e.far, id(e.far)))
                x, _, w, _ = self.box[k]
                fr = pt_bce.spread(len(es), 0.12, 0.88) if len(es) > 1 else [0.5]
                for e, f in zip(es, fr):
                    e.x = int(x + w * f)
            self._straighten(sides)

    def _straighten(self, sides):
        """A hop between two pins alone on their edges runs straight down where it can."""
        def free(e):
            return e.via or len(sides[(e.key, e.side)]) == 1

        def rng(e):
            if e.via:
                return e.x, e.x
            x, _, w, _ = self.box[e.key]
            return x + 16, x + w - 16
        for h in self.all_hops:
            if len(h.tops) != 1 or len(h.bots) != 1:
                continue
            a, b = h.tops[0], h.bots[0]
            if free(a) and free(b):
                lo, hi = max(rng(a)[0], rng(b)[0]), min(rng(a)[1], rng(b)[1])
                if lo <= hi:
                    x = int(min(max((a.x + b.x) / 2, lo), hi))
                    if not a.via:
                        a.x = x
                    if not b.via:
                        b.x = x
            elif free(a) and not a.via and rng(a)[0] <= b.x <= rng(a)[1]:
                a.x = b.x
            elif free(b) and not b.via and rng(b)[0] <= a.x <= rng(b)[1]:
                b.x = a.x

    def _place_y(self, levels):
        framed = {self.rowof[keys[0]] for _, keys in self.frames}
        y = self.y0
        self.row_y, self.row_h, self.chan_top, self.frame_bottom = [], [], [], {}
        for i, (r, _) in enumerate(self.rows):
            if i in framed:
                y += HEAD
            for k, _ in r:
                self.box[k][1] = y
            h = max(self.box[k][3] for k, _ in r)
            self.row_y.append(y)
            self.row_h.append(h)
            self.chan_top.append(y + h)
            n = levels.get(i, 0)
            nxt = y + h + (TOP + (n - 1) * STEP + BOTTOM if n else EMPTY)
            if i in framed:
                # the package closes under the links drawn between its own classes
                inner = [hp.level for hp in self.all_hops if hp.ch == i and not hp.bots and hp.level is not None]
                bottom = y + h + (TOP + max(inner) * STEP + FOOT if inner else FOOT)
                self.frame_bottom[i] = bottom
                nxt = max(nxt, bottom + 24)
            y = nxt

    def level_y(self, hop):
        return self.chan_top[hop.ch] + TOP + hop.level * STEP

    # ------------------------------------------------------------------ drawing
    def _draw(self):
        parent = {}
        for n, (label, keys) in enumerate(self.frames):
            i = self.rowof[keys[0]]
            assert all(self.rowof[k] == i for k in keys), f"frame {label}: one row only"
            x0 = min(self.box[k][0] for k in keys) - PAD
            x1 = max(self.box[k][0] + self.box[k][2] for k in keys) + PAD
            y0 = self.row_y[i] - HEAD
            pkg = self.cd.package(f"pkg{n}", label, x0, y0, x1 - x0, self.frame_bottom[i] - y0)
            for k in keys:
                parent[k] = pkg
        for k in self.order:
            x, y, w, h = self.box[k]
            self.cd.cls(k, self.models[k], x, y, w, h, stereotype="", fit=True, parent=parent.get(k))
        for net in self.nets:
            self._connect(net)
        for net in self.nets:
            if net.label:
                self._label(net)

    def _points(self, net):
        b = self.box
        if net.hops and len(net.hops) == 1 and not net.hops[0].bots:          # within one row
            hop = net.hops[0]
            y = self.level_y(hop)
            ea, eb = net.first, net.last
            return [(ea.x, b[ea.key][1] + b[ea.key][3]), (ea.x, y), (eb.x, y), (eb.x, b[eb.key][1] + b[eb.key][3])]
        first = net.first
        pts = [(first.x, b[first.key][1] + b[first.key][3])]
        x = first.x
        for hop in net.hops:
            nxt = hop.bots[0]
            if hop.level is not None and not hop.straight():
                y = self.level_y(hop)
                pts += [(x, y), (nxt.x, y)]
            x = nxt.x
        last = net.last
        pts.append((last.x, b[last.key][1]))
        return pts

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
        pts = self._clean(self._points(net))
        upper = net.first.key
        src, dst = (net.b, net.a) if net.kind == "Generalization" else (net.a, net.b)
        if self.rowof[net.a] != self.rowof[net.b] and src != upper:
            pts = pts[::-1]
        net.conn = self.cd.link(net.kind, src, dst, net.label if net.named or net.kind == "Dependency" else "",
                                points=pts)
        net.points = pts
        if net.kind == "Association":
            rel = self.p.relations[-1]
            rel.mult = net.mult
            rel.ends = net.ends

    def _label(self, net):
        """The name above the longest horizontal run, where no other line passes it;
        a dependency's label beside the vertical end at its arrow."""
        text = net.label
        box = int(7.4 * len(text)) + 16
        half = int(2.65 * len(text)) + 2
        pts = net.points
        others = [n.points for n in self.nets if n is not net and n.points]
        if net.kind == "Dependency" or not any(p[1] == q[1] for p, q in zip(pts, pts[1:])):
            # beside a vertical run, at the spot nearest its middle that touches no class,
            # trying the longest runs first (a straight link may carry a middle point)
            runs, k = [], 0
            while k < len(pts) - 1:
                j = k
                while j + 1 < len(pts) and pts[j + 1][0] == pts[k][0]:
                    j += 1
                if j > k:
                    runs.append((abs(pts[j][1] - pts[k][1]), pts[k], pts[j]))
                k = max(j, k + 1)
            boxes = list(self.box.values())

            def free(lx, ly):
                return not any(lx < bx + bw + 4 and lx + 7.4 * len(text) > bx - 4 and ly - 12 < by + bh
                               and ly + 12 > by for bx, by, bw, bh in boxes)
            for _, (x, ya), (_, yb) in sorted(runs, reverse=True):
                lo, hi = sorted((ya, yb))
                mid = (lo + hi) // 2
                for ymid in sorted(range(lo + 14, hi - 13, 4), key=lambda v: abs(v - mid)):
                    if free(x + 8, ymid):
                        net.conn.label_xy = (x + 8 + half - box // 2, ymid - 9)
                        return
            _, (x, ya), (_, yb) = max(runs)
            ymid = (ya + yb) // 2
            net.conn.label_xy = (x + 8 + half - box // 2, ymid - 9)
            return
        runs = sorted(((abs(p[0] - q[0]), p, q) for p, q in zip(pts, pts[1:]) if p[1] == q[1]), reverse=True)
        for _, p, q in runs:
            y = p[1]
            lo, hi = min(p[0], q[0]), max(p[0], q[0])
            crossing = [s[0] for o in others for s, t in zip(o, o[1:])
                        if s[0] == t[0] and min(s[1], t[1]) <= y and max(s[1], t[1]) >= y - 18]
            mid = (lo + hi) // 2
            for pad in (10, 6, 3):
                spots = [cx for cx in range(lo + half + pad, hi - half - pad + 1, 2)
                         if not any(cx - half - pad <= x <= cx + half + pad for x in crossing)]
                if spots:
                    cx = min(spots, key=lambda c: abs(c - mid))
                    net.conn.label_xy = (cx - box // 2 + 6, y - 19)
                    return
        print(f"{self.name}: no free spot for the name {text!r}")


# ============================================================================ diagrams
from code_model import java_calls, java_class, java_interface, py_class, py_module  # noqa: E402


def JT(rel):
    return java_class(rel, typed=True)


def K(model, attributes=None, operations=None):
    return model.keep(attributes, operations)


def uses(callers, type_name):
    """The methods the shown operations of callers [(rel, model)] call on their fields of
    type type_name (code_model.java_calls)."""
    out = set()
    for rel, model in callers:
        calls = java_calls(rel, [o.name for o in model.operations])
        for a in model.attributes:
            if a.type == type_name:
                out |= calls.get(a.name, set())
    return out


def serving(model, callers):
    """A class that serves the function: the operations the callers call on it."""
    used = uses(callers, model.name)
    return model.keep(None, [o.name for o in model.operations if o.name.split("(")[0] in used])


def module(rel, ops, name=None):
    """An ai-service module drawn as a class named by its file (chat.py): its functions."""
    m = py_module(rel, typed=True)
    return ClassModel(name or Path(rel).name, "", [], m.keep([], ops).operations, m.source)


class Repos:
    """The repositories of one diagram: each with the methods of its own the function
    calls, and one JpaRepository with the inherited ones it calls."""

    def __init__(self, callers):
        self.callers, self.inherited = callers, set()

    def __call__(self, rel, name=None):
        model = java_interface(rel, name) if name else JT(rel)
        used = uses(self.callers, model.name)
        self.inherited |= used & set(JPA_OPS)
        return model.keep(None, [o.name for o in model.operations if o.name.split("(")[0] in used])

    def jpa(self):
        return jpa(*[o for o in JPA_OPS if o in self.inherited])


UPLOAD = ("upload(documentCode: String, title: String, category: String, allowedRoles: String, "
          "authority: String, domain: String, sensitivity: String, ownerEmail: String, file: MultipartFile)")


def document_upload(p):
    """TK2_2: upload a document and review its version (document-service)."""
    d = Design(p, "TK2_2_lop_backend_tai_lieu")
    D = "document-service:document/"
    ds = K(JT(D + "DocumentService"), None, [UPLOAD, "uploadVersion", "retry", "status", "createTask",
                                              "requireMayAddVersion", "initialReviewStatus", "normalizeCode", "store"])
    rs = K(JT(D + "DocumentReviewService"), None, [
        "pending", "approve", "reject", "onVersionAwaitingReview", "uploadedByCurrentUser", "tellUploader",
        "pendingVersion", "createTask", "requireReviewer", "cleanNote"])
    iq = K(JT(D + "IngestionQueue"), None, ["submit"])
    repo = Repos([(D + "DocumentService", ds), (D + "DocumentReviewService", rs), (D + "IngestionQueue", iq)])
    d.row(("up", page("UploadPage")), ("rq", page("ReviewQueuePage")), ("gp", page("GovernancePanel")), gap=70)
    d.row(("dc", K(JT(D + "DocumentController"), None, [UPLOAD, "uploadVersion", "retry"])),
          ("rc", K(JT(D + "DocumentReviewController"), None, ["pending", "approve", "reject"])), gap=90)
    d.row(("ic", JT(D + "IngestionController")), ("iq", iq), gap=90)
    d.row(("ds", ds), ("rs", rs), gap=70)
    d.row(("dr", repo(D + "DocumentRepository")), ("vr", repo(D + "DocumentVersionRepository")),
          ("tr", repo(D + "IngestionTaskRepository")), gap=50)
    d.row(("de", JT(D + "DocumentEntity")), ("ve", JT(D + "DocumentVersionEntity")),
          ("jpa", repo.jpa()), ("te", JT(D + "IngestionTaskEntity")), gap=60)
    d.dep("up", "dc")
    d.dep("up", "ic")
    d.dep("rq", "rc")
    d.dep("gp", "rc")
    d.field("dc", "ds")
    d.field("ic", "ds")
    d.field("rc", "rs")
    for svc in ("ds", "rs"):
        for t in ("dr", "vr", "tr", "iq"):
            d.field(svc, t)
    d.field("iq", "tr")
    d.field("iq", "vr")
    for r, ent in (("dr", "de"), ("vr", "ve"), ("tr", "te")):
        d.dep(r, ent)
        d.gen(r, "jpa")
    d.rel("de", "ve", "1", "1..*", "documentId", "Composited")
    d.rel("ve", "te", "1", "0..*", "versionId")
    return d.build()


def document_ingestion(p):
    """TK2_3: the ingestion pipeline (document-service and the ai-service endpoints it calls)."""
    d = Design(p, "TK2_3_lop_backend_nap_tai_lieu")
    D = "document-service:document/"
    iq = JT(D + "IngestionQueue")
    is_ = K(JT(D + "IngestionService"), None, ["process", "publish", "buildAiChunks", "buildPageChunks", "markCurrent",
                                                "dropSupersededVectors", "fail", "updateTask", "newTaskId"])
    callers = [(D + "IngestionQueue", iq), (D + "IngestionService", is_)]
    repo = Repos(callers)
    aic = JT(D + "AiIngestClient")
    d.row(("iq", iq), ("is", is_), ("ig", module("app/api/v1/ingest.py", ["ingest_chunks", "delete_document_vectors"])),
          gap=60)
    d.row(("pp", serving(JT(D + "PdfProcessor"), callers)), ("pc", serving(JT(D + "AiParseClient"), callers)),
          ("ac", K(aic, None, ["ingest", "deleteVersionVectors", "indexChanged"])),
          ("ep", serving(JT("platform-common:messaging/EventPublisher"), [(D + "AiIngestClient", aic)])), gap=50)
    d.row(("dr", repo(D + "DocumentRepository")), ("vr", repo(D + "DocumentVersionRepository")),
          ("cr", repo(D + "DocumentChunkRepository")), ("tr", repo(D + "IngestionTaskRepository")), gap=40)
    d.row(("ex", module("app/api/v1/extract.py", ["extract_pdf"])), ("de", JT(D + "DocumentEntity")),
          ("ve", JT(D + "DocumentVersionEntity")), ("ce", JT(D + "DocumentChunkEntity")),
          ("jpa", repo.jpa()), ("te", JT(D + "IngestionTaskEntity")), gap=50)
    d.field("iq", "is")
    d.field("iq", "tr")
    d.field("iq", "vr")
    for t in ("dr", "vr", "cr", "tr", "pp", "pc", "ac"):
        d.field("is", t)
    d.field("ac", "ep")
    d.dep("pc", "ex", "POST /api/v1/extract")
    d.dep("ac", "ig", "POST /api/v1/ingest")
    for r, ent in (("dr", "de"), ("vr", "ve"), ("cr", "ce"), ("tr", "te")):
        d.dep(r, ent)
        d.gen(r, "jpa")
    d.rel("de", "ve", "1", "1..*", "documentId", "Composited")
    d.rel("ve", "ce", "1", "0..*", "versionId", "Composited")
    d.rel("ve", "te", "1", "0..*", "versionId")
    return d.build()


def question_answering(p):
    """TK2_4: a question in the chat, its history and the cited page (assistant-service)."""
    d = Design(p, "TK2_4_lop_backend_hoi_dap")
    A = "assistant-service:"
    ch = K(JT(A + "chat/ChatHistoryService"), None, ["ask", "contextOf", "mySessions", "session", "feedback", "delete",
                                                     "ownSession", "citationView"])
    repo = Repos([(A + "chat/ChatHistoryService", ch)])
    R = A + "chat/ChatRepositories"
    d.row(("cp", page("ChatPage")), ("cm", page("CitationModal")), gap=120)
    d.row(("hc", K(JT(A + "chat/ChatHistoryController"), None, ["sessions", "session", "delete", "feedback"])),
          ("gc", K(JT(A + "ai/AiGatewayController"), None, ["chat"])),
          ("dc", K(JT("document-service:document/DocumentController"), None, ["chunkHighlightedPdf"])), gap=60)
    d.row(("ch", ch), ("gs", K(JT(A + "ai/AiGatewayService"), None, ["chat"])), gap=80)
    d.row(("sr", repo(R, "ChatSessionRepository")), ("mr", repo(R, "ChatMessageRepository")),
          ("cr", repo(R, "ChatCitationRepository")), gap=40)
    d.row(("se", JT(A + "chat/ChatSessionEntity")), ("me", JT(A + "chat/ChatMessageEntity")),
          ("ce", JT(A + "chat/ChatCitationEntity")), ("jpa", repo.jpa()), gap=50)
    d.dep("cp", "hc")
    d.dep("cp", "gc")
    d.dep("cm", "dc")
    d.field("hc", "ch")
    d.field("gc", "ch")
    d.field("gc", "gs")
    d.field("ch", "gs")
    for r, ent in (("sr", "se"), ("mr", "me"), ("cr", "ce")):
        d.field("ch", r)
        d.dep(r, ent)
        d.gen(r, "jpa")
    d.rel("se", "me", "1", "0..*", "sessionId", "Composited")
    d.rel("me", "ce", "1", "0..*", "messageId", "Composited")
    return d.build()


def ai_gateway(p):
    """TK2_7: the gateway a question passes on its way to ai-service (assistant-service)."""
    d = Design(p, "TK2_7_lop_backend_cong_ai")
    A = "assistant-service:"
    gs = K(JT(A + "ai/AiGatewayService"), None, ["chat", "sanitize", "forward", "audit"])
    callers = [(A + "ai/AiGatewayService", gs)]
    repo = Repos(callers)
    d.row(("ch", K(JT(A + "chat/ChatHistoryService"), [], ["ask"])))
    d.row(("gs", gs))
    d.row(("rl", serving(JT(A + "ai/AiRateLimiter"), callers)), ("ac", serving(JT(A + "ai/AiAnswerCache"), callers)),
          ("cl", serving(JT(A + "ai/AiGatewayClient"), callers)), ("ar", repo(A + "ai/AiAuditLogRepository")), gap=40)
    d.row(("py", module("app/api/v1/chat.py", ["ask_document_question"])), ("ae", JT(A + "ai/AiAuditLogEntity")),
          ("jpa", repo.jpa()), gap=60)
    d.field("ch", "gs")
    for t in ("rl", "ac", "cl", "ar"):
        d.field("gs", t)
    d.dep("cl", "py", "POST /api/v1/chat/ask")
    d.dep("ar", "ae")
    d.gen("ar", "jpa")
    return d.build()


def ai_answering(p):
    """TK2_6: the agent and the retrieval in ai-service."""
    d = Design(p, "TK2_6_lop_ai_hoi_dap")
    P = lambda spec: py_class(spec, typed=True)  # noqa: E731
    d.row(("chat", module("app/api/v1/chat.py", ["get_rag_service", "get_agent", "ask_document_question",
                                                  "agent_rules"])))
    d.row(("ag", K(P("app/agent/agent.py:RuleBasedAgent"), ["rag", "retrieve", "kb_attribute"], ["ask"])))
    d.row(("per", module("app/agent/perception.py", ["perceive"])), ("rul", module("app/agent/rules.py", ["match"])),
          ("rt", K(P("app/agent/tools.py:RetrieveTool"), ["name", "rag"], ["__call__"])),
          ("kt", K(P("app/agent/tools.py:KBAttributeTool"), ["name", "source_type"], ["__call__"])), gap=50)
    d.row(("rag", K(P("app/rag_service.py:RAGService"), ["retriever", "graph_source_type"], [
        "ask", "retrieve_hits", "_fuse_hits", "_build_context_and_citations", "_verify_answer"])))
    d.row(("vr", K(P("app/retriever.py:VectorRetriever"), ["embedding", "qdrant", "reranker"], ["search"])),
          ("pol", module("app/answer_policy.py", ["select_evidence"])),
          ("gsv", module("app/knowledge_graph/service.py", ["graph_search", "graph_hit_from_row"])),
          ("llm", module("app/llm_client.py", ["resolve_llm", "chat_completion"])), gap=50)
    d.row(("em", K(P("app/embedding_service.py:EmbeddingService"), ["model_name", "model"], ["embed_query"])),
          ("qd", K(P("app/qdrant_service.py:QdrantService"), ["collection_name", "client"], [])),
          ("rr", K(P("app/reranker_service.py:RerankerService"), ["enabled"], ["rerank"])),
          ("ns", K(P("app/knowledge_graph/store.py:Neo4jStore"), ["database", "driver"], [
              "graph_candidates", "expand_from_chunks", "attribute_values", "select_agent_rule", "agent_rules"])), gap=50)
    d.dep("chat", "ag")
    d.dep("chat", "rag")
    d.field("ag", "rag")
    d.field("ag", "rt")
    d.field("ag", "kt")
    d.dep("ag", "per")
    d.dep("ag", "rul")
    d.field("rt", "rag")
    d.dep("kt", "ns")
    d.dep("rul", "ns")
    d.field("rag", "vr")
    for t in ("pol", "gsv", "llm"):
        d.dep("rag", t)
    for t in ("em", "qd", "rr"):
        d.field("vr", t)
    d.dep("gsv", "ns")
    return d.build()


def leave(p):
    """TK2_8: ask for leave, decide on it and see its history (workplace-service). The
    shared classes it holds (CurrentAccount, NotificationService, ApprovalLog) are drawn in TK2_10."""
    d = Design(p, "TK2_8_lop_backend_nghi_phep")
    W = "workplace-service:"
    ls = K(JT(W + "leave/LeaveService"), None, ["list", "balance", "create", "approve", "reject", "cancel", "history",
                                                "decide", "mayDecide", "canDecide", "balanceOf", "countWorkingDays",
                                                "requirePending", "find"])
    callers = [(W + "leave/LeaveService", ls)]
    repo = Repos(callers)
    d.row(("lp", page("LeavePage")), ("ap", page("ApprovalsPage")), gap=120)
    d.row(("lc", JT(W + "leave/LeaveController")))
    d.row(("ls", ls))
    d.row(("lr", repo(W + "leave/LeaveRequestRepository")))
    d.row(("us", JT(W + "user/User")), ("le", JT(W + "leave/LeaveRequestEntity")),
          ("ae", JT(W + "approval/ApprovalEntity")), ("jpa", repo.jpa()), gap=60)
    d.dep("lp", "lc")
    d.dep("ap", "lc")
    d.field("lc", "ls")
    d.field("ls", "lr")
    d.dep("lr", "le")
    d.gen("lr", "jpa")
    d.rel("us", "le", "1", "0..*", "user")
    d.rel("us", "le", "0..1", "0..*", "approver")
    d.rel("us", "ae", "1", "0..*", "actor")
    d.rel("le", "ae", "1", "0..*", "requestId", "Composited")
    return d.build()


def workplace_shared(p):
    """TK2_10: the classes leave and tickets share in workplace-service: who is signed in,
    the notifications and the approval log, with what they store."""
    d = Design(p, "TK2_10_lop_workplace_dung_chung")
    W = "workplace-service:"
    ca = K(JT(W + "user/CurrentAccount"), None, ["user"])
    ns = K(JT(W + "notification/NotificationService"), None, ["notifyUser", "notifyRole", "approversOf"])
    al = K(JT(W + "approval/ApprovalLog"), None, ["record", "history", "truncate"])
    repo = Repos([(W + "user/CurrentAccount", ca), (W + "notification/NotificationService", ns),
                  (W + "approval/ApprovalLog", al)])
    d.row(("ls", K(JT(W + "leave/LeaveService"), [], [])), ("ts", K(JT(W + "ticket/TicketService"), [], [])), gap=200)
    d.row(("ns", ns), ("al", al), gap=80)
    d.row(("ca", ca))
    d.row(("nr", repo(W + "notification/NotificationRepository")), ("ur", repo(W + "user/UserRepository")),
          ("ar", repo(W + "approval/ApprovalRepository")), gap=50)
    d.row(("ne", JT(W + "notification/NotificationEntity")), ("us", JT(W + "user/User")),
          ("ae", JT(W + "approval/ApprovalEntity")), ("jpa", repo.jpa()), gap=60)
    for svc in ("ls", "ts"):
        for t in ("ca", "ns", "al"):
            d.field(svc, t)
    d.field("ns", "ca")
    d.field("ns", "nr")
    d.field("ns", "ur")
    d.field("ca", "ur")
    d.field("al", "ar")
    for r, ent in (("nr", "ne"), ("ur", "us"), ("ar", "ae")):
        d.dep(r, ent)
        d.gen(r, "jpa")
    d.rel("us", "ne", "1", "0..*", "userId")
    d.rel("us", "ae", "1", "0..*", "actor")
    return d.build()


def login(p):
    """TK2_5: sign in, ask for a password reset and change the password (identity-service)."""
    d = Design(p, "TK2_5_lop_backend_dang_nhap")
    I = "identity-service:"
    au = K(JT(I + "auth/AuthService"), None, ["login", "toResponse"])
    pr = K(JT(I + "reset/PasswordResetService"), None, ["request", "clean"])
    ps = K(JT(I + "user/ProfileService"), None, ["changePassword"])
    ca = K(JT(I + "user/CurrentAccount"), None, ["user"])
    callers = [(I + "auth/AuthService", au), (I + "reset/PasswordResetService", pr), (I + "user/ProfileService", ps),
               (I + "user/CurrentAccount", ca)]
    repo = Repos(callers)
    d.row(("lp", page("LoginPage")), ("cf", page("ChangePasswordForm")), gap=120)
    d.row(("ac", K(JT(I + "auth/AuthController"), None, ["login", "forgotPassword"])),
          ("mc", K(JT(I + "user/MeController"), None, ["changePassword"])), gap=80)
    d.row(("au", au), ("pr", pr), ("ps", ps), gap=50)
    d.row(("jw", serving(JT("platform-common:security/JwtService"), callers)), ("ev", serving(
        JT("platform-common:messaging/EventPublisher"), callers)), ("ca", ca),
          ("pp", K(JT(I + "user/PasswordPolicy"), None, ["check"])), gap=50)
    d.row(("ur", repo(I + "user/UserRepository")), ("rr", repo(I + "reset/PasswordResetRequestRepository")), gap=80)
    d.row(("us", JT(I + "user/User")), ("re", JT(I + "reset/PasswordResetRequestEntity")), ("jpa", repo.jpa()), gap=60)
    d.dep("lp", "ac")
    d.dep("cf", "mc")
    d.field("ac", "au")
    d.field("ac", "pr")
    d.field("mc", "ps")
    d.field("au", "ur")
    d.field("au", "jw")
    d.field("pr", "rr")
    d.field("pr", "ur")
    d.field("pr", "ev")
    d.field("ps", "ca")
    d.field("ps", "ur")
    d.field("ps", "jw")
    d.dep("ps", "pp")
    d.field("ca", "ur")
    for r, ent in (("ur", "us"), ("rr", "re")):
        d.dep(r, ent)
        d.gen(r, "jpa")
    d.rel("us", "re", "1", "0..*", "userId")
    return d.build()


def tickets(p):
    """TK2_9: open an IT request, let the AI classify it and handle it (workplace-service).
    The shared classes it calls are drawn in full in TK2_10."""
    d = Design(p, "TK2_9_lop_backend_yeu_cau_it")
    W = "workplace-service:"
    ts = JT(W + "ticket/TicketService")
    callers = [(W + "ticket/TicketService", ts)]
    repo = Repos(callers)
    d.row(("tp", page("TicketsPage")), ("qp", page("TicketQueuePage")), gap=120)
    d.row(("tc", JT(W + "ticket/TicketController")))
    d.row(("ts", ts))
    d.row(("st", serving(JT(W + "ticket/TicketAttachmentStore"), callers)),
          ("tr", repo(W + "ticket/TicketRepository")),
          ("cl", serving(JT(W + "ai/AiGatewayClient"), callers)), gap=60)
    d.row(("us", JT(W + "user/User")), ("te", JT(W + "ticket/TicketEntity")),
          ("ae", JT(W + "approval/ApprovalEntity")), ("jpa", repo.jpa()),
          ("py", module("app/api/v1/tickets.py", ["classify_ticket", "suggest_handling"])), gap=50)
    d.dep("tp", "tc")
    d.dep("qp", "tc")
    d.field("tc", "ts")
    for t in ("st", "tr", "cl"):
        d.field("ts", t)
    d.dep("tr", "te")
    d.gen("tr", "jpa")
    d.dep("cl", "py", "POST /api/v1/tickets/…")
    d.rel("us", "te", "1", "0..*", "requester")
    d.rel("us", "te", "0..1", "0..*", "assignee")
    d.rel("us", "ae", "1", "0..*", "actor")
    d.rel("te", "ae", "1", "0..*", "requestId", "Composited")
    return d.build()


def entities(p):
    """TK3_1: the entity classes of every service, each service a package. Inside a service
    the relations are those of the analysis (pt_bce.RELS); between services there is no
    foreign key, only the copy of the users (event user.upserted) and the chunk a citation
    names (chunkId)."""
    d = Design(p, "TK3_1_lop_thuc_the_he_thong", gap=30)
    E = lambda rel: JT(rel)  # noqa: E731
    I, D, A, W, C = ("identity-service:", "document-service:document/", "assistant-service:",
                     "workplace-service:", "platform-common:messaging/")
    sp = 2 * PAD + 30          # between two packages of one row
    d.row(("ui", E(I + "user/User")), ("rs", E(I + "reset/PasswordResetRequestEntity")),
          ("doc", E(D + "DocumentEntity"), sp), ("ver", E(D + "DocumentVersionEntity")),
          ("chk", E(D + "DocumentChunkEntity")), ("tsk", E(D + "IngestionTaskEntity")))
    d.row(("aud", E(A + "ai/AiAuditLogEntity")), ("ses", E(A + "chat/ChatSessionEntity"), 80),   # the user.upserted link passes clear of the tab
          ("msg", E(A + "chat/ChatMessageEntity")), ("cit", E(A + "chat/ChatCitationEntity")),
          ("sug", E(A + "chat/QaSuggestionEntity")))
    d.row(("note", E(W + "notification/NotificationEntity")), ("uw", E(W + "user/User")),
          ("lv", E(W + "leave/LeaveRequestEntity")), ("apr", E(W + "approval/ApprovalEntity")),
          ("tk", E(W + "ticket/TicketEntity")))
    d.row(("ob", E(C + "OutboxEvent")), ("pe", E(C + "ProcessedEvent")))
    d.frame("identity-service", "ui", "rs")
    d.frame("platform-common", "ob", "pe")
    d.frame("document-service", "doc", "ver", "chk", "tsk")
    d.frame("assistant-service", "aud", "ses", "msg", "cit", "sug")
    d.frame("workplace-service", "note", "uw", "lv", "apr", "tk")
    d.rel("ui", "rs", "1", "0..*", "userId")
    d.rel("doc", "ver", "1", "1..*", "documentId", "Composited")
    d.rel("ver", "chk", "1", "0..*", "versionId", "Composited")
    d.rel("ver", "tsk", "1", "0..*", "versionId")
    d.rel("ses", "msg", "1", "0..*", "sessionId", "Composited")
    d.rel("msg", "cit", "1", "0..*", "messageId", "Composited")
    d.rel("msg", "sug", "1", "0..1", "messageId")
    d.rel("uw", "note", "1", "0..*", "userId")
    d.rel("uw", "lv", "1", "0..*", "user")
    d.rel("uw", "lv", "0..1", "0..*", "approver")
    d.rel("uw", "apr", "1", "0..*", "actor")
    d.rel("uw", "tk", "1", "0..*", "requester")
    d.rel("uw", "tk", "0..1", "0..*", "assignee")
    d.rel("lv", "apr", "1", "0..*", "requestId", "Composited")
    d.rel("tk", "apr", "1", "0..*", "requestId", "Composited")
    d.dep("cit", "chk", "chunkId")
    d.dep("uw", "ui", "user.upserted")
    return d.build()


DIAGRAMS = [document_upload, document_ingestion, question_answering, login, ai_gateway, ai_answering, leave, tickets, workplace_shared, entities]
