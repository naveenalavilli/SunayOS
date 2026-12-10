"""Rank explicitly selected local text files using loopback embeddings."""
import json
import math
import os
from pathlib import Path
from urllib.request import Request

from .local_http import loopback_opener

EXTENSIONS = {".txt", ".md", ".rst"}
MAX_FILES = 128
EXCERPT_BYTES = 4096


def documents(directory: Path):
    for folder, dirs, files in os.walk(directory, followlinks=False):
        dirs[:] = sorted(name for name in dirs if not name.startswith("."))
        for filename in sorted(files):
            path = Path(folder) / filename
            if filename.startswith(".") or path.suffix.lower() not in EXTENSIONS or path.is_symlink():
                continue
            if not path.is_file():
                continue
            try:
                with path.open("rb") as stream:
                    excerpt = stream.read(EXCERPT_BYTES).decode("utf-8", errors="replace")
            except OSError:
                continue
            relative = path.relative_to(directory)
            yield relative, f"{relative}\n{excerpt}"


def embeddings(endpoint, model, excerpts):
    open_local = loopback_opener(endpoint)
    request = Request(endpoint, data=json.dumps({"model": model, "input": excerpts}).encode(),
                      headers={"Content-Type": "application/json"}, method="POST")
    with open_local(request, timeout=60) as response:
        entries = json.load(response)["data"]
    entries.sort(key=lambda entry: entry["index"])
    if [entry["index"] for entry in entries] != list(range(len(excerpts))):
        raise ValueError("The embedding server returned an incomplete batch.")
    return [entry["embedding"] for entry in entries]


def cosine(left, right):
    if len(left) != len(right):
        raise ValueError("The embedding server returned inconsistent vector sizes.")
    norms = math.hypot(*left) * math.hypot(*right)
    if not norms or not math.isfinite(norms):
        return 0.0
    return math.fsum(a * b for a, b in zip(left, right)) / norms


def search(directory, query, endpoint, model, limit=10):
    from itertools import islice

    directory = Path(directory).expanduser().resolve(strict=True)
    if not directory.is_dir() or not query.strip():
        raise ValueError("Choose a folder and enter a search query.")
    candidates = list(islice(documents(directory), MAX_FILES))
    if not candidates:
        return []
    query_vector, = embeddings(endpoint, model, [query.strip()[:EXCERPT_BYTES]])
    scored = []
    for offset in range(0, len(candidates), 8):
        batch = candidates[offset:offset + 8]
        vectors = embeddings(endpoint, model, [excerpt for _, excerpt in batch])
        scored.extend((cosine(query_vector, vector), candidate[0])
                      for candidate, vector in zip(batch, vectors))
    return sorted(scored, key=lambda item: (-item[0], str(item[1])))[:limit]
