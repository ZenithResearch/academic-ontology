"""Candidate SourcedRelation projections. Run against a public course only."""

import hashlib
import json
import sys
from pathlib import Path

from academic_ontology import CONTEXT, validate


def project(raw):
    _, _, nodes, _ = validate(raw)
    digest = hashlib.sha256(raw).hexdigest()
    artifact = {
        "id": "urn:sha256:" + digest,
        "sha256": digest,
        "byteLength": len(raw),
        "mediaType": "application/ld+json",
    }
    for index, (i, n) in enumerate(nodes.items()):
        if n["@type"] not in ("ac:Study", "ac:EvidenceLink", "Claim"):
            continue
        for p, r in n.items():
            if isinstance(r, dict) and "@id" in r:
                predicate = CONTEXT["ac"] + p[3:] if p.startswith("ac:") else CONTEXT["@vocab"] + p
                yield {
                    "subject": i,
                    "predicate": predicate,
                    "object": r["@id"],
                    "source": {"artifact": artifact, "pointer": f"/@graph/{index}/{p}"},
                }


if __name__ == "__main__":
    print(json.dumps(list(project(Path(sys.argv[1]).read_bytes())), indent=2))
