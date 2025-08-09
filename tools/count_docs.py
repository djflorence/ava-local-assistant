from __future__ import annotations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from modules import memory as mem_mod

def count(name: str) -> int:
    c = mem_mod.get_or_create_collection(name)
    data = c.get(include=["documents"]) or {}
    docs = data.get("documents") or []
    # Chroma may return nested list
    if docs and isinstance(docs[0], list):
        docs = docs[0]
    return len(docs)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("name", nargs="?", default="chat_memory_default")
    args = p.parse_args()
    n = count(args.name)
    print(f"COUNT {args.name} {n}")


