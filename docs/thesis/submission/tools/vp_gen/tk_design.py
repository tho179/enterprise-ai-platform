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
import re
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


# ----------------------------------------------------------------------------- routing
class End:
    """Where a connector meets one side of a channel: a pin on a class edge, or a via
    (the connector passing a row through the gap between two classes)."""

    def __init__(self, key=None, side=None, row=None):
        self.key, self.side, self.row = key, side, row      # side: "top" | "bottom"; row: of a via
        self.x = 0
        self.far = 0.0
        self.net_key = None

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
        # a dependency between two neighbours of one row runs straight from side to side
        self.side_links = False
        # (a, b) -> "left" | "right": the link passes the rows between round that end of them
        self.via_side = {}
        # between two horizontal runs of a channel
        self.step = STEP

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

    def dep(self, a, b, label="", along=False):
        """along: the label stands on a horizontal run, clear of the lines crossing it
        (where the vertical runs are packed, as under User in TK3_1)."""
        net = Net("Dependency", a, b, label)
        net.along = along
        self.nets.append(net)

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

    def _adjacent(self, a, b):
        keys = [k for k, _ in self.rows[self.rowof[a]][0]]
        return abs(keys.index(a) - keys.index(b)) == 1

    def cx(self, k):
        b = self.box[k]
        return b[0] + b[2] / 2

    def _hops(self):
        """Split each connector into its hops, one per channel it crosses."""
        self.all_hops = []
        gens = {}
        for net in self.nets:
            ra, rb = self.rowof[net.a], self.rowof[net.b]
            if ra == rb and self.side_links and net.kind == "Dependency" and self._adjacent(net.a, net.b):
                net.side, net.hops = True, []           # straight across the gap, side to side
                net.first = net.last = End(net.a, "bottom")
                continue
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
            if net.named or getattr(net, "along", False):   # the name stands above the run: two levels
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
                e.net_key = (net.a, net.b)
                by_row.setdefault(e.row, []).append(e)
        for r, vias in by_row.items():
            keys = sorted((k for k, _ in self.rows[r][0]), key=lambda k: self.box[k][0])
            edges = [self.x0 - 40] + [v for k in keys for v in (self.box[k][0], self.box[k][0] + self.box[k][2])] \
                + [self.x0 + self.width + 40]
            gaps = [(edges[i], edges[i + 1]) for i in range(0, len(edges), 2)]
            slot = {}
            for e in vias:
                side = self.via_side.get(e.net_key)
                if side:
                    slot.setdefault(gaps[0] if side == "left" else gaps[-1], []).append(e)
                    continue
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
            nxt = y + h + (TOP + (n - 1) * self.step + BOTTOM if n else EMPTY)
            if i in framed:
                # the package closes under the links drawn between its own classes
                inner = [hp.level for hp in self.all_hops if hp.ch == i and not hp.bots and hp.level is not None]
                bottom = y + h + (TOP + max(inner) * self.step + FOOT if inner else FOOT)
                self.frame_bottom[i] = bottom
                nxt = max(nxt, bottom + 24)
            y = nxt

    def level_y(self, hop):
        return self.chan_top[hop.ch] + TOP + hop.level * self.step

    # ------------------------------------------------------------------ drawing
    def _draw(self):
        parent = {}
        self.frame_sides = []           # (x, top, bottom) of each side of a package
        for n, (label, keys) in enumerate(self.frames):
            i = self.rowof[keys[0]]
            assert all(self.rowof[k] == i for k in keys), f"frame {label}: one row only"
            x0 = min(self.box[k][0] for k in keys) - PAD
            x1 = max(self.box[k][0] + self.box[k][2] for k in keys) + PAD
            y0 = self.row_y[i] - HEAD
            pkg = self.cd.package(f"pkg{n}", label, x0, y0, x1 - x0, self.frame_bottom[i] - y0)
            self.frame_sides += [(x0, y0, self.frame_bottom[i]), (x1, y0, self.frame_bottom[i])]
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
        if getattr(net, "side", False):
            (xa, ya, wa, ha), (xb, yb, wb, hb) = b[net.a], b[net.b]
            y = ya + min(ha, hb) // 2
            return [(xa + wa, y), (xb, y)] if xa < xb else [(xa, y), (xb + wb, y)]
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
        if getattr(net, "side", False):
            (x0, y), (x1, _) = pts[0], pts[-1]
            net.conn.label_xy = ((x0 + x1) // 2 - box // 2 + 6, y - 19)
            return
        if (net.kind == "Dependency" and not getattr(net, "along", False)) \
                or not any(p[1] == q[1] for p, q in zip(pts, pts[1:])):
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
            crossing += [x for x, top, bottom in getattr(self, "frame_sides", []) if top <= y and bottom >= y - 18]
            mid = (lo + hi) // 2
            for pad in (10, 6, 3):
                spots = [cx for cx in range(lo + half + pad, hi - half - pad + 1, 2)
                         if not any(cx - half - pad <= x <= cx + half + pad for x in crossing)]
                if spots:
                    cx = min(spots, key=lambda c: abs(c - mid))
                    on_frame = any(y - 21 <= fb <= y + 1 for fb in self.frame_bottom.values())
                    net.conn.label_xy = (cx - box // 2 + 6, y + 2 if on_frame else y - 19)
                    return
        print(f"{self.name}: no free spot for the name {text!r}")


# ============================================================================ diagrams
from code_model import java_calls, java_class, java_interface, java_reach, py_class, py_module  # noqa: E402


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


class Tiers:
    """One function drawn in the course's three tiers (the sample report, section 9:
    pages, then the do*.jsp that handle a request, then DAO classes that extend one DAO
    class, then the entities): React pages, the controllers that take their requests,
    the classes that read and write the data (repositories that extend JpaRepository,
    clients of Redis, files and ai-service), the JPA entities. The services between a
    controller and its data are not drawn: a controller depends on each data class its
    shown operations reach through them, and a data class shows the methods so reached
    (code_model.java_reach, followed through every class of `via`)."""

    def __init__(self, via, dao):
        self.via = via                  # type -> rel: the classes passed through, not drawn
        self.dao = dao                  # type -> (rel, interface name or None)
        self.used: dict[str, set] = {}
        self.reached: dict[str, set] = {}

    def controller(self, key, rel, ops=None):
        model = JT(rel)
        ops = ops or [o.name for o in model.operations if o.visibility == "public"]
        out, todo, seen = {}, [(rel, tuple(o.split("(")[0] for o in ops))], set()
        while todo:
            r, ms = todo.pop()
            if (r, ms) in seen:
                continue
            seen.add((r, ms))
            calls = java_reach(r, list(ms))
            for a in JT(r).attributes:
                if a.name not in calls:
                    continue
                if a.type in self.dao:
                    out.setdefault(a.type, set()).update(calls[a.name])
                elif a.type in self.via:
                    todo.append((self.via[a.type], tuple(sorted(calls[a.name]))))
        for t, ms in out.items():
            self.used.setdefault(t, set()).update(ms)
        self.reached[key] = set(out)
        return K(model, [], ops)

    def model(self, t):
        rel, name = self.dao[t]
        m = java_interface(rel, name) if name else JT(rel)
        used = self.used.get(t, set())
        return m.keep(None, [o.name for o in m.operations if o.name.split("(")[0] in used])

    def jpa(self):
        inherited = set().union(*self.used.values()) & set(JPA_OPS) if self.used else set()
        return jpa(*[o for o in JPA_OPS if o in inherited])


def self_loop(d, key, name, ma, mb):
    """A self association (User.managerId) as a loop on the right edge of the class, its
    name beside the loop; drawn after the layout, as pt_bce._loops does."""
    x, y, w, h = d.box[key]
    x1, ya, yb = x + w, y + 34, y + 104
    conn = d.cd.link("Association", key, key, name, points=[(x1, ya), (x1 + 44, ya), (x1 + 44, yb), (x1, yb)])
    conn.label_xy = (x1 + 50 + int(2.7 * len(name)) - (int(7.4 * len(name)) + 16) // 2, (ya + yb) // 2 - 9)
    rel = d.p.relations[-1]
    rel.mult, rel.ends = (ma, mb), ({}, {})


def three_tiers(d, t, rows, page_links, data, gens, http=(), rels=(), loops=()):
    """rows: [(key, model), ...] per row; data: {key: type} of the drawn data classes;
    page_links: (page, controller); gens: (repository, entity) pairs."""
    d.side_links = True
    for r in rows:
        d.row(*r[0], gap=r[1]) if isinstance(r, tuple) else d.row(*r)
    for pg, c in page_links:
        d.dep(pg, c)
    key_of = {ty: k for k, ty in data.items()}
    for c, types in t.reached.items():
        missing = types - set(key_of)
        assert not missing, f"{d.name}: {c} reaches {missing}, not drawn"
        for ty in sorted(types, key=lambda ty: list(data.values()).index(ty)):
            d.dep(c, key_of[ty])
    unreached = set(data.values()) - set().union(*t.reached.values())
    assert not unreached, f"{d.name}: {unreached} drawn but not reached"
    for r, ent in gens:
        d.dep(r, ent)
        d.gen(r, "jpa")
    for a, b, label in http:
        d.dep(a, b, label)
    for args in rels:
        d.rel(*args)
    cd = d.build()
    for args in loops:
        self_loop(d, *args)
    return cd


DOC = "document-service:document/"


def document_tiers():
    return Tiers({n: DOC + n for n in ("DocumentService", "DocumentReviewService", "IngestionQueue", "IngestionService")},
                 {n: (DOC + n, None) for n in ("DocumentRepository", "DocumentVersionRepository",
                                               "DocumentChunkRepository", "IngestionTaskRepository",
                                               "AiParseClient", "AiIngestClient")})


DOC_DATA = {"tr": "IngestionTaskRepository", "dr": "DocumentRepository", "vr": "DocumentVersionRepository",
            "cr": "DocumentChunkRepository", "pc": "AiParseClient", "ac": "AiIngestClient"}


def document_rest(t):
    """The rows below the controllers, the same in TK2_2 and TK2_3: the repositories, then
    the entities, JpaRepository and the two ai-service modules under the clients."""
    return [([(k, t.model(DOC_DATA[k])) for k in ("tr", "dr", "vr", "cr")], 40),
            ([("ex", module("app/api/v1/extract.py", ["extract_pdf"])), ("te", JT(DOC + "IngestionTaskEntity")),
              ("de", JT(DOC + "DocumentEntity")), ("ve", JT(DOC + "DocumentVersionEntity")),
              ("ce", JT(DOC + "DocumentChunkEntity")), ("jpa", t.jpa()),
              ("ig", module("app/api/v1/ingest.py", ["ingest_chunks", "delete_document_vectors"]))], 16)]


DOC_ARGS = dict(gens=[("tr", "te"), ("dr", "de"), ("vr", "ve"), ("cr", "ce")],
                http=[("pc", "ex", "POST /api/v1/extract"), ("ac", "ig", "POST /api/v1/ingest")],
                rels=[("de", "ve", "1", "1..*", "documentId", "Composited"),
                      ("ve", "ce", "1", "0..*", "versionId", "Composited"), ("ve", "te", "1", "0..*", "versionId")])


def document_upload(p):
    """TK2_2: upload a document or a new version, retry it and follow its ingestion
    (document-service and the two ai-service endpoints it calls)."""
    d = Design(p, "TK2_2_lop_backend_tai_lieu")
    d.via_side[("pc", "ex")] = "left"       # round the repositories, not between them
    t = document_tiers()
    ic = t.controller("ic", DOC + "IngestionController")
    dc = t.controller("dc", DOC + "DocumentController", [UPLOAD, "uploadVersion", "retry"])
    return three_tiers(d, t, [
        [("up", page("UploadPage"))],
        ([("ic", ic), ("pc", t.model("AiParseClient")), ("dc", dc), ("ac", t.model("AiIngestClient"))], 30),
        *document_rest(t)], [("up", "ic"), ("up", "dc")], DOC_DATA, **DOC_ARGS)


def document_review(p):
    """TK2_3: review a new version, approve it (which starts its ingestion) or reject it."""
    d = Design(p, "TK2_3_lop_backend_duyet_tai_lieu")
    t = document_tiers()
    rc = t.controller("rc", DOC + "DocumentReviewController", ["pending", "approve", "reject"])
    return three_tiers(d, t, [
        ([("rq", page("ReviewQueuePage")), ("gp", page("GovernancePanel"))], 120),
        ([("pc", t.model("AiParseClient")), ("rc", rc), ("ac", t.model("AiIngestClient"))], 60),
        *document_rest(t)], [("rq", "rc"), ("gp", "rc")], DOC_DATA, **DOC_ARGS)


AS = "assistant-service:"
CHAT_REPOS = AS + "chat/ChatRepositories"


def chat_tiers():
    return Tiers({"ChatHistoryService": AS + "chat/ChatHistoryService", "AiGatewayService": AS + "ai/AiGatewayService",
                  "DocumentService": DOC + "DocumentService"},
                 {"ChatSessionRepository": (CHAT_REPOS, "ChatSessionRepository"),
                  "ChatMessageRepository": (CHAT_REPOS, "ChatMessageRepository"),
                  "ChatCitationRepository": (CHAT_REPOS, "ChatCitationRepository"),
                  "AiAuditLogRepository": (AS + "ai/AiAuditLogRepository", None),
                  "AiRateLimiter": (AS + "ai/AiRateLimiter", None), "AiAnswerCache": (AS + "ai/AiAnswerCache", None),
                  "AiGatewayClient": (AS + "ai/AiGatewayClient", None),
                  "DocumentChunkRepository": (DOC + "DocumentChunkRepository", None),
                  "DocumentVersionRepository": (DOC + "DocumentVersionRepository", None),
                  "DocumentRepository": (DOC + "DocumentRepository", None)})


def question_answering(p):
    """TK2_4: a question in the chat answered through the AI gateway (assistant-service,
    the answer from ai-service)."""
    d = Design(p, "TK2_4_lop_backend_hoi_dap")
    t = chat_tiers()
    gc = t.controller("gc", AS + "ai/AiGatewayController", ["chat"])
    data = {"ca": "AiAnswerCache", "rl": "AiRateLimiter", "gw": "AiGatewayClient", "au": "AiAuditLogRepository",
            "sr": "ChatSessionRepository", "mr": "ChatMessageRepository", "cr": "ChatCitationRepository"}
    return three_tiers(d, t, [
        [("cp", page("ChatPage"))],
        ([("ca", t.model("AiAnswerCache")), ("gc", gc), ("rl", t.model("AiRateLimiter"))], 60),
        ([(k, t.model(data[k])) for k in ("gw", "au", "sr", "mr", "cr")], 40),
        ([("py", module("app/api/v1/chat.py", ["ask_document_question"])), ("ae", JT(AS + "ai/AiAuditLogEntity")),
          ("se", JT(AS + "chat/ChatSessionEntity")), ("me", JT(AS + "chat/ChatMessageEntity")),
          ("ce", JT(AS + "chat/ChatCitationEntity")), ("jpa", t.jpa())], 40)],
        [("cp", "gc")], data,
        [("au", "ae"), ("sr", "se"), ("mr", "me"), ("cr", "ce")],
        http=[("gw", "py", "POST /api/v1/chat/ask")],
        rels=[("se", "me", "1", "0..*", "sessionId", "Composited"), ("me", "ce", "1", "0..*", "messageId", "Composited")])


def chat_history(p):
    """TK2_6: the chat history, the feedback on an answer and the cited page
    (assistant-service, the page from document-service)."""
    d = Design(p, "TK2_6_lop_backend_lich_su_hoi_dap")
    t = chat_tiers()
    hc = t.controller("hc", AS + "chat/ChatHistoryController", ["sessions", "session", "delete", "feedback"])
    dc = t.controller("dc", DOC + "DocumentController", ["chunkHighlightedPdf"])
    data = {"sr": "ChatSessionRepository", "mr": "ChatMessageRepository", "dr": "DocumentRepository",
            "vr": "DocumentVersionRepository"}
    return three_tiers(d, t, [
        ([("cp", page("ChatPage")), ("cm", page("CitationModal"))], 120),
        ([("hc", hc), ("dc", dc)], 80),
        ([(k, t.model(ty)) for k, ty in data.items()], 40),
        ([("se", JT(AS + "chat/ChatSessionEntity")), ("me", JT(AS + "chat/ChatMessageEntity")), ("jpa", t.jpa()),
          ("de", JT(DOC + "DocumentEntity")), ("ve", JT(DOC + "DocumentVersionEntity"))], 40)],
        [("cp", "hc"), ("cm", "dc")], data,
        [("sr", "se"), ("mr", "me"), ("dr", "de"), ("vr", "ve")],
        rels=[("se", "me", "1", "0..*", "sessionId", "Composited"), ("de", "ve", "1", "1..*", "documentId", "Composited")])


def leave(p):
    """TK2_8: ask for leave, decide on it and see its history (workplace-service)."""
    d = Design(p, "TK2_8_lop_backend_nghi_phep")
    W = "workplace-service:"
    t = Tiers({"LeaveService": W + "leave/LeaveService", "ApprovalLog": W + "approval/ApprovalLog",
               "NotificationService": W + "notification/NotificationService",
               "CurrentAccount": W + "user/CurrentAccount"},
              {"LeaveRequestRepository": (W + "leave/LeaveRequestRepository", None),
               "ApprovalRepository": (W + "approval/ApprovalRepository", None),
               "NotificationRepository": (W + "notification/NotificationRepository", None),
               "UserRepository": (W + "user/UserRepository", None)})
    lc = t.controller("lc", W + "leave/LeaveController")
    data = {"lr": "LeaveRequestRepository", "ar": "ApprovalRepository", "nr": "NotificationRepository",
            "ur": "UserRepository"}
    return three_tiers(d, t, [
        ([("lp", page("LeavePage")), ("ap", page("ApprovalsPage"))], 120),
        [("lc", lc)],
        ([(k, t.model(ty)) for k, ty in data.items()], 40),
        ([("le", JT(W + "leave/LeaveRequestEntity")), ("ae", JT(W + "approval/ApprovalEntity")),
          ("ne", JT(W + "notification/NotificationEntity")), ("us", JT(W + "user/User")), ("jpa", t.jpa(), 70)], 50)],
        [("lp", "lc"), ("ap", "lc")], data,
        [("lr", "le"), ("ar", "ae"), ("nr", "ne"), ("ur", "us")],
        rels=[("us", "le", "1", "0..*", "user"), ("us", "le", "0..1", "0..*", "approver"),
              ("us", "ae", "1", "0..*", "actor"), ("le", "ae", "1", "0..*", "requestId", "Composited"),
              ("us", "ne", "1", "0..*", "userId")],
        loops=[("us", "managerId", "0..1", "0..*")])


def login(p):
    """TK2_5: sign in, ask for a password reset and change the password (identity-service)."""
    d = Design(p, "TK2_5_lop_backend_dang_nhap")
    I = "identity-service:"
    t = Tiers({"AuthService": I + "auth/AuthService", "PasswordResetService": I + "reset/PasswordResetService",
               "ProfileService": I + "user/ProfileService", "CurrentAccount": I + "user/CurrentAccount"},
              {"UserRepository": (I + "user/UserRepository", None),
               "PasswordResetRequestRepository": (I + "reset/PasswordResetRequestRepository", None)})
    ac = t.controller("ac", I + "auth/AuthController", ["login", "forgotPassword"])
    mc = t.controller("mc", I + "user/MeController", ["changePassword"])
    data = {"rr": "PasswordResetRequestRepository", "ur": "UserRepository"}
    return three_tiers(d, t, [
        ([("lp", page("LoginPage")), ("cf", page("ChangePasswordForm"))], 120),
        ([("ac", ac), ("mc", mc)], 120),
        ([(k, t.model(ty)) for k, ty in data.items()], 80),
        ([("re", JT(I + "reset/PasswordResetRequestEntity")), ("jpa", t.jpa()), ("us", JT(I + "user/User"))], 60)],
        [("lp", "ac"), ("cf", "mc")], data, [("ur", "us"), ("rr", "re")],
        rels=[("us", "re", "1", "0..*", "userId"), ("us", "re", "0..1", "0..*", "handledBy")],
        loops=[("us", "managerId", "0..1", "0..*")])


def tickets(p):
    """TK2_9: open an IT request, let the AI classify it and handle it (workplace-service)."""
    d = Design(p, "TK2_9_lop_backend_yeu_cau_it")
    d.via_side[("cl", "py")] = "right"      # round the repositories, not between them
    W = "workplace-service:"
    t = Tiers({"TicketService": W + "ticket/TicketService", "ApprovalLog": W + "approval/ApprovalLog",
               "NotificationService": W + "notification/NotificationService",
               "CurrentAccount": W + "user/CurrentAccount"},
              {"TicketRepository": (W + "ticket/TicketRepository", None),
               "ApprovalRepository": (W + "approval/ApprovalRepository", None),
               "NotificationRepository": (W + "notification/NotificationRepository", None),
               "UserRepository": (W + "user/UserRepository", None),
               "TicketAttachmentStore": (W + "ticket/TicketAttachmentStore", None),
               "AiGatewayClient": (W + "ai/AiGatewayClient", None)})
    tc = t.controller("tc", W + "ticket/TicketController")
    data = {"st": "TicketAttachmentStore", "cl": "AiGatewayClient", "tr": "TicketRepository",
            "ar": "ApprovalRepository", "nr": "NotificationRepository", "ur": "UserRepository"}
    return three_tiers(d, t, [
        ([("tp", page("TicketsPage")), ("qp", page("TicketQueuePage"))], 120),
        ([("st", t.model("TicketAttachmentStore")), ("tc", tc), ("cl", t.model("AiGatewayClient"))], 60),
        ([(k, t.model(data[k])) for k in ("tr", "ar", "nr", "ur")], 40),
        ([("te", JT(W + "ticket/TicketEntity")), ("ae", JT(W + "approval/ApprovalEntity")),
          ("ne", JT(W + "notification/NotificationEntity")), ("us", JT(W + "user/User")), ("jpa", t.jpa(), 70),
          ("py", module("app/api/v1/tickets.py", ["classify_ticket", "suggest_handling"]), 400)], 36)],
        [("tp", "tc"), ("qp", "tc")], data,
        [("tr", "te"), ("ar", "ae"), ("nr", "ne"), ("ur", "us")],
        http=[("cl", "py", "POST /api/v1/tickets/…")],
        rels=[("us", "te", "1", "0..*", "requester"), ("us", "te", "0..1", "0..*", "assignee"),
              ("us", "ae", "1", "0..*", "actor"), ("te", "ae", "1", "0..*", "requestId", "Composited"),
              ("us", "ne", "1", "0..*", "userId")],
        loops=[("us", "managerId", "0..1", "0..*")])


def entities(p):
    """TK3_1: the entity classes of every service, each service a package. Inside a service
    the relations are those of the analysis (pt_bce.RELS); between services there is no
    foreign key: a class that names a class of another service by value (an e-mail, an id)
    depends on it, the label naming the field."""
    d = Design(p, "TK3_1_lop_thuc_the_he_thong", gap=30)
    d.step = 12          # a page high: one pixel less between the runs keeps its text at 4 pt
    E = lambda rel: JT(rel)  # noqa: E731
    I, D, A, W = "identity-service:", "document-service:document/", "assistant-service:", "workplace-service:"
    sp = 2 * PAD + 30          # between two packages of one row
    d.row(("ui", E(I + "user/User")), ("rs", E(I + "reset/PasswordResetRequestEntity"), 90),
          ("doc", E(D + "DocumentEntity"), sp), ("ver", E(D + "DocumentVersionEntity")),
          ("chk", E(D + "DocumentChunkEntity")), ("tsk", E(D + "IngestionTaskEntity")))
    d.row(("aud", E(A + "ai/AiAuditLogEntity")), ("ses", E(A + "chat/ChatSessionEntity"), 80),   # the user.upserted link passes clear of the tab
          ("msg", E(A + "chat/ChatMessageEntity")), ("cit", E(A + "chat/ChatCitationEntity")),
          ("sug", E(A + "chat/QaSuggestionEntity")))
    d.row(("note", E(W + "notification/NotificationEntity")), ("uw", E(W + "user/User")),
          ("lv", E(W + "leave/LeaveRequestEntity"), 90), ("apr", E(W + "approval/ApprovalEntity")),
          ("tk", E(W + "ticket/TicketEntity")))
    d.frame("identity-service", "ui", "rs")
    d.frame("document-service", "doc", "ver", "chk", "tsk")
    d.frame("assistant-service", "aud", "ses", "msg", "cit", "sug")
    d.frame("workplace-service", "note", "uw", "lv", "apr", "tk")
    d.rel("ui", "rs", "1", "0..*", "userId")
    d.rel("ui", "rs", "0..1", "0..*", "handledBy")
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
    d.dep("cit", "chk", "chunkId", along=True)
    d.dep("uw", "ui", "user.upserted")
    d.dep("doc", "ui", "ownerEmail, createdBy", along=True)
    d.dep("ver", "ui", "createdBy, reviewedBy", along=True)
    d.dep("ses", "ui", "userEmail", along=True)
    d.dep("aud", "ui", "userEmail", along=True)
    d.dep("sug", "ui", "reviewedBy", along=True)
    d.dep("aud", "doc", "documentId", along=True)
    cd = d.build()
    self_loop(d, "ui", "managerId", "0..1", "0..*")
    self_loop(d, "uw", "managerId", "0..1", "0..*")
    return cd


DIAGRAMS = [document_upload, document_review, question_answering, chat_history, login, leave, tickets, entities]
