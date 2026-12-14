"""Read-only adapter for a catalog plus optional embedded Schema.org reading lists."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

from academic_ontology import require, unique


def document(path):
    require(
        path.is_file() and not path.is_symlink() and path.stat().st_size <= 16000000,
        "expected local JSON-LD file",
    )
    raw = path.read_bytes()
    doc = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    ctx = doc.get("@context")
    require(
        isinstance(ctx, dict) and ctx.get("@vocab") == "https://schema.org/",
        "unrecognized vocabulary",
    )
    require(isinstance(doc["@graph"], list), "expected graph")
    return hashlib.sha256(raw).hexdigest(), doc["@graph"]


def stage(directory):
    require(not directory.is_symlink(), "select a real resources directory")
    digest, graph = document(directory / "catalog.jsonld")
    resources, lists = {}, {}
    for n in graph:
        require(
            all(
                isinstance(n.get(k), str) and n[k].strip()
                for k in ("@id", "@type", "name", "genre", "url")
            ),
            "missing catalog metadata",
        )
        require(n["@id"] not in resources, "duplicate catalog ID")
        resources[n["@id"]] = n
    hashes = {"catalog.jsonld": digest}
    path = directory / "reading-lists.jsonld"
    if path.exists():
        hashes[path.name], graph = document(path)
        for group in graph:
            i = group["@id"]
            require(
                group["@type"] == "ItemList" and i and i not in lists, "expected unique section list"
            )
            by_position = {}
            for item in group["itemListElement"]:
                pos = item["position"]
                require(
                    item["@type"] == "ListItem" and type(pos) is int and pos not in by_position,
                    "expected unique integer position",
                )
                target = item["item"]["@id"]
                require(target in resources, f"unknown reference {target}")
                by_position[pos] = target
            require(sorted(by_position) == list(range(1, len(by_position) + 1)), "gap in list")
            lists[i] = {
                "name": group.get("name"),
                "url": group.get("url"),
                "references": [by_position[pos] for pos in sorted(by_position)],
            }
    return hashes, resources, lists


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("resources", type=Path)
    parser.add_argument("--plan", action="store_true", help="Print a local staging plan as JSON")
    args = parser.parse_args()
    digests, works, sections = stage(args.resources)
    if args.plan:
        json.dump(
            {
                "profile": "scholium.catalog-preview.v1",
                "files": digests,
                "resources": works,
                "sections": sections,
            },
            sys.stdout,
            indent=2,
            ensure_ascii=False,
        )
        sys.exit(0)
    counts = Counter(w for order in sections.values() for w in order["references"])
    print(digests)
    print(len(works), "catalog IDs", dict(Counter(n["@type"] for n in works.values())))
    if sections:
        print(
            len(sections),
            "lists",
            sum(counts.values()),
            "usages",
            len(counts),
            "distinct targets",
            len(set(works) - counts.keys()),
            "outside lists",
            sum(n > 1 for n in counts.values()),
            "repeated targets",
        )
    else:
        print("No lists staged. Reading order unknown.")
