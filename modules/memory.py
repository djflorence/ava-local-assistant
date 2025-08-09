from __future__ import annotations
from pathlib import Path
import logging
from typing import List, Dict, Any, Optional
import uuid
import chromadb

# --- Storage root (local, portable) ---
DB_DIR = Path("chroma_store")
DB_DIR.mkdir(exist_ok=True)

# New Chroma architecture (no legacy settings)
_client = chromadb.PersistentClient(path=str(DB_DIR))

def client() -> chromadb.PersistentClient:
    return _client

def list_collections(prefix: Optional[str] = None) -> List[str]:
    names = [c.name for c in _client.list_collections()]
    if prefix:
        names = [n for n in names if n.startswith(prefix)]
    return sorted(names)

def get_or_create_collection(name: str):
    try:
        return _client.get_or_create_collection(name=name)
    except Exception:
        # Some builds only expose get_collection/create_collection explicitly
        try:
            return _client.get_collection(name=name)
        except Exception:
            return _client.create_collection(name=name)

def delete_collection(name: str):
    try:
        _client.delete_collection(name)
    except Exception:
        # If not present, ignore
        pass

def clone_collection(src_name: str, dst_name: str, overwrite: bool = False, batch: int = 512):
    if src_name == dst_name:
        raise ValueError("Source and destination collections are the same.")

    # Ensure src exists
    try:
        src = _client.get_collection(src_name)
    except Exception as e:
        raise RuntimeError(f"Source collection '{src_name}' not found.") from e

    # Prepare destination
    existing = [c.name for c in _client.list_collections()]
    if dst_name in existing:
        if overwrite:
            delete_collection(dst_name)
        else:
            raise RuntimeError(f"Destination '{dst_name}' already exists. Use overwrite=True.")

    dst = get_or_create_collection(dst_name)

    # Pull all rows and copy (small datasets OK; if huge, chunk)
    data = src.get(include=["ids", "documents", "metadatas"])
    ids = data.get("ids", []) or []
    docs = data.get("documents", []) or []
    metas = data.get("metadatas", []) or []

    # Chroma returns nested lists sometimes; normalize
    if ids and isinstance(ids[0], list):
        ids = ids[0]; docs = docs[0]; metas = metas[0]

    for i in range(0, len(ids), batch):
        dst.add(
            ids=ids[i:i+batch],
            documents=docs[i:i+batch],
            metadatas=metas[i:i+batch],
        )
    return True

def rename_collection(src_name: str, dst_name: str, overwrite: bool = False):
    clone_collection(src_name, dst_name, overwrite=overwrite)
    delete_collection(src_name)
    return True

class Memory:
    """Thin wrapper used by the app; safe with new Chroma client."""
    def __init__(self, collection_name: str = "chat_memory_default"):
        self.collection_name = collection_name
        self.collection = get_or_create_collection(collection_name)
        # ensure memory log exists (for audit visibility)
        try:
            log_dir = Path("runtime/logs"); log_dir.mkdir(parents=True, exist_ok=True)
            mem_log = log_dir / "memory.log"
            if not mem_log.exists():
                mem_log.touch()
        except Exception:
            pass

    def add(self, role: str, content: str):
        self.collection.add(
            ids=[str(uuid.uuid4())],
            documents=[content],
            metadatas=[{"role": role}],
        )

    def retrieve(self, query: str, k: int = 5) -> List[str]:
        try:
            res = self.collection.query(
                query_texts=[query],
                n_results=max(1, int(k)),
                include=["documents", "metadatas", "distances"],
            )
            # Chroma returns list-of-lists
            docs = (res.get("documents") or [[]])[0]
            return [d for d in docs if isinstance(d, str)]
        except Exception:
            return []

    def clear(self):
        # Recreate fresh collection
        delete_collection(self.collection_name)
        self.collection = get_or_create_collection(self.collection_name)
