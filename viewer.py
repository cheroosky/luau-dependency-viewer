"""Trace literal Luau dependencies and report simple cycles without executing code."""

import argparse
import json
import posixpath
import re
from pathlib import Path

TOKEN = re.compile(
    r"""(?:--)?\[(=*)\[.*?\]\1\]|--[^\n]*|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`|[A-Za-z_]\w*|\S""",
    re.DOTALL,
)


def requires(source):
    tokens = [
        m.group() for m in TOKEN.finditer(source) if not m.group().startswith("--")
    ]
    for i, t in enumerate(tokens):
        if t != "require" or (i and tokens[i - 1] in (".", ":", "function")):
            continue
        if tokens[i + 1 : i + 2] != ["("]:
            continue
        level = 1
        for end in range(i + 2, len(tokens)):
            if tokens[end] == "(":
                level += 1
            if tokens[end] == ")":
                level -= 1
            if not level:
                yield "".join(tokens[i + 2 : end])
                break


def module(path):
    stem = re.sub(r"(?:\.(?:client|server))?\.luau?$", "", path)
    return posixpath.dirname(stem) if posixpath.basename(stem) == "init" else stem


def resolve(name, arg):
    if len(arg) > 2 and arg[0] in ("'", '"') and arg[-1] == arg[0]:
        value = arg[1:-1]
        if value.startswith(("./", "../")):
            return posixpath.normpath(posixpath.join(posixpath.dirname(name), value))
        if value.startswith("@self/"):
            return posixpath.normpath(posixpath.join(name, value[6:]))
        if value.startswith("@game/"):
            return value[6:]
    if re.fullmatch(r"(?:script|game)(?:\.\w+)+", arg):
        parts = arg.split(".")
        target = name if parts[0] == "script" else ""
        for part in parts[1:]:
            if part == "Parent":
                if not target:
                    return None
                target = posixpath.dirname(target)
            else:
                target = posixpath.join(target, part)
        return target
    return None


def cycles(edges):
    # Iterative DFS identifies back edges without depending on Python's recursion limit.
    seen = set()
    found = []
    for start in edges:
        if start in seen:
            continue
        stack = [(start, iter(edges[start]))]
        active = {start: 0}
        seen.add(start)
        while stack:
            name, children = stack[-1]
            child = next(children, None)
            if child is None:
                stack.pop()
                del active[name]
            elif child in active:
                found.append([n for n, _ in stack[active[child] :]] + [child])
            elif child not in seen:
                seen.add(child)
                active[child] = len(stack)
                stack.append((child, iter(edges[child])))
    return found


def scan(root):
    files = {}
    for path in sorted(root.rglob("*")):
        if (
            path.suffix not in (".lua", ".luau")
            or path.is_symlink()
            or not path.is_file()
        ):
            continue
        rel = path.relative_to(root)
        if any(p in (".git", "node_modules", "reports") for p in rel.parts):
            continue
        key = module(rel.as_posix())
        if key in files:
            raise ValueError(f"Ambiguous module: {files[key]} and {rel}")
        files[key] = rel.as_posix()
    if not files:
        raise ValueError("No .lua or .luau files found")
    edges = {file: [] for file in files.values()}
    missing = []
    for name, file in files.items():
        for arg in requires((root / file).read_text(encoding="utf-8-sig")):
            target = files.get(resolve(name, arg))
            if target is None:
                missing.append([file, arg])
            elif target not in edges[file]:
                edges[file].append(target)
    return {"edges": edges, "unresolved": missing, "cycles": cycles(edges)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--output", type=Path, default=Path("reports/index.html"))
    p.add_argument("--json", action="store_true")
    p.add_argument("--strict", action="store_true")
    args = p.parse_args()
    try:
        report = scan(args.root)
        raw = json.dumps(report, indent=2)
        if args.json:
            print(raw)
        else:
            template = Path(__file__).with_name("template.html").read_text()
            args.output.parent.mkdir(parents=True, exist_ok=True)
            if args.output.suffix.lower() != ".html":
                p.error("output must be .html")
            args.output.write_text(
                template.replace("/*DATA*/", raw.replace("<", "\\u003c")),
                encoding="utf8",
            )
            print(
                f"{len(report['edges'])} files · {len(report['cycles'])} cycles · {len(report['unresolved'])} unresolved · {args.output.resolve()}"
            )
        return int(args.strict and bool(report["cycles"] or report["unresolved"]))
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")


if __name__ == "__main__":
    raise SystemExit(main())
