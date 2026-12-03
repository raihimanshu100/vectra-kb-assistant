"""Load current KB articles into Pinecone. Run from backend/: python -m app.ingest"""
import hashlib
import logging
import re

import yaml

from app import config
from app.clients import embed, index


def load_chunks() -> list[dict]:
    chunks = []
    for path in sorted(config.KB_DIR.glob("*.md")):
        raw = path.read_text(encoding="utf-8")
        _, header, body = raw.split("---", 2)
        meta = yaml.safe_load(header)

        # Deprecated and unverified articles never reach the index.
        if meta["status"] != "current":
            print(f"SKIP {meta['doc_id']} (status: {meta['status']})")
            continue

        # Drop the H1, then cut only before "## " headings, so tables stay whole.
        body = re.sub(r"(?m)^# .*\n", "", body)
        sections = [s.strip() for s in re.split(r"(?m)^(?=## )", body) if s.strip()]

        for number, section in enumerate(sections):
            chunks.append({
                "id": f"{meta['doc_id']}#{number}",
                "metadata": {
                    "doc_id": meta["doc_id"],
                    "title": meta["title"],
                    "status": meta["status"],
                    "effective_date": str(meta["effective_date"]),
                    "content_hash": hashlib.sha256(raw.encode()).hexdigest(),
                    # The title gives a short section its context.
                    "text": f"{meta['title']}\n\n{section}",
                },
            })
    return chunks


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    chunks = load_chunks()
    vectors = embed([c["metadata"]["text"] for c in chunks])
    index.upsert(vectors=[{**c, "values": v} for c, v in zip(chunks, vectors)])

    # Remove leftovers, e.g. an article that has since been retired. Safe to re-run.
    new_ids = {c["id"] for c in chunks}
    old_ids = [getattr(i, "id", i) for page in index.list() for i in page]
    stale = [i for i in old_ids if i not in new_ids]
    if stale:
        index.delete(ids=stale)

    for c in chunks:
        print(f"{c['id']:10} {len(c['metadata']['text']):5} chars  {c['metadata']['title']}")
    print(f"Upserted {len(chunks)} chunks, removed {len(stale)} stale.")


if __name__ == "__main__":
    main()
