"""Lean kit: show only the lines of one function that matter (reads, totals, returns), not the whole file.
python3 fnlines.py FILE FUNCTION [PATTERN]   default PATTERN: db reads, sums, totals, returns. At most 25 lines."""
import ast
import signal
import pathlib
import re
import sys

signal.signal(signal.SIGPIPE, signal.SIG_DFL)
DEFAULT = r"db\.\w+\.|\$sum|\bsum\(|\+=|total|return |counting|counted|rejected|checked_status"


def main(path, name, pattern=DEFAULT):
    text = pathlib.Path(path if path.startswith("/") else "/app/backend/" + path).read_text()
    for node in ast.walk(ast.parse(text)):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            lines = text.splitlines()[node.lineno - 1:node.end_lineno]
            hits = [(node.lineno + i, line.strip()) for i, line in enumerate(lines) if re.search(pattern, line)]
            print(f"{name} lines {node.lineno}-{node.end_lineno} ({len(hits)} matching)")
            for no, line in hits[:25]:
                print(no, line[:170])
            return
    print("not found", name)


if __name__ == "__main__":
    main(*sys.argv[1:])
