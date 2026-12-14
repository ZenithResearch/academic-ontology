"""Optional source audit. Fetch only the public, pinned documents listed here."""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import sqlglot
from jsonschema import Draft202012Validator
from pyld import jsonld
from referencing import Registry, Resource

from academic_ontology import CONTEXT, ROOT, validate
from bridge import project
from zenith_check import check_extension

if not __debug__:
    raise SystemExit("Run without -O")
cache = Path(sys.argv[1])
cache.mkdir(exist_ok=True, parents=True)
pins = json.loads((ROOT / "pins.json").read_bytes())


def fetch(key):
    url, h = pins[key]
    p = cache / h
    raw = (
        p.read_bytes()
        if p.exists()
        else subprocess.check_output(
            ["curl", "--proto", "=https", "--max-time", "45", "--retry", "2", "-fsSL", url]
        )
    )
    assert hashlib.sha256(raw).hexdigest() == h, key
    if not p.exists():
        p.write_bytes(raw)
    return key, json.loads(raw)


with ThreadPoolExecutor(6) as pool:
    data = dict(pool.map(fetch, pins))
print("PASS verified SHA-256 for", len(data), "documents")


def ids(d):
    return {n["@id"]: n for n in d["@graph"]}


def values(x):
    return x if isinstance(x, list) else [x]


def targets(n, p):
    return {x["@id"] for x in values(n.get(p, []))}


def check(schema, value):
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(value)


registry = data["registry"]
current = {p["packageSha256"] for p in registry["current"]}
for row in registry["ontologies"]:
    sha = row["package"]["sha256"]
    assert sha == pins[sha[:5]][1]
    package = data[sha[:5]]
    assert package["version"] == row["version"]
    assert all(
        d["package"]["sha256"] in {p[1] for p in pins.values()} for d in package["dependencies"]
    )
    if sha in current:
        print("current", row["ontologyId"], row["version"], row["semanticAcceptance"])
assert pins["9cfb0"][1] in current
assert pins["active"][1] in {a["sha256"] for a in data["9cfb0"]["artifacts"]}
assert data["core-manifest"]["imports"] == []
assert data["dg-manifest"]["imports"][0]["manifest"]["sha256"] == pins["core-manifest"][1]
assert targets(data["dg-ontology.jsonld"]["@graph"][0], "owl:imports") == {
    pins["core-ontology.jsonld"][0]
}
for tag in ("core", "dg", "norm"):
    for f in data[tag + "-manifest"]["files"]:
        k = tag + "-" + Path(f["path"]).name
        if k in pins:
            assert pins[k][1] == f["sha256"]
norm = ids(data["norm-ontology.jsonld"])
imports = set(data["norm-ontology.jsonld"]["@graph"][0]["imports"])
assert len(imports) == 6
for u in imports:
    k = "norm-" + Path(u).name
    assert pins[k][0] == u
    module = data[k]
    assert set(module["@graph"][0].get("imports", [])) <= imports
    norm.update(ids(module))
for v, prev in (("0.5.0", "0.4.0"), ("0.4.0", "0.3.0"), ("0.3.0", None)):
    expected = {pins["legacy"][0]}
    if prev:
        expected.add("urn:booknook:ontology:release:" + prev)
    assert targets(data["bn" + v], "owl:imports") == expected
assert {"bn:Book", "bn:Edition", "bn:ReadingPass", "bn:Annotation"} <= ids(data["bn0.3.0"]).keys()
print("PASS DevGraph and Book Nook imports, six Normalized modules")
check(data["norm-domain.schema.json"], json.loads((ROOT / "domain.json").read_bytes()))
baselines = [ids(data[k]) for k in ("legacy", "active", "core-ontology.jsonld")] + [norm]
for t in ("zn:Person", "zn:Organization", "zn:Artifact", "zn:ExternalLink"):
    assert all(b[t]["@type"] == "owl:Class" for b in baselines)
    assert len({b[t]["comment"] for b in baselines}) == 1
    print("PASS same class description across four baselines", t)
assert all("zn:SUPPORTED_BY" in b for b in baselines[:-1]) and "zn:SUPPORTED_BY" not in norm
assert all("zn:Claim" not in b and "zn:Course" not in b for b in baselines)
print("PASS Normalized Domain shape and vocabulary gap checks")

