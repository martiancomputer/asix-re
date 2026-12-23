"""Summarize instruction references from TracePaths.java output."""
import re
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text()
owner = None
callers = []
for line in text.splitlines():
    if line.startswith("FUNCTION "):
        owner = line.split()[1]
    match = re.fullmatch(r"CALL (CODE:[0-9a-f]+) -> CODE:002531", line)
    if match:
        callers.append((owner, match[1]))
print("# Instruction-reference callers of selector helper")
print()
for owner, site in callers:
    print(f"- {owner}, call at {site}")
print()
print("Scope: direct calls discovered by the reset-rooted traversal.")
print("Indirect calls, unresolved jump tables and interrupt-only paths remain open.")
