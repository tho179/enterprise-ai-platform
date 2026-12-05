"""Read the real classes of the backend (Java) and ai-service (Python).

The detailed class diagrams (tk_diagrams.py) take every attribute and
operation from here, so a figure always matches the code it documents.

    python code_model.py backend document/DocumentService
    python code_model.py ai app/rag_service.py:RAGService
"""
from __future__ import annotations

import ast
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[5]
# The Java services are Maven modules (ADR 0015); a class is looked up in this order,
# so user/User and ai/AiGatewayClient resolve to identity- and assistant-service.
JAVA_MODULES = ["identity-service", "document-service", "assistant-service", "platform-common",
                "workplace-service", "api-gateway"]
JAVA_ROOTS = [REPO / "backend" / m / "src/main/java/com/tho/enterpriseai" for m in JAVA_MODULES]
JAVA_ROOT = JAVA_ROOTS[0]


def java_path(rel: str) -> Path:
    # "workplace-service:user/User" picks one module when two hold the same class.
    if ":" in rel:
        module, rel = rel.split(":", 1)
        return REPO / "backend" / module / "src/main/java/com/tho/enterpriseai" / f"{rel}.java"
    for root in JAVA_ROOTS:
        path = root / f"{rel}.java"
        if path.exists():
            return path
    raise FileNotFoundError(f"{rel}.java in none of {JAVA_MODULES}")
PY_ROOT = REPO / "ai-service"

STEREOTYPES = {
    "RestController": "RestController", "Service": "Service", "Repository": "Repository",
    "Entity": "Entity", "Component": "Component", "Configuration": "Configuration",
}


@dataclass
class Member:
    name: str
    type: str = ""
    visibility: str = "private"   # private | public | protected


@dataclass
class ClassModel:
    name: str
    stereotype: str = ""
    attributes: list[Member] = field(default_factory=list)
    operations: list[Member] = field(default_factory=list)
    source: str = ""

    def keep(self, attributes=None, operations=None) -> "ClassModel":
        """A copy holding only the named members, in the given order."""
        def pick(members, names):
            if names is None:
                return list(members)
            # A member is named by its bare name ("ask", "_fuse_hits") or its
            # full signature; the signature shown always comes from the code.
            by_name = {}
            for m in members:
                by_name[m.name] = m
                by_name.setdefault(m.name.split("(")[0], m)
            key = lambda n: n if n in by_name else n.split("(")[0].lstrip("_")  # noqa: E731
            missing = [n for n in names if key(n) not in by_name]
            if missing:
                raise KeyError(f"{self.name}: no member {missing} in {self.source}")
            return [by_name[key(n)] for n in names]
        return ClassModel(self.name, self.stereotype, pick(self.attributes, attributes),
                          pick(self.operations, operations), self.source)


# ------------------------------------------------------------------ Java
def _simple(type_name: str) -> str:
    """java.util.List<com.x.Y> -> List<Y>; drops annotations and final."""
    type_name = re.sub(r"@\w+(\([^)]*\))?\s*", "", type_name).replace("final ", "")
    return re.sub(r"\b(?:[a-z]\w*\.)+([A-Z]\w*)", r"\1", type_name).strip()


def _split_params(params: str) -> list[str]:
    out, depth, cur = [], 0, ""
    for ch in params:
        if ch in "<(":
            depth += 1
        elif ch in ">)":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    return out


def _strip_annotations(text: str) -> str:
    """Remove @Annotation and @Annotation(...balanced...) everywhere."""
    out, i = [], 0
    while i < len(text):
        m = re.match(r"@[\w.]+", text[i:]) if text[i] == "@" else None
        if not m:
            out.append(text[i])
            i += 1
            continue
        i += m.end()
        j = i
        while j < len(text) and text[j] in " 	":
            j += 1
        if j < len(text) and text[j] == "(":
            depth = 0
            for k in range(j, len(text)):
                depth += {"(": 1, ")": -1}.get(text[k], 0)
                if depth == 0:
                    i = k + 1
                    break
        out.append(" ")
    return "".join(out)


_DECL = r"public\s+(?:final\s+|abstract\s+)?(class|interface|record|enum)\s+(\w+)"