evidence, core = data["norm-evidence.schema.json"], data["norm-core.schema.json"]
resolver = Registry().with_resources(
    [(s["$id"], Resource.from_contents(s)) for s in (core, evidence)]
)
rule = Draft202012Validator({"$ref": evidence["$id"] + "#/$defs/SourcedRelation"}, registry=resolver)
schema = ids(data["schema"])
vocab = json.loads((ROOT / "vocabulary.jsonld").read_bytes())
profile = check_extension(data, pins, vocab)
assert profile["comparisonOnly"] == ["legacy", "active", "core-ontology.jsonld"]
projections = {row["source"]: row["target"] for row in profile["candidateProjections"]}
assert projections == {
    "schema:Person": "zn:Person",
    "schema:EducationalOrganization": "zn:Organization",
    "schema:CreativeWork": "zn:Artifact",
}
local = ids(vocab)
assert len(jsonld.expand(vocab)) == len(local)


def ancestors(t):
    result = {t}
    for parent in targets(schema[t], "rdfs:subClassOf"):
        result |= ancestors(parent)
    return result


def lineage(t):
    return {"schema:Thing"} if t.startswith("ac:") else ancestors("schema:" + t)


seen = set()
for v in (1, 2):
    raw = (ROOT / f"examples/v{v}/course.jsonld").read_bytes()
    doc = json.loads(raw)
    check(json.loads((ROOT / "course.schema.json").read_bytes()), doc)
    _, _, nodes, _ = validate(raw)
    expanded = {n["@id"]: n for n in jsonld.expand(doc)}
    assert expanded.keys() == nodes.keys()
    relations = list(project(raw))
    assert len(relations) == 12
    for relation in relations:
        rule.validate(relation)
        src = relation["source"]
        assert src["artifact"]["sha256"] == hashlib.sha256(raw).hexdigest()
        _, graph, idx, key = src["pointer"].split("/")
        original = doc[graph][int(idx)]
        assert original["@id"] == relation["subject"]
        assert original[key]["@id"] == relation["object"]
        assert {"@id": relation["object"]} in expanded[relation["subject"]][relation["predicate"]]
    assert not rule.is_valid(dict(relations[0], source={"pointer": "Table 1"}))
    print("PASS", len(relations), "Normalized SourcedRelation shapes and original JSON pointers")
    mapped = {}
    for i, n in nodes.items():
        t = n["@type"]
        if t.startswith("ac:"):
            assert local[t]["@type"] == "rdfs:Class"
        else:
            assert schema["schema:" + t]["@type"] == "rdfs:Class"
        for p, val in n.items():
            if p.startswith("@"):
                continue
            if p.startswith("ac:"):
                assert local[p]["@type"] == "rdf:Property"
                seen.add(p)
                continue
            prop = schema["schema:" + p]
            assert prop["@type"] == "rdf:Property"
            assert lineage(t) & targets(prop, "schema:domainIncludes"), (t, p)
            assert CONTEXT["@vocab"] + p in expanded[i]
            for x in values(val):
                if isinstance(x, dict):
                    kinds = lineage(nodes[x["@id"]]["@type"])
                else:
                    kinds = ancestors(
                        "schema:" + ("Integer" if type(x) == int else "URL" if p == "url" else "Text")
                    )
                assert kinds & targets(prop, "schema:rangeIncludes"), (t, p, kinds)
            seen.add(p)
        if t in ("Person", "EducationalOrganization") or "exampleOfWork" in n:
            key = "schema:CreativeWork" if "exampleOfWork" in n else "schema:" + t
            assert key in lineage(t)
            mapped[i] = projections[key]
    assert len(mapped) == 4 and all(set(mapped.values()) <= b.keys() for b in baselines)
    print(
        "PASS release",
        v,
        "expanded",
        len(nodes),
        "nodes, checked domains/ranges and candidate type projection",
        mapped,
    )
assert {p for p in local if local[p]["@type"] == "rdf:Property"} <= seen
for f in ("public.sql", "private.sql"):
    assert all(
        isinstance(x, sqlglot.exp.Create) for x in sqlglot.parse((ROOT / f).read_text(), read="mysql")
    )
print("PASS MySQL dialect parse only")
