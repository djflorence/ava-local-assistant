from __future__ import annotations
import argparse
import time
from typing import List
from pathlib import Path
import sys

# Ensure project root on path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ava_core.mind.self_model import load_anchors
from modules import memory as mem_mod


def seed_into_collection(name: str, anchors: List[str]) -> int:
    coll = mem_mod.get_or_create_collection(name)
    added = 0
    now = time.time()
    for idx, a in enumerate(anchors):
        try:
            coll.add(
                ids=[f"anchor_{int(now)}_{idx}"],
                documents=[a],
                metadatas=[{"role": "anchor", "immutable": True, "tags": ["core_identity", "immutable"]}],
            )
            added += 1
        except Exception as e:
            print(f"WARN: failed to add anchor {idx}: {e}")
    return added


def main():
    parser = argparse.ArgumentParser(description="Seed self-model anchors into chat memory collections")
    parser.add_argument("--collections", nargs="*", help="Explicit collection names to seed; default seeds all chat_memory_* collections")
    args = parser.parse_args()

    anchors = load_anchors()
    if not anchors:
        print("No anchors found in self_model.yaml")
        return

    targets: List[str]
    if args.collections:
        targets = list(args.collections)
    else:
        cols = mem_mod.list_collections()
        targets = [n for n in cols if n.startswith("chat_memory_") or n == "chat_memory"]
        if not targets:
            # ensure default exists
            targets = ["chat_memory_default"]

    total = 0
    for name in targets:
        added = seed_into_collection(name, anchors)
        total += added
        print(f"Seeded {added} anchors into {name}")

    print(f"Done. Total anchors added: {total}")


if __name__ == "__main__":
    main()


