"""Check the thesis diagrams against the code: every name a diagram shows must exist there.

    python verify_diagrams.py            # prints a report, exit code 1 if anything fails
    python verify_diagrams.py --md out   # also writes the summary table (Markdown) to out

Checked, per kind of diagram (the data each generator draws from):
  analysis classes (pt_bce)   screen components in the React file; entity fields in the JPA
                              class (Neo4j properties in the Cypher files); each method in the
                              class that carries it out; association names in an entity's
                              fields or a Neo4j relationship; each function's entity relations
                              equal to those of the whole-system entity diagram
  package diagram             every module of the system; the calls and libraries among them
  layered architecture        every class named exists
  sequence diagrams           every message naming a method exists in the receiving class
  state diagrams              every upper-case state value is a constant in the code
  entity-relationship         tables and columns equal the schema the Flyway migrations build
  traceability tables         every `Class.method` in tables 2.5, 2.7 and 2.9 exists
  design classes (tk_design)  members are read from the code as the diagrams are built; here:
                              every type of a screen attribute is a JSX tag of the screen or a
                              type of frontend/src; every association drawn from a field is a
                              field of that type; every relation name a field of an end;
                              every generalization a supertype in the code; every path on a
                              line to ai-service in the code of the client or of its callers
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ROOT = HERE.parents[4]
SUB = HERE.parents[1]

import pt_bce  # noqa: E402
import tk_design  # noqa: E402
import tk_diagrams  # noqa: E402
import vpgen  # noqa: E402

JAVA = sorted((ROOT / "backend").glob("*/src/main/java/**/*.java"))
PY = sorted((ROOT / "ai-service" / "app").rglob("*.py"))
TS = sorted(p for p in (ROOT / "frontend" / "src").rglob("*.ts*") if ".test." not in p.name)
CYPHER = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "ai-service/app/knowledge_graph/cypher").glob("*.cypher"))
TEXT = {p: p.read_text(encoding="utf-8", errors="ignore") for p in JAVA + PY + TS}

results: list[tuple[str, int, list[str]]] = []      # (check, items checked, failures)


def report(check, n, fails):
    results.append((check, n, fails))


# ----------------------------------------------------------------------------- code index
def java_files(cls):
    return [p for p in JAVA if p.stem == cls]


def py_classes():
    out = {}
    for p in PY:
        try:
            tree = ast.parse(TEXT[p])
        except SyntaxError:
            continue
        out.setdefault(p.stem, {"__module__": set()})
        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                out[p.stem]["__module__"].add(node.name)
            if isinstance(node, ast.ClassDef):
                out.setdefault(node.name, {})
                out[node.name].setdefault("__methods__", set()).update(
                    n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    return out


PYIDX = py_classes()
METHOD_DECL = r"^\s*(?:@\w+(?:\([^)]*\))?\s*)*(?:(?:public|private|protected|static|final|synchronized|default)\s+)*" \
              r"(?:<[^>]+>\s+)?[\w<>\[\], ?.]+\s+{name}\s*\("


JPA_INHERITED = {"save", "saveAll", "findById", "findAll", "delete", "deleteById", "existsById", "count", "flush",
                 "saveAndFlush"}


def has_method(owner: str, method: str) -> bool:
    for p in java_files(owner):
        if method in JPA_INHERITED and re.search(r"extends\s+JpaRepository<", TEXT[p]):
            return True
        if re.search(METHOD_DECL.format(name=re.escape(method)), TEXT[p], re.M):
            return True
    info = PYIDX.get(owner, {})
    if method in info.get("__methods__", set()) or method in info.get("__module__", set()):
        return True
    for p in TS:                                            # a TS module or component
        if p.stem == owner and re.search(rf"\b{re.escape(method)}\b\s*[(:=]", TEXT[p]):
            return True
    return False


def class_exists(name: str) -> bool:
    return bool(java_files(name)) or name in PYIDX or any(p.stem == name for p in TS)


def java_field(cls, field) -> bool:
    pat = rf"^\s*(?:@[\w.]+(?:\([^)]*\))?\s*)*(?:(?:private|protected|public|final|static)\s+)+[\w<>\[\], ?.]+\s+{re.escape(field)}\s*[;=]"
    return any(re.search(pat, TEXT[p], re.M) for p in java_files(cls))


def neo4j_property(label, prop) -> bool:
    return bool(re.search(rf"\b{re.escape(prop)}\s*:|\.\s*{re.escape(prop)}\b", CYPHER)) and label in CYPHER


# ----------------------------------------------------------------------------- analysis classes
def check_analysis():
    fails, n = [], 0
    for screen, (rel, comps) in pt_bce.SCREENS.items():
        path = ROOT / "frontend" / "src" / rel
        if not path.exists():
            fails.append(f"{screen}: no file {rel}")
            continue
        src = path.read_text(encoding="utf-8")
        for pre, code in comps:
            n += 1
            cap = code[0].upper() + code[1:]
            if not re.search(rf"\b({re.escape(code)}|{re.escape(code)}(?:Mutation|Query)|handle{re.escape(cap)})\b", src):
                fails.append(f"{screen}.{pre}{cap}: '{code}' not in {rel}")
    neo4j = {"Claim", "AgentRule"}
    for ent, attrs in pt_bce.ENT.items():
        for a in attrs:
            n += 1
            field = pt_bce.CODE_FIELD.get((ent, a), a)
            ok = neo4j_property(ent, field) if ent in neo4j else java_field(pt_bce.code_class(ent), field)
            if not ok:
                fails.append(f"{ent}.{a}: no field '{field}'")
    for name, spec in pt_bce.MODULES.items():
        for ent, ops in spec["ops"].items():
            for op, real in ops:
                n += 1
                owner, method = real.split(".")
                if not has_method(owner, method):
                    fails.append(f"{name} {ent}.{op}(): {real} not found")
    report("Lớp phân tích: thành phần màn hình, thuộc tính, phương thức", n, fails)


def drawn_relations(build):
    """The associations drawn between two entity classes, as sorted pairs."""
    from collections import Counter
    p = vpgen.Project()
    cd = build(p)
    names = {s.el.name for s in cd.shapes.values()}
    ents = names & set(pt_bce.ENT)
    rels = Counter(tuple(sorted((r.src.name, r.dst.name))) for r in p.relations
                   if r.kind == "Association" and r.src.name in ents and r.dst.name in ents)
    return rels, ents


def check_relations():
    from collections import Counter
    fails, n = [], 0
    for build in pt_bce.DIAGRAMS:
        rels, ents = drawn_relations(build)
        # two classes are joined by one line, whatever the number of fields that join them in the code
        expected = Counter({tuple(sorted(r[:2])) for r in (*pt_bce.RELS, *pt_bce.COUNTED) if set(r[:2]) <= ents})
        n += sum(expected.values())
        label = getattr(build, "__name__", "")
        for m in sorted((expected - rels).elements()):
            fails.append(f"{label}: relation {m} of the entity diagram not drawn")
        for e in sorted((rels - expected).elements()):
            fails.append(f"{label}: relation {e} not in the entity diagram")
    _, ents = drawn_relations(pt_bce.pt_entities)      # its relations: compared with RELS above
    fails += [f"{e}: not in the whole-system entity diagram" for e in pt_bce.ENT if e not in ents]
    related = {c for r in (*pt_bce.RELS, *pt_bce.COUNTED) for c in r[:2]}
    fails += [f"{e} stands alone" for e in pt_bce.ENT if e not in related]
    for a, b, *_, path in pt_bce.COUNTED:
        n += 1
        uses = all(any(re.search(rf"\b{y}\b", TEXT[f]) for f in java_files(x) or PY) for x, y in zip(path, path[1:]))
        if not uses:
            fails.append(f"relation {a} - {b}: {' -> '.join(path)} not found in the code")
    neo4j_rel = {"ASSERTS"}
    for a, b, _, _, name, _ in pt_bce.RELS:
        n += 1
        if name in neo4j_rel:
            ok = re.search(rf"\[:{name}\]|:{name}\b", CYPHER) is not None
        else:
            ok = any(java_field(pt_bce.code_class(c), name) or java_field(pt_bce.code_class(c), name + "Id")
                     for c in (a, b))
        if not ok:
            fails.append(f"relation '{name}' ({a}-{b}): no field or Neo4j relationship")
    report("Lớp phân tích: quan hệ thực thể, thống nhất với biểu đồ toàn hệ thống", n, fails)


# ----------------------------------------------------------------------------- package diagram
def unit_deps_in_code():
    """(caller, called, "REST" or "") among the parts of the system, read from the Maven files,
    the gateway routes and the addresses the classes call."""
    deps, backend = set(), ROOT / "backend"
    def text(unit, pattern):
        return "\n".join(p.read_text(encoding="utf-8") for p in (backend / unit / "src/main").glob(pattern))
    for unit in tk_diagrams.MODULES:
        pom = (backend / unit / "pom.xml").read_text(encoding="utf-8")
        for block in re.findall(r"<dependency>(.*?)</dependency>", pom, re.S):
            lib = re.search(r"<artifactId>(platform-\w+)</artifactId>", block)
            if lib:
                deps.add((unit, lib[1], ""))
        java = text(unit, "java/**/*.java")
        if re.search(r'@Value\("\$\{app\.ai-service-url', java):
            deps.add((unit, "ai-service", "REST"))
        if '"/internal/work-feed' in java and "RequestMapping(\"/internal/work-feed" not in java:
            deps.add((unit, "workplace-service", "REST"))
        if re.search(r'uri\([^;]*"/internal/(?:users|auth)', java):
            deps.add((unit, "identity-service", "REST"))
    for env in re.findall(r"uri: \$\{(\w+)_SERVICE_URL", text("api-gateway", "resources/application.yml")):
        deps.add(("api-gateway", f"{env.lower()}-service", "REST"))
    if "/api" in (ROOT / "frontend/src/api/client.ts").read_text(encoding="utf-8"):
        deps.add(("frontend", "api-gateway", "REST"))
    return deps


def check_packages():
    """The package diagram of the whole system: every module of backend/pom.xml is drawn, and
    the lines are the calls and the shared libraries found in the code, no more and no fewer."""
    modules = set(re.findall(r"<module>([\w-]+)</module>", (ROOT / "backend/pom.xml").read_text(encoding="utf-8")))
    fails = [f"module {m} drawn or present in only one of the two" for m in sorted(modules ^ set(tk_diagrams.MODULES))]
    code, drawn = unit_deps_in_code(), set(tk_diagrams.UNIT_DEPS)
    fails += [f"use in the code, not drawn: {d}" for d in sorted(code - drawn)]
    fails += [f"use drawn, not found in the code: {d}" for d in sorted(drawn - code)]
    units = [*tk_diagrams.MODULES, *tk_diagrams.OUTER]
    fails += [f"package {u} stands alone" for u in units if not any(u in d[:2] for d in drawn)]
    inner = sum(len(tk_diagrams.unit_packages(u)) for u in units)
    report("Biểu đồ gói: gói và liên kết của toàn hệ thống", len(units) + inner + len(code | drawn), fails)


# ----------------------------------------------------------------------------- layered architecture
INFRA = {"PostgreSQL (5 CSDL)", "Redis", "RabbitMQ", "Tệp gốc", "Qdrant", "Neo4j (KB Cypher)", "LLM API", "api-gateway",
         "*Repository"}


def check_layers():
    fails, n = [], 0
    for members in tk_diagrams.CELLS.values():
        for name, _ in members:
            n += 1
            if name in INFRA or class_exists(name) or any(p.stem == name for p in PY):
                continue
            fails.append(f"Hình 2.3: no class or module '{name}'")
    report("Kiến trúc phân tầng: lớp và mô-đun", n, fails)


# ----------------------------------------------------------------------------- sequence diagrams
def printed(prefixes=("H2_", "SQ_", "TT_", "HD_", "H4_7")):
    md = (SUB / "rut_gon_chuong_2_6.md").read_text(encoding="utf-8")
    return set(re.findall(r"assets/vp/((?:%s)[\w]+)\.png" % "|".join(prefixes), md))


def check_sequences():
    import seq_specs
    fails, n = [], 0
    wanted = printed()
    builders = [f for name, f in vars(seq_specs).items() if callable(f) and name[0].islower() and name != "main"]
    seen = set()
    for f in builders:
        try:
            seq = f()
        except Exception:                                  # helpers that are not builders
            continue
        if not hasattr(seq, "msgs") or seq.name not in wanted or seq.name in seen:
            continue
        seen.add(seq.name)
        parts = [n for n, _ in seq.parts]
        for m in seq.msgs:
            if m["kind"] not in ("call", "self"):
                continue
            receiver = parts[m["b"]]
            if seq.name.startswith("SQ_PT_"):
                # analysis phase: a message to an entity is a method of it on the analysis class diagram
                ops = {o for mod in pt_bce.MODULES.values() for o, _ in mod["ops"].get(receiver, [])}
                for name in re.findall(r"(\w+)\(\)", m["text"]):
                    n += 1
                    if name not in ops:
                        fails.append(f"{seq.name}: {receiver}.{name}() is no method of the analysis class")
                continue
            mm = re.match(r"^(\w+)\(", m["text"])
            if not mm or not class_exists(receiver):
                continue
            n += 1
            if not has_method(receiver, mm.group(1)):
                fails.append(f"{seq.name}: {receiver}.{mm.group(1)}() not found")
    report(f"Tuần tự: thông điệp gọi phương thức ({len(seen)} biểu đồ)", n, fails)


# ----------------------------------------------------------------------------- state diagrams
def check_states():
    src = (HERE / "ch2_extra.py").read_text(encoding="utf-8")
    code = "\n".join(TEXT[p] for p in JAVA + PY)
    fails, n = [], 0
    for name in sorted(printed(("TT_",))):
        block = src[src.index(f'state_diagram("{name}"'):]
        block = block[:block.index("\n}, [")]
        for label in re.findall(r'"state", "([^"]+)"', block):
            for tok in re.findall(r"\b[A-Z][A-Z_]{3,}\b", label):
                n += 1
                if not re.search(rf'"{tok}"|\b{tok}\b\s*[,;(]', code):
                    fails.append(f"{name}: state value {tok} not in the code")
    report("Trạng thái: giá trị trạng thái", n, fails)


# ----------------------------------------------------------------------------- entity-relationship
def migration_schema_of(svc):
    """Replay the Flyway migrations of a service in version order: the columns of each table,
    and its foreign keys as (table, column, referenced table)."""
    schema, keys = {}, {}
    for f in sorted((ROOT / "backend" / svc).glob("src/main/resources/db/migration/V*.sql"),
                    key=lambda p: (int(re.match(r"V(\d+)", p.name).group(1)),)):
        sql = re.sub(r"--[^\n]*", "", f.read_text(encoding="utf-8"))
        for stmt in sql.split(";"):
            s = " ".join(stmt.split())
            m = re.match(r"(?i)CREATE TABLE (?:IF NOT EXISTS )?(?:public\.)?(\w+) \((.*)\)", s)
            if m:
                cols = []
                for part in re.split(r",(?![^(]*\))", m.group(2)):
                    w = part.strip().split()
                    if w and w[0].upper() not in ("CONSTRAINT", "PRIMARY", "UNIQUE", "FOREIGN", "CHECK"):
                        cols.append(w[0].strip('"'))
                        ref = re.search(r"(?i)REFERENCES (?:public\.)?(\w+)", part)
                        if ref:
                            keys[f"{m.group(1)}_{cols[-1]}_fkey"] = [m.group(1), cols[-1], ref.group(1)]
                schema[m.group(1)] = cols
                continue
            m = re.match(r"(?i)ALTER TABLE (?:ONLY )?(?:public\.)?(\w+) (.*)", s)
            if not m or m.group(1) not in schema:
                continue
            t, rest = m.group(1), m.group(2)
            for col in re.findall(r"(?i)ADD COLUMN (?:IF NOT EXISTS )?(\w+)", rest):
                schema[t].append(col)
            for col, ref in re.findall(r"(?i)ADD COLUMN (?:IF NOT EXISTS )?(\w+)[^,]*? REFERENCES (?:public\.)?(\w+)", rest):
                keys[f"{t}_{col}_fkey"] = [t, col, ref]
            for key, col, ref in re.findall(r"(?i)ADD CONSTRAINT (\w+) FOREIGN KEY \((\w+)\) REFERENCES (?:public\.)?(\w+)", rest):
                keys[key] = [t, col, ref]
            for key in re.findall(r"(?i)DROP CONSTRAINT (?:IF EXISTS )?(\w+)", rest):
                keys.pop(key, None)
            for col in re.findall(r"(?i)DROP COLUMN (?:IF EXISTS )?(\w+)", rest):
                schema[t] = [c for c in schema[t] if c != col]
            for a, b in re.findall(r"(?i)RENAME COLUMN (\w+) TO (\w+)", rest):
                schema[t] = [b if c == a else c for c in schema[t]]
            r = re.match(r"(?i)RENAME TO (\w+)", rest)
            if r:
                schema[r.group(1)] = schema.pop(t)
                keys = {k: [r.group(1) if v == t else v for v in key] for k, key in keys.items()}
        for dropped in re.findall(r"(?i)DROP TABLE (?:IF EXISTS )?(\w+)", sql):
            schema.pop(dropped, None)
            keys = {k: v for k, v in keys.items() if dropped not in (v[0], v[2])}
    return schema, {tuple(v) for v in keys.values()}


def erd_data():
    """The data of the entity-relationship diagrams in ch2_diagrams.py, read without drawing them."""
    tree = ast.parse((HERE / "ch2_diagrams.py").read_text(encoding="utf-8"))
    wanted = {"V", "UID", "COLS", "TABLE", "PK", "DATABASES", "FKS", "BY_VALUE", "BRIEF", "ACROSS", "OUTSIDE"}
    found: dict = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            target = node.targets[0]
            names = {t.id for t in (target.elts if isinstance(target, ast.Tuple) else [target]) if isinstance(t, ast.Name)} \
                or ({"COLS"} if isinstance(target, ast.Subscript) and getattr(target.value, "id", "") == "COLS" else set())
            if names & wanted:
                exec(compile(ast.Module([node], []), "ch2_diagrams.py", "exec"), found)
    return SimpleNamespace(**{k: found[k] for k in wanted if k in found})


# the two tables of the event outbox and inbox, the same in every database and related to
# none: described in the text of appendix B.4 instead of standing alone in five diagrams
EVENT_TABLES = {"outbox_events", "processed_events"}


def check_erd():
    """Both ways: the tables, columns and foreign keys of each database against those drawn;
    and every table drawn has a relation."""
    d = erd_data()
    fails, n = [], 0

    def compare(what, real, drawn):
        nonlocal n
        n += len(real | drawn)
        fails.extend(f"{what} {x} not drawn" for x in sorted(map(str, real - drawn)))
        fails.extend(f"{what} {x} not in the schema" for x in sorted(map(str, drawn - real)))

    for db, keys in d.DATABASES.items():
        schema, fks = migration_schema_of(f"{db.removesuffix('_db')}-service")
        compare(f"{db}: table", set(schema) - EVENT_TABLES, {d.TABLE[k] for k in keys})
        for k in keys:
            compare(f"{db}.{d.TABLE[k]}: column", set(schema.get(d.TABLE[k], [])), {c[0] for c in d.COLS[k]})
        compare(f"{db}: foreign key", fks, {(d.TABLE[b], col, d.TABLE[a]) for a, b, col in d.FKS[db]})
        linked = {k for r in d.FKS[db] + d.BY_VALUE[db] for k in r[:2]}
        fails.extend(f"{db}.{d.TABLE[k]} stands alone" for k in keys if k not in linked)
        for parent, child, label, *_ in d.BY_VALUE[db]:     # the label is the column that holds the value
            n += 1
            if label not in {c[0] for k in (parent, child) if k in d.COLS for c in d.COLS[k]}:
                fails.append(f"{db}: {parent} - {child}: no column {label}")
    shown = {k for db in d.DATABASES if db != "work_db" for k in d.DATABASES[db]}
    compare("overview: table", shown, set(d.BRIEF))
    linked = {k for db in d.DATABASES if db != "work_db" for r in d.FKS[db] + d.BY_VALUE[db] for k in r[:2]}
    fails.extend(f"overview: {k} stands alone" for k in d.BRIEF if k not in linked | {x for r in d.ACROSS for x in r[:2]})
    report("Thực thể – quan hệ: bảng, cột, khóa ngoại (đối chiếu migration Flyway)", n, fails)


# ----------------------------------------------------------------------------- design classes
TS_GLOBAL = {"File", "Record"}


def ts_type_exists(screen_file: str, ident: str) -> bool:
    src = (ROOT / "frontend" / "src" / screen_file).read_text(encoding="utf-8")
    if ident in TS_GLOBAL or re.search(rf"<{re.escape(ident)}[\s.>/]", src):
        return True
    if ident == "Button" and "<Modal" in src:               # a dialog submits with its OK button
        return True
    decl = rf"\b(?:interface|type|class|function|const|enum)\s+{re.escape(ident)}\b"
    return any(re.search(decl, TEXT[p]) for p in TS)


def designs():
    """Build every design diagram once and keep its Design (models, nets)."""
    built, real = [], tk_design.Design.build

    def keep(self):
        built.append(self)
        return real(self)
    tk_design.Design.build = keep
    try:
        for build in tk_design.DIAGRAMS:
            build(vpgen.Project())
    finally:
        tk_design.Design.build = real
    return built


def source_text(model) -> str:
    path = ROOT / model.source if model.source else None
    return path.read_text(encoding="utf-8", errors="ignore") if path and path.exists() else ""


def check_design():
    fails, n = [], 0
    for screen, types in tk_design.PAGE_TYPES.items():
        rel = pt_bce.SCREENS[screen][0]
        for code, typ in types.items():
            for ident in re.findall(r"\b[A-Z]\w*(?:\.[A-Z]\w*)?", typ):
                n += 1
                if not ts_type_exists(rel, ident.split(".")[0]):
                    fails.append(f"{screen}.{code} : {typ}: '{ident}' is no JSX tag of {rel} nor a type of frontend/src")
    code = pt_bce.code_class      # an entity class is drawn under its business name
    for d in designs():
        m = d.models
        joined = {k for net in d.nets for k in (net.a, net.b)}
        n += len(m)
        fails += [f"{d.name}: {m[k].name} stands alone" for k in m if k not in joined]
        for net in d.nets:
            a, b = m[net.a], m[net.b]
            n += 1
            if net.use and a.name.endswith("Repository"):
                # a repository reads and writes the entity it is declared for
                if not re.search(rf"\b{re.escape(a.name)}\b[^{{]*JpaRepository<\s*{re.escape(code(b.name))}\b", source_text(a)):
                    fails.append(f"{d.name}: {a.name} is no JpaRepository<{b.name}, …>")
            elif net.use:           # page to controller and controller to data class come from the code itself (tk_design.Tiers)
                key = re.sub(r"^(?:GET|POST|PUT|PATCH|DELETE)\s+", "", net.source).rstrip("…").rstrip("/")
                # a client takes the path from its caller (AiGatewayService.forward("CHAT", "/api/v1/chat/ask"))
                # the services that hold the client are not drawn: read every class of the backend with such a field
                texts = [source_text(a)]
                if a.source and "src/main/java" in a.source:
                    field = re.compile(rf"^\s*(?:private|protected|public)?\s*(?:final\s+)?{re.escape(a.name)}\s+\w+\s*;", re.M)
                    texts += [TEXT[f] for f in JAVA if field.search(TEXT[f])]
                if not any(key in x for x in texts):
                    fails.append(f"{d.name}: '{net.source}' not in the code of {a.name} or its callers")
            elif net.held:          # tk_design.held_pages reads the JSX tags of the page
                if (a.name, b.name) not in tk_design.held_pages([a.name, b.name]):
                    fails.append(f"{d.name}: {a.name} does not hold <{b.name}>")
            elif not any(all(java_field(code(x.name), f) or java_field(code(x.name), f + "Id") for f in net.source.split(", "))
                         for x in (a, b)):
                fails.append(f"{d.name}: relation '{net.source}' is no field of {a.name} or {b.name}")
    report("Lớp thiết kế: kiểu thuộc tính màn hình, liên kết, kế thừa", n, fails)


# ----------------------------------------------------------------------------- traceability tables
def check_trace_tables():
    """Each table captioned "Truy vết …" names classes and call paths that exist in the code."""
    fails, n, caps = [], 0, []
    for f in ("chuong_2.md", "phu_luc.md"):
        lines = (SUB / "rut_gon" / f).read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            m = re.match(r"^\*(Bảng [\dA-Z]+\.\d+)\. Truy vết", line)
            if not m:
                continue
            caps.append(m[1])
            j = i - 1
            while j >= 0 and not lines[j].startswith("|"):
                j -= 1
            rows = []
            while j >= 0 and lines[j].startswith("|"):
                rows.append(lines[j])
                j -= 1
            text = "\n".join(rows)
            for owner, method in re.findall(r"`(\w+)\.(\w+)`", text):
                if method in ("py", "ts", "tsx", "java"):          # a file name
                    n += 1
                    if not any(q.name == f"{owner}.{method}" for q in ROOT.rglob(f"{owner}.{method}")):
                        fails.append(f"{m[1]} file {owner}.{method} not found")
                elif owner[0].isupper() or owner in PYIDX:
                    n += 1
                    if not (has_method(owner, method) or (owner in PYIDX and method in PYIDX[owner].get("__module__", ()))):
                        fails.append(f"{m[1]} {owner}.{method} not found")
            for name in re.findall(r"`([A-Z]\w+)`", text):
                n += 1
                if not (class_exists(name) or name in pt_bce.SCREENS
                        or (name in pt_bce.ENT and class_exists(pt_bce.code_class(name)))
                        or name in ("Claim", "AgentRule")):              # Neo4j labels, checked above
                    fails.append(f"{m[1]} class {name} not found")
    if not caps:
        fails.append("no trace table found")
    report("Bảng truy vết " + ", ".join(caps) + ": lớp và đường gọi", n, fails)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    for check in (check_analysis, check_relations, check_packages, check_layers, check_sequences, check_states,
                  check_erd, check_trace_tables, check_design):
        check()
    bad = 0
    for name, n, fails in results:
        print(f"{'OK ' if not fails else 'FAIL'} {name}: {n} mục, {len(fails)} lệch")
        for f in fails:
            print("     -", f)
        bad += len(fails)
    if "--md" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--md") + 1])
        rows = ["| Kiểm tra | Số mục | Lệch |", "| :--- | ---: | ---: |"]
        rows += [f"| {name} | {n} | {len(fails)} |" for name, n, fails in results]
        out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
