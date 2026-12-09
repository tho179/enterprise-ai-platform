"""Check the thesis diagrams against the code: every name a diagram shows must exist there.

    python verify_diagrams.py            # prints a report, exit code 1 if anything fails
    python verify_diagrams.py --md out   # also writes the summary table (Markdown) to out

Checked, per kind of diagram (the data each generator draws from):
  analysis classes (pt_bce)   screen components in the React file; entity fields in the JPA
                              class (Neo4j properties in the Cypher files); each method in the
                              class that carries it out; association names in an entity's
                              fields or a Neo4j relationship; each function's entity relations
                              equal to those of the whole-system entity diagram
  package diagram             unit dependencies recomputed from routes, clients, listeners
                              and imports
  layered architecture        every class named exists
  sequence diagrams           every message naming a method exists in the receiving class
  state diagrams              every upper-case state value is a constant in the code
  entity-relationship         tables and columns equal the schema: the live PostgreSQL when
                              Docker runs, else the Flyway migrations
  traceability tables         every `Class.method` in tables 2.5, 2.7 and 2.9 exists
  design classes (tk_design)  members are read from the code as the diagrams are built; here:
                              every type of a screen attribute is a JSX tag of the screen or a
                              type of frontend/src; every association drawn from a field is a
                              field of that type; every relation name a field of an end;
                              every generalization a supertype in the code; every dependency
                              label (a path, an event, a field) in the code of its source
"""
from __future__ import annotations

import ast
import re
import subprocess
import sys
from pathlib import Path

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
    """The associations drawn between two entity classes: (sorted pair, shown name)."""
    from collections import Counter
    p = vpgen.Project()
    cd = build(p)
    names = {s.el.name for s in cd.shapes.values()}
    ents = names & set(pt_bce.ENT)
    rels = Counter((tuple(sorted((r.src.name, r.dst.name))), r.name or "") for r in p.relations
                   if r.kind == "Association" and r.src.name in ents and r.dst.name in ents)
    return rels, ents


def check_relations():
    from collections import Counter
    fails, n = [], 0
    for build in pt_bce.DIAGRAMS:
        rels, ents = drawn_relations(build)
        expected = Counter((tuple(sorted((a, b))), pt_bce.shown_name(r)) for r in pt_bce.RELS
                           for a, b in [(r[0], r[1])] if a in ents and b in ents)
        n += sum(expected.values())
        label = getattr(build, "__name__", "")
        for m in sorted((expected - rels).elements()):
            fails.append(f"{label}: relation {m} of the entity diagram not drawn")
        for e in sorted((rels - expected).elements()):
            fails.append(f"{label}: relation {e} not in the entity diagram")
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
def computed_unit_deps():
    deps = set()
    yml = (ROOT / "backend/api-gateway/src/main/resources/application.yml").read_text(encoding="utf-8")
    for env, unit in [("IDENTITY", "identity-service"), ("DOCUMENT", "document-service"),
                      ("ASSISTANT", "assistant-service"), ("WORKPLACE", "workplace-service")]:
        if f"{env}_SERVICE_URL" in yml:
            deps.add(("api-gateway", unit, "REST"))
    if "/api" in (ROOT / "frontend/src/api/client.ts").read_text(encoding="utf-8"):
        deps.add(("frontend", "api-gateway", "REST"))
    units = ["identity-service", "document-service", "assistant-service", "workplace-service"]
    unit_of = lambda p: next((u for u in units + ["api-gateway", "platform-common"] if f"/{u}/" in p.as_posix()), None)  # noqa: E731
    pc_classes = {p.stem for p in JAVA if unit_of(p) == "platform-common"}
    listen, publish = {}, {}
    for p in JAVA:
        u, src = unit_of(p), TEXT[p]
        if u not in units:
            continue
        if re.search(r"ai-service-url|AI_SERVICE_URL", src):
            deps.add((u, "ai-service", "REST"))
        if re.search(r"identity(-service)?[-_]?url|IDENTITY_SERVICE_URL", src, re.I) and "RestClient" in src:
            deps.add((u, "identity-service", "REST"))
        for imp in re.findall(r"^import com\.tho\.enterpriseai\.\w+\.(\w+);", src, re.M):
            if imp in pc_classes and not any(q.stem == imp and unit_of(q) == u for q in JAVA):
                deps.add((u, "platform-common", "import"))
        events = set(re.findall(r"Events\.([A-Z_]+)", src))
        target = listen if "@RabbitListener" in src else publish
        for e in events:
            target.setdefault(e, set()).add(u)
    for e, consumers in listen.items():
        for c in consumers:
            for pub in publish.get(e, ()):
                if pub != c:
                    deps.add((c, pub, "AMQP"))
    return deps


