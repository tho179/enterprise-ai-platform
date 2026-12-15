"""Design and analysis class diagrams of Chapter 2 (section 2.10), drawn in Visual Paradigm.

    python tk_diagrams.py <out.xml> <names.txt>
    python build_tk.py                     # XML -> .vpp -> SVG -> PNG

Every attribute and operation is read from the code (code_model.py), so a
figure cannot list a method that does not exist. Only the choice of members
shown, the layer of each class and the layout are written here.

TK2_* : layered architecture and detailed design classes (with compartments)
PT_*  : analysis classes, Boundary-Control-Entity, one per main use case
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import classgen
from classgen import ClassDiagram, down
from code_model import ClassModel
from compact import Design, Net, snap
from vpgen import Project

import pt_bce
import tk_design
import vpgen


# The line between two packages, solid as in the course's sample. Visual Paradigm takes an
# association only between classes and drops one drawn between packages.
LINE = "GenericConnector"


# ===================================================================== TK2_1
LAYERS = [
    ("pres", "1. Tầng trình bày"),
    ("api", "2. Tầng API"),
    ("svc", "3. Tầng nghiệp vụ"),
    ("data", "4. Tầng truy cập dữ liệu và tích hợp"),
    ("store", "5. Tầng lưu trữ"),
]
SYSTEMS = [("fe", "frontend (React)"), ("be", "api-gateway + 5 service Java (Spring Boot)"),
           ("ai", "ai-service (FastAPI)")]
CELLS = {
    ("pres", "fe"): [("LoginPage", "page"), ("ChatPage", "page"), ("SearchPage", "page"),
                     ("DocumentsPage", "page"), ("UploadPage", "page"), ("UsersPage", "page")],
    # AccountCheckController (identity-service) is drawn in TK2_5; five boxes keep the corner
    # of this cell free for the label of the call into ai-service.
    ("api", "be"): [("api-gateway", "gateway"), ("AuthController", "RestController"),
                    ("DocumentController", "RestController"), ("AiGatewayController", "RestController"),
                    ("TaskController", "RestController")],
    ("api", "ai"): [("chat", "router"), ("search", "router"), ("extract", "router"),
                    ("ingest", "router"), ("knowledge_graph", "router")],
    ("svc", "be"): [("AuthService", "Service"), ("DocumentService", "Service"), ("IngestionService", "Service"),
                    ("AiGatewayService", "Service"), ("TaskService", "Service"), ("EvaluationService", "Service")],
    ("svc", "ai"): [("RuleBasedAgent", "agent"), ("RAGService", "service"), ("answer_policy", "module"),
                    ("pipeline", "module"), ("extract", "module"), ("consistency", "module")],
    ("data", "be"): [("*Repository", "Repository"), ("AiParseClient", "Service"), ("AiIngestClient", "Service"),
                     ("AiGatewayClient", "Service"), ("AiRateLimiter", "Component"), ("PdfProcessor", "Component"),
                     ("EventPublisher", "Component"), ("OutboxRelay", "Component"), ("UserDirectorySync", "Component")],
    ("data", "ai"): [("VectorRetriever", "service"), ("EmbeddingService", "service"), ("RerankerService", "service"),
                     ("QdrantService", "service"), ("Neo4jStore", "store"), ("llm_client", "module")],
    ("store", "be"): [("PostgreSQL (5 CSDL)", "database"), ("Redis", "database"), ("RabbitMQ", "broker"),
                      ("Tệp gốc", "storage")],
    ("store", "ai"): [("Qdrant", "database"), ("Neo4j (KB Cypher)", "database"), ("LLM API", "external")],
}


def layered_architecture(p: Project):
    cd = ClassDiagram(p, "TK2_1_kien_truc_phan_tang", font=13)
    per_row, box_w, box_h, gap = 3, 168, 50, 14
    cell_w = per_row * box_w + (per_row - 1) * gap + 28
    col_x = {"be": 20, "ai": 20 + cell_w + 40}
    full_w = 2 * cell_w + 40
    y = 10
    for layer, label in LAYERS:
        rows = max(-(-len(CELLS.get((layer, s), [])) // (6 if s == "fe" else per_row)) for s, _ in SYSTEMS)
        cell_h = 44 + rows * (box_h + gap) + 6
        band = cd.package(layer, label, 10, y, full_w + 20, cell_h + 60)
        for system, sys_label in SYSTEMS:
            members = CELLS.get((layer, system))
            if not members:
                continue
            x = col_x.get(system, 20)
            w = full_w if system == "fe" else cell_w
            cell = cd.package(f"{layer}_{system}", sys_label, x, y + 48, w, cell_h, parent=band)
            n = len(members)
            row_n = min(per_row if system != "fe" else 6, n)
            inner = row_n * box_w + (row_n - 1) * gap
            for i, (name, stereo) in enumerate(members):
                r, c = divmod(i, row_n)
                bx = x + (w - inner) // 2 + c * (box_w + gap)
                cd.cls(f"{layer}_{system}_{i}", ClassModel(name), bx, y + 48 + 44 + r * (box_h + gap),
                       box_w, box_h, stereotype="", members=False, parent=cell)
        y += cell_h + 60 + 30
    # every layer depends only on the layer right below it
    for upper, lower in zip(LAYERS, LAYERS[1:]):
        for system in ("be", "ai"):
            if (upper[0], system) in CELLS and (lower[0], system) in CELLS:
                down(cd, f"{upper[0]}_{system}", f"{lower[0]}_{system}", kind=LINE)
    top = down(cd, "pres_fe", "api_be", kind=LINE, label="REST + JWT")
    top.label_xy = (top.points[0][0] - 2, (top.points[0][1] + top.points[1][1]) // 2 - 26)      # beside the line
    # the only call between the services: backend clients -> ai-service API
    sa, sb = cd.shapes["data_be"], cd.shapes["api_ai"]
    conn = cd.link(LINE, "data_be", "api_ai", "HTTP nội bộ",
                   points=[(sa.x + sa.w, sa.y + 20), (sa.x + sa.w + 20, sa.y + 20),
                    (sa.x + sa.w + 20, sb.y + sb.h - 20), (sb.x, sb.y + sb.h - 20)])
    conn.font = top.font = 15
    conn.label_xy = (sb.x - 180, sb.y + sb.h - 44)     # in the free corner of the backend API cell
    return cd


# ------------------------------------------------------------------ package diagram
# One diagram for the whole system: the three source folders of the project (frontend, backend,
# ai-service); in backend, one package per module; in each, its real packages, read from the
# source tree at build time (Java packages under com.tho.enterpriseai, the folders of
# frontend/src, the Python packages of ai-service/app). UNIT_DEPS is checked against the code,
# both ways, by verify_diagrams.check_packages. The events sent through RabbitMQ are not lines
# here: a sender does not know who receives them.
PKG_ROOT = Path(__file__).resolve().parents[5]
PACKAGE = "src/main/java/com/tho/enterpriseai"
MODULES = {                       # module of backend -> packages on a line
    "api-gateway": 1, "document-service": 1, "assistant-service": 1, "identity-service": 2,
    "workplace-service": 2, "work-service": 2, "platform-directory": 1, "platform-common": 4,
}
OUTER = {"frontend": 6, "ai-service": 4}
FRONTEND_SKIP = {"assets", "styles", "test", "mocks"}      # no program code
UNIT_DEPS = [                     # (caller, called, "REST" or "" for the use of a shared library)
    ("frontend", "api-gateway", "REST"),
    *[("api-gateway", s, "REST") for s in MODULES if s.endswith("-service")],
    ("work-service", "workplace-service", "REST"),
    ("platform-directory", "identity-service", "REST"),
    ("document-service", "ai-service", "REST"),
    ("platform-common", "ai-service", "REST"),
    *[(s, "platform-common", "") for s in ("document-service", "assistant-service", "identity-service", "platform-directory")],
    *[(s, "platform-directory", "") for s in ("workplace-service", "work-service")],
]


def unit_packages(unit: str) -> list[str]:
    if unit == "frontend":
        return sorted(d.name for d in (PKG_ROOT / "frontend/src").iterdir() if d.is_dir() and d.name not in FRONTEND_SKIP)
    if unit == "ai-service":
        return ["app"] + sorted(f"app.{d.parent.name}" for d in (PKG_ROOT / "ai-service/app").glob("*/__init__.py"))
    return sorted(d.name for d in (PKG_ROOT / "backend" / unit / PACKAGE).iterdir() if d.is_dir())


class PackageDesign(Design):
    """The router of compact.py with packages for boxes, each holding the boxes of its packages."""
    ROW, HIGH, GAP, TOP = 54, 44, 12, 57

    def cells(self, label):
        names = unit_packages(label)
        return names, max(84, max(int(9 * len(n)) + 34 for n in names)), {**MODULES, **OUTER}[label]

    def size(self, key):
        names, w, cols = self.cells(key)
        rows = -(-len(names) // cols)
        return max(cols * w + (cols + 1) * self.GAP, int(10 * len(key)) + 30, self.wide.get(key, 0)), \
            self.TOP + rows * self.ROW + 4

    def _sides(self, k, net):
        """On the top edge only the tab, a fifth of the width, touches the outline of a package."""
        x, y, w, _ = self.box[k]
        sides = super()._sides(k, net)
        return {**sides, "right": [c for c in sides["right"] if c >= y + 24]}

    def _draw(self):
        (label, keys, x0, y0, x1, y1), = self.frame_box
        outer = self.cd.package(label, label, x0, y0, x1 - x0, y1 - y0, fill=vpgen.BLUE)
        for k in self.order:
            x, y, w, h = self.box[k]
            pkg = self.cd.package(k, k, x, y, w, h, fill=vpgen.BLUE, **({"parent": outer} if k in keys else {}))
            names, cw, cols = self.cells(k)
            cols = min(cols, len(names))
            left = x + (w - cols * cw - (cols - 1) * self.GAP) // 2
            for i, n in enumerate(names):
                r, c = divmod(i, cols)
                self.cd.package(f"{k}.{n}", n, left + c * (cw + self.GAP), y + self.TOP + r * self.ROW - 6,
                                cw, self.HIGH, fill=vpgen.BLUE, parent=pkg)
        for net in self.nets:
            self._connect(net)
        for net in self.nets:
            if net.label:
                self._label(net)
                net.conn.font = 15
                flat = net.points[0][1] == net.points[-1][1]
                x, y = net.conn.label_xy
                net.conn.label_xy = (x - 10, y - 8) if flat else (x + 3, y - 2)


def package_diagram(p: Project):
    d = PackageDesign(p, "TK2_0_bieu_do_goi")
    d.cd.font = 16                                         # fewer letters than a class diagram, set larger
    d.wide = {"api-gateway": 1480, "platform-common": 700}
    d.ports[("frontend", "api-gateway", "REST")] = ("bottom", 560)      # right of the name of backend
    d.add(**{k: ClassModel(k) for k in (*MODULES, *OUTER)})
    d.frame("backend", *MODULES)

    def place(d):
        services = [k for k in MODULES if k.endswith("-service")]
        d.line(0, 0, *services, gap=56)
        wide, top = d.right(*services), -90 - d.h("api-gateway")
        d.box["api-gateway"][:2] = [snap((wide - d.w("api-gateway")) / 2), snap(top)]
        d.box["frontend"][:2] = [snap((wide - d.w("frontend")) / 2), snap(top - 120 - d.h("frontend"))]
        d.stack(d.box["workplace-service"][0], d.low(*services) + 80, "platform-directory")
        d.stack(d.box["assistant-service"][0], d.low("platform-directory") + 70, "platform-common")
        d.stack(0, d.low("platform-common") + 120, "ai-service")
    d.place = place
    for a, b, label in UNIT_DEPS:
        d.nets.append(Net(LINE, a, b, label))
    return d.build()


# ------------------------------------------------------------------ main
# The analysis class diagrams (PT_*) are drawn by pt_bce.py: screens (boundary classes)
# and entity classes as the course method draws them, no control class.
DIAGRAMS = [layered_architecture, package_diagram, *pt_bce.DIAGRAMS,
            # design class diagrams of the functions, and the entity classes (tk_design.py)
            *tk_design.DIAGRAMS]


def _name_at(c):
    at = getattr(c, "name_at", None)
    return at and [at[0] - c.points[0][0], at[1] - c.points[0][1]]


def main() -> None:
    out, names = sys.argv[1], sys.argv[2]
    classgen.seed(20261122)
    p = Project()
    only = sys.argv[3] if len(sys.argv) > 3 else ""
    built = [d.d.name for d in (build(p) for build in DIAGRAMS) if d.d.name.startswith(only)]
    with open(out, "w", encoding="utf-8") as handle:
        handle.write(p.xml())
    # every connector in the order it is exported: its name, its multiplicities and where its
    # name stands from its first point. The exported drawing holds these as loose texts
    # (fix_vp_svg.take_multiplicities, place_names)
    lines = {d.name: [dict(name=c.rel.name, mult=getattr(c.rel, "mult", None), at=_name_at(c),
                           arrow=any(e.get("nav") == "true" for e in getattr(c.rel, "ends", None) or ())) for c in d.conns]
             for d in p.diagrams}
    with open(re.sub(r"\.xml$", "", out) + ".lines.json", "w", encoding="utf-8") as handle:
        json.dump(lines, handle)
    with open(names, "w", encoding="ascii") as handle:
        handle.write("\n".join(built + built[:1] if len(built) == 1 else built) + "\n")
    print("diagrams:", ", ".join(built))


if __name__ == "__main__":
    main()