def java_class(rel: str) -> ClassModel:
    path = java_path(rel)
    text = re.sub(r"/\*.*?\*/|//[^\n]*", "", path.read_text(encoding="utf-8"), flags=re.S)
    decl = re.search(_DECL, text)
    prefix = text[:decl.start()]
    prefix = prefix[prefix.rfind(";") + 1:]          # annotations after the last import
    found = re.findall(r"@(\w+)", prefix)
    stereotype = next((STEREOTYPES[a] for a in found if a in STEREOTYPES), "")
    body = _strip_annotations(text)
    head = re.search(_DECL, body)
    kind, name = head.group(1), head.group(2)
    model = ClassModel(name, stereotype, source=path.relative_to(REPO).as_posix())
    if kind == "record":
        comps = re.search(rf"record\s+{name}\s*\((.*?)\)\s*(?:implements[^{{]*)?\{{", body, re.S).group(1)
        model.stereotype = model.stereotype or "DTO"
        for param in _split_params(comps):
            ptype, pname = param.strip().rsplit(None, 1)
            model.attributes.append(Member(pname, _simple(ptype), "private"))
        return model
    if kind == "interface":
        ext = re.search(rf"interface\s+{name}\s+extends\s+([^{{]+)\{{", body)
        if ext and "Repository" in ext.group(1):
            model.stereotype = "Repository"
        for m in re.finditer(r"^\s+(?:default\s+)?([\w<>\[\], ?.]+?)\s+(\w+)\s*\(([^)]*)\)\s*;", body, re.M):
            model.operations.append(Member(f"{m.group(2)}({_params(m.group(3))})", _simple(m.group(1)), "public"))
        return model
    depth_body = _class_body(body, head.end())
    for m in re.finditer(r"^[ 	]+(private|protected|public)\s+(static\s+)?(final\s+)?"
                         r"([\w<>\[\], ?.]+?)\s+(\w+)\s*(?:=[^;]*)?;", depth_body, re.M):
        if m.group(2) and m.group(3):
            continue                                   # constants
        model.attributes.append(Member(m.group(5), _simple(m.group(4)), m.group(1)))
    for m in re.finditer(r"^[ 	]+(public|protected)\s+(?:static\s+)?(?:<[^>]+>\s+)?"
                         r"([\w<>\[\], ?.]+?)\s+(\w+)\s*\(([^)]*)\)", depth_body, re.M):
        if m.group(3) == name or m.group(2) in ("record", "class", "interface", "enum"):
            continue
        model.operations.append(Member(f"{m.group(3)}({_params(m.group(4))})", _simple(m.group(2)), m.group(1)))
    return model


def _params(params: str) -> str:
    names = []
    for param in _split_params(params):
        param = param.strip()
        if param:
            names.append(param.rsplit(None, 1)[-1])
    return ", ".join(names)


def _class_body(body: str, start: int) -> str:
    """Members at the first nesting level of the class (inner classes excluded)."""
    i = body.index("{", start)
    depth, out, line_start = 0, [], i + 1
    for j in range(i, len(body)):
        ch = body[j]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                break
        if depth == 1 or (depth == 2 and ch == "{"):
            out.append(ch)
        elif ch == "\n":
            out.append("\n")
    return "".join(out)


# ---------------------------------------------------------------- Python
def py_class(spec: str) -> ClassModel:
    """'app/rag_service.py:RAGService' -> attributes from __init__, public methods."""
    rel, name = spec.split(":")
    path = PY_ROOT / rel
    tree = ast.parse(path.read_text(encoding="utf-8"))
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == name)
    model = ClassModel(name, source=path.relative_to(REPO).as_posix())
    seen = set()
    for item in node.body:
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
            model.attributes.append(Member(item.target.id, _ann(item.annotation), "public"))
            seen.add(item.target.id)
        elif isinstance(item, ast.Assign) and isinstance(item.targets[0], ast.Name) and item.targets[0].id.islower():
            model.attributes.append(Member(item.targets[0].id, _value_type(item.value), "public"))
            seen.add(item.targets[0].id)
    init = next((i for i in node.body if isinstance(i, ast.FunctionDef) and i.name == "__init__"), None)
    if init is not None:
        hints = {a.arg: _ann(a.annotation) for a in init.args.args if a.annotation is not None}
        for stmt in ast.walk(init):
            targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target] if isinstance(stmt, ast.AnnAssign) else []
            for t in targets:
                elts = t.elts if isinstance(t, ast.Tuple) else [t]
                for e in elts:
                    if isinstance(e, ast.Attribute) and isinstance(e.value, ast.Name) and e.value.id == "self" \
                            and e.attr not in seen:
                        seen.add(e.attr)
                        value = stmt.value
                        typ = _ann(stmt.annotation) if isinstance(stmt, ast.AnnAssign) else _guess(value, hints)
                        vis = "private" if e.attr.startswith("_") else "public"
                        model.attributes.append(Member(e.attr.lstrip("_"), typ, vis))
    for item in node.body:
        if isinstance(item, ast.FunctionDef) and (not item.name.startswith("__") or item.name == "__call__"):
            args = [a.arg for a in item.args.args if a.arg not in ("self", "cls")]
            ret = _ann(item.returns) if item.returns is not None else ""
            vis = "private" if item.name.startswith("_") and item.name != "__call__" else "public"
            model.operations.append(Member(f"{item.name.lstrip('_') if vis == 'private' else item.name}({', '.join(args)})",
                                           ret, vis))
    return model