def check_packages():
    fails = []
    drawn = set()
    for src, dst, label, _ in tk_diagrams.UNIT_DEPS:
        for kind in ("REST", "AMQP", "import"):
            if kind in label:
                drawn.add((src, dst, kind))
    code = computed_unit_deps()
    for d in sorted(code - drawn):
        fails.append(f"dependency in the code, not drawn: {d}")
    for d in sorted(drawn - code):
        fails.append(f"dependency drawn, not found in the code: {d}")
    report("Biểu đồ gói: phụ thuộc giữa các thành phần", len(drawn | code), fails)


# ----------------------------------------------------------------------------- layered architecture
INFRA = {"PostgreSQL (4 CSDL)", "Redis", "RabbitMQ", "Tệp gốc", "Qdrant", "Neo4j (KB Cypher)", "LLM API", "api-gateway",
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
def migration_schema():
    """Replay each service's Flyway migrations in version order; the four databases are kept apart."""
    merged = {}
    for svc in sorted({f.parts[-7] for f in (ROOT / "backend").glob("*/src/main/resources/db/migration/V*.sql")}):
        for t, cols in migration_schema_of(svc).items():
            merged.setdefault(t, []).extend(c for c in cols if c not in merged.get(t, []))
    return merged


def migration_schema_of(svc):
    schema = {}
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
                schema[m.group(1)] = cols
                continue
            m = re.match(r"(?i)ALTER TABLE (?:ONLY )?(?:public\.)?(\w+) (.*)", s)
            if not m or m.group(1) not in schema:
                continue
            t, rest = m.group(1), m.group(2)
            for col in re.findall(r"(?i)ADD COLUMN (?:IF NOT EXISTS )?(\w+)", rest):
                schema[t].append(col)
            for col in re.findall(r"(?i)DROP COLUMN (?:IF EXISTS )?(\w+)", rest):
                schema[t] = [c for c in schema[t] if c != col]
            for a, b in re.findall(r"(?i)RENAME COLUMN (\w+) TO (\w+)", rest):
                schema[t] = [b if c == a else c for c in schema[t]]
            r = re.match(r"(?i)RENAME TO (\w+)", rest)
            if r:
                schema[r.group(1)] = schema.pop(t)
    return schema


def live_schema():
    try:
        out = subprocess.run(["docker", "exec", "enterprise-ai-platform-postgres-1", "sh", "-c",
                              'for d in identity_db document_db assistant_db workplace_db; do psql -U "$POSTGRES_USER" -d $d '
                              '-Atc "select table_name, column_name from information_schema.columns where table_schema=\'public\'"; done'],
                             capture_output=True, text=True, timeout=60)
    except Exception:
        return None
    if out.returncode != 0 or not out.stdout.strip():
        return None
    schema = {}
    for line in out.stdout.splitlines():
        t, _, c = line.partition("|")
        schema.setdefault(t, []).append(c)
    return schema


def erd_tables():
    """The drawn tables: COLS (key -> column tuples) and TABLE (key -> name) of ch2_diagrams.py."""
    tree = ast.parse((HERE / "ch2_diagrams.py").read_text(encoding="utf-8"))
    cols, names = {}, {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            target = node.targets[0].id
            if target == "COLS":
                for k, v in zip(node.value.keys, node.value.values):
                    cols[k.value] = [t.elts[0].value for t in v.elts]
            elif target == "TABLE":
                names = ast.literal_eval(node.value)
    cols["directory"] = [c for c in cols["users"] if c != "password"]    # as ch2_diagrams derives it
    return {names[k]: v for k, v in cols.items() if k in names}


def check_erd():
    live = live_schema()
    schema, source = (live, "PostgreSQL đang chạy") if live else (migration_schema(), "migration Flyway")
    fails, n = [], 0
    for table, cols in erd_tables().items():
        if table not in schema:
            fails.append(f"table {table} not in the schema")
            continue
        for c in cols:
            n += 1
            if c not in schema[table]:
                fails.append(f"{table}.{c} not in the schema")
    report(f"Thực thể – quan hệ: bảng và cột (đối chiếu {source})", n, fails)


# ----------------------------------------------------------------------------- design classes
TS_GLOBAL = {"File"}


def ts_type_exists(screen_file: str, ident: str) -> bool:
    src = (ROOT / "frontend" / "src" / screen_file).read_text(encoding="utf-8")
    if ident in TS_GLOBAL or re.search(rf"<{re.escape(ident)}[\s.>/]", src):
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
        for net in d.nets:
            a, b = m[net.a], m[net.b]
            n += 1
            if net.kind == "Association" and not net.named:
                # the attributes may be hidden in this diagram (TK2_10 draws the callers bare)
                shown = any(re.sub(r"^(?:List|Set|Collection)<(.+)>$", r"\1", x.type) == b.name for x in a.attributes)
                declared = re.search(rf"^\s*(?:private|protected|public)?\s*(?:final\s+)?{re.escape(code(b.name))}\s+\w+\s*;",
                                     source_text(a), re.M)
                if not (shown or declared):
                    fails.append(f"{d.name}: {a.name} has no field of type {b.name}")
            elif net.kind == "Association":
                if not (java_field(code(a.name), net.label) or java_field(code(b.name), net.label)):
                    fails.append(f"{d.name}: relation '{net.label}' is no field of {a.name} or {b.name}")
            elif net.kind == "Generalization":
                base = b.name.split("<")[0]
                if not re.search(rf"\bextends\s+[^{{]*\b{re.escape(base)}\b", source_text(a)):
                    fails.append(f"{d.name}: {a.name} does not extend {base}")
            elif net.kind == "Dependency" and a.name.endswith("Repository") and not b.name.startswith("JpaRepository"):
                # a repository reads and writes the entity it is declared for
                if not re.search(rf"\b{re.escape(a.name)}\b[^{{]*JpaRepository<\s*{re.escape(code(b.name))}\b", source_text(a)):
                    fails.append(f"{d.name}: {a.name} is no JpaRepository<{b.name}, …>")
            elif (net.kind == "Dependency" and net.label and net.label != "user.upserted"
                  and (code(a.name) != a.name or a.name == "User")):
                # an entity naming a class of another service by value: each label a field of it
                for f in net.label.split(", "):
                    if not java_field(code(a.name), f):
                        fails.append(f"{d.name}: '{f}' is no field of {code(a.name)}")
            elif net.kind == "Dependency" and net.label:
                key = re.sub(r"^(?:GET|POST|PUT|PATCH|DELETE)\s+", "", net.label).rstrip("…").rstrip("/")
                # a client takes the path from its caller (AiGatewayService.forward("CHAT", "/api/v1/chat/ask"))
                # the services that hold the client are not drawn: read every class of its module with such a field
                texts = [source_text(a)]
                if a.source and "src/main/java" in a.source:
                    src = ROOT / a.source.split("src/main/java")[0] / "src/main/java"
                    field = re.compile(rf"^\s*(?:private|protected|public)?\s*(?:final\s+)?{re.escape(a.name)}\s+\w+\s*;", re.M)
                    texts += [t for f in src.rglob("*.java")
                              if field.search(t := f.read_text(encoding="utf-8", errors="ignore"))]
                if not any(key in t for t in texts) and not java_field(a.name, key):
                    fails.append(f"{d.name}: '{net.label}' not in the code of {a.name} or its callers")
    report("Lớp thiết kế: kiểu thuộc tính màn hình, liên kết, kế thừa, phụ thuộc", n, fails)


# ----------------------------------------------------------------------------- traceability tables
def check_trace_tables():
    """Each table captioned "Truy vết chức năng …" maps analysis methods to code."""
    fails, n, caps = [], 0, []
    for f in ("chuong_2.md", "phu_luc.md"):
        lines = (SUB / "rut_gon" / f).read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            m = re.match(r"^\*(Bảng [\dA-Z]+\.\d+)\. Truy vết chức năng", line)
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
            for owner, method in re.findall(r"`(\w+)\.(\w+)`", "\n".join(rows)):
                if owner[0].isupper() or owner in PYIDX:
                    n += 1
                    if not (has_method(owner, method) or (owner in PYIDX and method in PYIDX[owner].get("__module__", ()))):
                        fails.append(f"{m[1]} {owner}.{method} not found")
    if len(caps) != 3:
        fails.append(f"expected three trace tables, found {caps}")
    report("Bảng truy vết " + ", ".join(caps) + ": đường gọi", n, fails)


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
