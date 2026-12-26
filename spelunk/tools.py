"""Read-only tools over one source tree (by default the installed sentry_sdk package)."""
import importlib.util
import os
import re
from pathlib import Path


def default_root():
    env = os.environ.get("SPELUNK_ROOT")
    if env:
        return Path(env).resolve()
    spec = importlib.util.find_spec("sentry_sdk")
    return Path(spec.origin).resolve().parent


class ToolError(Exception):
    pass


class SourceTools:
    def __init__(self, root, profile):
        self.root = Path(root).resolve()
        self.p = profile

    # helpers
    def _resolve(self, rel):
        rel = (rel or ".").strip().lstrip("/\\")
        path = (self.root / rel).resolve()
        if path != self.root and self.root not in path.parents:
            raise ToolError(f"path outside the source tree: {rel}")
        if not path.exists():
            raise ToolError(f"no such path: {rel}")
        return path

    def _rel(self, path):
        return path.relative_to(self.root).as_posix() or "."

    def _py_files(self, base):
        if base.is_file():
            yield base
            return
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for name in sorted(filenames):
                if name.endswith(".py"):
                    yield Path(dirpath) / name

    # tools
    def list_dir(self, path="."):
        base = self._resolve(path)
        if not base.is_dir():
            raise ToolError(f"not a directory: {path}")
        out = []
        for child in sorted(base.iterdir()):
            if child.name == "__pycache__":
                continue
            if child.is_dir():
                out.append(f"{self._rel(child)}/")
            elif child.suffix == ".py":
                n = sum(1 for _ in child.open(encoding="utf-8", errors="replace"))
                out.append(f"{self._rel(child)}  ({n} lines)")
        return "\n".join(out) or "(empty)"

    def grep(self, pattern, path="."):
        try:
            rx = re.compile(pattern)
        except re.error as e:
            raise ToolError(f"bad regex: {e}")
        base = self._resolve(path)
        hits, files = [], set()
        for f in self._py_files(base):
            for i, line in enumerate(f.open(encoding="utf-8", errors="replace"), 1):
                if rx.search(line):
                    files.add(f)
                    hits.append(f"{self._rel(f)}:{i}: {line.rstrip()[: self.p.grep_line_chars]}")
        total = len(hits)
        if total == 0:
            return "no matches"
        shown = hits[: self.p.grep_max_matches]
        tail = ""
        if total > len(shown):
            tail = (f"\n[{total - len(shown)} more matches in {len(files)} files not shown;"
                    " narrow the pattern or the path]")
        return "\n".join(shown) + tail

    def read_file(self, path, start_line=None, end_line=None):
        f = self._resolve(path)
        if not f.is_file():
            raise ToolError(f"not a file: {path}")
        lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        n = len(lines)
        if self.p.read_whole_file:
            lo, hi = 1, n
        else:
            lo = max(1, int(start_line or 1))
            hi = min(n, int(end_line or lo + self.p.read_max_lines - 1))
            hi = min(hi, lo + self.p.read_max_lines - 1)
        body = "\n".join(f"{i}: {lines[i - 1]}" for i in range(lo, hi + 1))
        note = f"[{self._rel(f)} lines {lo}-{hi} of {n}]"
        return note + "\n" + body

    def call(self, name, args):
        fn = {"list_dir": self.list_dir, "grep": self.grep, "read_file": self.read_file}.get(name)
        if fn is None:
            raise ToolError(f"unknown tool: {name}")
        return fn(**args)


def tool_specs(profile):
    read_desc = ("Read a Python file from the source tree. Returns the file with line numbers."
                 if profile.read_whole_file else
                 f"Read part of a Python file with line numbers. At most {profile.read_max_lines} lines per call;"
                 " pass start_line and end_line (use grep first to find where to look).")
    read_params = {"path": {"type": "string", "description": "File path relative to the source root"}}
    if not profile.read_whole_file:
        read_params["start_line"] = {"type": "integer"}
        read_params["end_line"] = {"type": "integer"}
    return [
        {"type": "function", "function": {
            "name": "list_dir",
            "description": "List subdirectories and Python files (with line counts) under a directory of the source tree.",
            "parameters": {"type": "object", "properties": {
                "path": {"type": "string", "description": "Directory relative to the source root, '.' for the root"}},
                "required": ["path"]}}},
        {"type": "function", "function": {
            "name": "grep",
            "description": "Search Python files with a regular expression. Returns path:line: text for each match.",
            "parameters": {"type": "object", "properties": {
                "pattern": {"type": "string", "description": "Python regular expression"},
                "path": {"type": "string", "description": "File or directory to search, '.' for everything"}},
                "required": ["pattern"]}}},
        {"type": "function", "function": {
            "name": "read_file", "description": read_desc,
            "parameters": {"type": "object", "properties": read_params, "required": ["path"]}}},
    ]