def py_module(rel: str, name: str | None = None) -> ClassModel:
    """A Python module drawn as a «module» class: its public functions are the operations."""
    path = PY_ROOT / rel
    tree = ast.parse(path.read_text(encoding="utf-8"))
    model = ClassModel(name or path.stem, "module", source=path.relative_to(REPO).as_posix())
    for item in tree.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in item.args.args]
            vis = "private" if item.name.startswith("_") else "public"
            ret = _ann(item.returns) if item.returns is not None else ""
            model.operations.append(Member(f"{item.name.lstrip('_')}({', '.join(args)})", ret, vis))
        elif isinstance(item, (ast.Assign, ast.AnnAssign)):
            target = item.targets[0] if isinstance(item, ast.Assign) else item.target
            if isinstance(target, ast.Name) and target.id.isupper():
                typ = _ann(item.annotation) if isinstance(item, ast.AnnAssign) else _value_type(item.value)
                model.attributes.append(Member(target.id, typ, "public"))
    return model


def cypher_file(name: str, keep: list[str] | None = None) -> ClassModel:
    """A .cypher file of the KB as a «Cypher» class; its named blocks are the operations."""
    path = PY_ROOT / "app/knowledge_graph/cypher" / name
    blocks = re.findall(r"//\s*:name\s+(\w+)", path.read_text(encoding="utf-8"))
    missing = [b for b in keep or [] if b not in blocks]
    if missing:
        raise KeyError(f"{name}: no block {missing}")
    model = ClassModel(name, "Cypher", source=path.relative_to(REPO).as_posix())
    model.operations = [Member(b, "", "public") for b in (keep or blocks)]
    return model


def _ann(node) -> str:
    if node is None:
        return ""
    text = ast.unparse(node)
    text = re.sub(r"Optional\[(.*)\]$", r"\1 | None", text)
    return text.replace("Dict[str, Any]", "dict").replace("List[", "list[").replace("Dict[", "dict[").replace("Tuple[", "tuple[")


def _value_type(value) -> str:
    if isinstance(value, ast.Constant):
        return type(value.value).__name__
    return ""


def _guess(value, hints) -> str:
    if isinstance(value, ast.Name) and value.id in hints:
        return hints[value.id]
    if isinstance(value, ast.BoolOp):
        for v in value.values:
            if isinstance(v, ast.Call) and isinstance(v.func, ast.Name):
                return v.func.id
            if isinstance(v, ast.Name) and v.id in hints:
                return hints[v.id].replace(" | None", "")
    if isinstance(value, ast.Call):
        func = value.func
        if isinstance(func, ast.Name) and func.id[:1].isupper():
            return func.id
        if isinstance(func, ast.Attribute) and func.attr[:1].isupper():
            return func.attr
        if isinstance(func, ast.Attribute) and func.attr == "driver":
            return "Driver"
    if isinstance(value, ast.Constant):
        return type(value.value).__name__
    return ""


def dump(model: ClassModel) -> str:
    sign = {"private": "-", "public": "+", "protected": "#"}
    lines = [f"{model.name} «{model.stereotype}»  ({model.source})"]
    lines += [f"  {sign[a.visibility]}{a.name} : {a.type}" for a in model.attributes]
    lines += [f"  {sign[o.visibility]}{o.name} : {o.type}" for o in model.operations]
    return "\n".join(lines)


if __name__ == "__main__":
    kind = sys.argv[1]
    for spec in sys.argv[2:]:
        print(dump(java_class(spec) if kind == "backend" else py_class(spec) if ":" in spec else py_module(spec)))
