from __future__ import annotations
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ava_core.mind.self_model import load_anchors

anchors = load_anchors()
print("COUNT", len(anchors))
for i, a in enumerate(anchors[:3]):
    print(f"A{i+1}", a[:120])


