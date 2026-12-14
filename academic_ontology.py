"""Academic Ontology course snapshot reader. Python 3.11+, no runtime dependencies."""

import argparse
import hashlib
import html
import json
import re
import sqlite3
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
CONTEXT = {"@vocab": "https://schema.org/", "ac": "https://github.com/ZenithResearch/academic-ontology#"}
ID = r"(?:https://[A-Za-z0-9.-]+/|urn:[A-Za-z0-9-]+:)[A-Za-z0-9._~:/?#%+=&-]+"
# Shape -> fields. * denotes one or more distinct references, ? an optional field.
SHAPES = {
    "Course": {
        "version": "int",
        "provider": "EducationalOrganization",
        "ac:staff": "*Role",
        "hasPart": "*module",
        "about": "*topic",
    },
    "EducationalOrganization": {},
    "Person": {},
    "Role": {"roleName": "str", "ac:holder": "Person"},
    "DefinedTermSet": {},
    "DefinedTerm": {"inDefinedTermSet": "DefinedTermSet", "ac:broader": "?topic"},
    "module": {"position": "int", "hasPart": "*lesson"},
    "lesson": {
        "position": "int",
        "teaches": "*objective",
        "ac:readings": "ItemList",
        "hasPart": "*lecture|activity|Quiz",
        "citation": "*edition",
    },
    "lecture": {"text": "str", "author": "Person"},
    "activity": {"text": "str", "teaches": "*objective"},
    "Quiz": {"text": "str", "assesses": "*objective"},
    "ItemList": {"itemListElement": "*ListItem"},
    "ListItem": {
        "position": "int",
        "item": "edition",
        "ac:locator": "str",
        "ac:priority": "required|optional",
        "ac:asCited": "str",
    },
    "work": {"author": "Person", "identifier": "?str"},
    "edition": {
        "exampleOfWork": "work",
        "url": "url",
        "version": "str",
        "text": "?str",
        "ac:urlSource": "str",
    },
    "Claim": {"text": "str", "citation": "edition"},
    "Question": {"text": "str", "about": "Claim"},
    "ac:Method": {"description": "str"},
    "ac:Study": {
        "ac:method": "ac:Method",
        "ac:source": "edition",
        "ac:replicates": "?ac:Study",
        "ac:outcome": "str",
    },
    "ac:EvidenceLink": {
        "ac:study": "ac:Study",
        "ac:claim": "Claim",
        "ac:stance": "supports|challenges|inconclusive",
        "ac:locator": "str",
        "ac:limitation": "str",
        "ac:assessor": "Person",
    },
}


# Distinguish roles without declaring new global Schema.org classes.
def shape(n):
    t = n["@type"]
    if t == "LearningResource":
        return n["learningResourceType"]
    if t in ("Book", "ScholarlyArticle", "CreativeWork", "WebPage"):
        return "edition" if "exampleOfWork" in n else "work"
    if t == "DefinedTerm":
        return n["ac:axis"]
    return t


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    require(len(pairs) == len(obj), "duplicate JSON key")
    return obj


def valid_text(s):
    return isinstance(s, str) and s.strip() and "\x00" not in s and len(s.encode()) <= 60000


def refs(value):
    return [r["@id"] for r in (value if isinstance(value, list) else [value])]


def validate(raw):
    try:
        return _validate(raw)
    except (KeyError, TypeError, AttributeError, RecursionError) as error:
        raise ValueError(f"malformed graph or missing field {error}") from error


def _validate(raw):
    require(len(raw) <= 8_000_000, "snapshot too large")
    doc = json.loads(raw.decode("utf8"), object_pairs_hook=unique)
    require(
        isinstance(doc, dict)
        and set(doc) == {"@context", "@graph"}
        and doc["@context"] == CONTEXT
        and isinstance(doc["@graph"], list),
        "wrong profile",
    )
    nodes, links = {}, []
    for n in doc["@graph"]:
        require(isinstance(n, dict) and isinstance(n.get("@type"), str), "node expected")
        i = n.get("@id")
        require(
            isinstance(i, str)
            and len(i) <= 191
            and re.fullmatch(ID, i)
            and i not in nodes
            and valid_text(n.get("name")),
            f"bad or duplicate node {i}",
        )
        nodes[i] = n
    for i, n in nodes.items():
        t, extra = n["@type"], set()
        if t == "DefinedTerm":
            require(n.get("ac:axis") in ("topic", "objective"), "term axis")
            extra.add("ac:axis")
        elif t == "LearningResource":
            require(
                n.get("learningResourceType") in ("module", "lesson", "lecture", "activity"),
                "resource type",
            )
            extra.add("learningResourceType")
        else:
            require(
                t in SHAPES.keys() - {"module", "lesson", "lecture", "activity", "work", "edition"}
                or t in ("Book", "ScholarlyArticle", "CreativeWork", "WebPage"),
                f"unknown type {t}",
            )
        spec = SHAPES["DefinedTerm" if t == "DefinedTerm" else shape(n)]
        require(
            not set(n) - {"@id", "@type", "name"} - extra - spec.keys(), f"unexpected field on {i}"
        )
        for p, rule in spec.items():
            if rule.startswith("?") and p not in n:
                continue
            rule = rule.lstrip("?")
            v, err = n.get(p), f"{i} invalid {p}"
            if rule == "int":
                require(type(v) is int and 0 < v < 2**31, err)
            elif rule in ("url", "str"):
                require(valid_text(v), err)
                if rule == "url":
                    u = urlsplit(v)
                    require(
                        v.startswith("https://")
                        and u.hostname
                        and u.username is None
                        and not re.search(r"[\s\\\x00-\x1f]", v),
                        err,
                    )
                    _ = u.port
            elif p in ("ac:priority", "ac:stance"):
                require(v in rule.split("|"), err)
            else:
                many = rule.startswith("*")
                require(isinstance(v, list) == many and v, err)
                seen = set()
                for r in v if many else [v]:
                    require(
                        isinstance(r, dict) and set(r) == {"@id"} and isinstance(r["@id"], str), err
                    )
                    dest = r["@id"]
                    require(
                        dest in nodes
                        and dest not in seen
                        and shape(nodes[dest]) in rule.lstrip("*").split("|"),
                        err,
                    )
                    seen.add(dest)
                    order = (
                        nodes[dest].get("position") if p in ("hasPart", "itemListElement") else None
                    )
                    links.append((i, p, dest, order))
                if p == "itemListElement" or (p == "hasPart" and shape(n) in ("Course", "module")):
                    require(
                        sorted(nodes[d]["position"] for d in seen) == list(range(1, len(seen) + 1)),
                        err,
                    )
        if shape(n) == "lesson":
            items = nodes[n["ac:readings"]["@id"]]["itemListElement"]
            require(
                {nodes[x]["item"]["@id"] for x in refs(items)} <= set(refs(n["citation"])),
                "assigned edition missing from citations",
            )
        if "ac:broader" in n:
            require(
                shape(n) == "topic"
                and n["inDefinedTermSet"] == nodes[n["ac:broader"]["@id"]]["inDefinedTermSet"],
                "invalid facet hierarchy",
            )
    # A position belongs to one parent. Reuse a work through distinct assignments.
    owners = {}
    for parent, p, target, _ in links:
        if p in ("hasPart", "itemListElement", "ac:readings"):
            require(target not in owners, f"multiple parents for {target}")
            owners[target] = parent
    for i, n in nodes.items():
        if shape(n) in ("module", "lesson", "ItemList", "ListItem"):
            require(i in owners, f"unattached {i}")
    for predicate in ("ac:broader", "ac:replicates"):
        remaining = {i: d for i, p, d, _ in links if p == predicate}
        while remaining:
            i, path = next(iter(remaining)), set()
            while i in remaining:
                path.add(i)
                i = remaining.pop(i)
                require(i not in path, f"cycle in {predicate}")
    courses = [i for i, n in nodes.items() if shape(n) == "Course"]
    require(len(courses) == 1, "one course per snapshot")
    root = courses[0]
    return root, nodes[root]["version"], nodes, links


def load(db, raw):
    course, rev, nodes, links = validate(raw)
    digest = hashlib.sha256(raw).hexdigest()
    with db:
        db.execute("BEGIN IMMEDIATE")
        last = db.execute(
            "SELECT MAX(rev) FROM course_release WHERE course_id=?", (course,)
        ).fetchone()[0]
        if last is not None:
            require(rev >= last, "stale release")
            if rev == last:
                old = db.execute(
                    "SELECT sha256 FROM course_release WHERE course_id=? AND rev=?", (course, rev)
                ).fetchone()[0]
                require(old == digest, "conflicting bytes for published revision")
                return "unchanged"
            historical = {}
            for i, v, body in db.execute(
                "SELECT node_id,rev,body FROM resource_node WHERE course_id=?", (course,)
            ):
                historical.setdefault(v, {})[i] = json.loads(body)
            for previous in historical.values():
                for i, old in previous.items():
                    if i not in nodes:
                        continue
                    new = nodes[i]
                    if shape(old) == "ListItem":
                        a = previous[old["item"]["@id"]]["exampleOfWork"]
                        b = (
                            nodes[new["item"]["@id"]]["exampleOfWork"]
                            if shape(new) == "ListItem"
                            else None
                        )
                        require(a == b, "new work needs a new assignment ID")
                    require(
                        shape(old) == shape(new) and old["@type"] == new["@type"], f"ID reused {i}"
                    )
                    if shape(old) == "edition":
                        for key in ("exampleOfWork", "version", "text"):
                            require(old.get(key) == new.get(key), f"mint a new edition for {i}")
        db.execute("INSERT INTO course_release VALUES (?,?,?,?)", (course, rev, digest, raw))
        db.executemany(
            "INSERT INTO resource_node VALUES (?,?,?,?,?,?)",
            [
                (course, rev, i, shape(n), n["name"], json.dumps(n, ensure_ascii=False))
                for i, n in nodes.items()
            ],
        )
        db.executemany(
            "INSERT INTO resource_edge VALUES (?,?,?,?,?,?)", [(course, rev, *edge) for edge in links]
        )
    return "updated" if last else "inserted"


def database(path, name):
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
        db.executescript((ROOT / name).read_text())
    return db


def ordered(nodes, parent, key):
    return sorted((nodes[i] for i in refs(parent[key])), key=lambda n: n["position"])


def readings(nodes, lesson):
    return ordered(nodes, nodes[lesson["ac:readings"]["@id"]], "itemListElement")


def render(raw):
    course, _, nodes, _ = validate(raw)
    c = nodes[course]
    e = html.escape
    out = [
        '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>"
        + e(c["name"])
        + "</title><style>body{max-width:43rem;margin:5vh auto;padding:0 5%;background:#faf8f1;color:#243740;font:1.15rem/1.55 Georgia}h1,h2{line-height:1.15}h2{border-top:1px solid #ababa1;padding-top:1em}small,a{color:#176456}li{margin:.75em 0}small{font: .88rem system-ui}</style>",
        f"<small>{e(nodes[c['provider']['@id']]['name'])} · Release {c['version']}</small>",
        f"<h1>{e(c['name'])}</h1>",
    ]
    for m in ordered(nodes, c, "hasPart"):
        out.append(f"<h2>{m['position']}. {e(m['name'])}</h2>")
        for lesson in ordered(nodes, m, "hasPart"):
            out.append(f"<h3>{e(lesson['name'])}</h3>")
            for i in refs(lesson["teaches"]):
                out.append("<p>" + e(nodes[i]["name"]) + "</p>")
            out.append("<h4>Read in order</h4><ol>")
            for r in readings(nodes, lesson):
                edition = nodes[r["item"]["@id"]]
                out.append(
                    f'<li><a href="{e(edition["url"])}" rel="noreferrer">{e(r["ac:asCited"])}</a> · {e(r["ac:locator"])} <small>{e(r["ac:priority"])}</small>'
                )
                if "text" in edition:
                    out.append("<blockquote>" + e(edition["text"]) + "</blockquote>")
                out.append("</li>")
            out.append("</ol>")
            for i in sorted(
                refs(lesson["hasPart"]),
                key=lambda i: ({"lecture": 1, "activity": 2, "Quiz": 3}[shape(nodes[i])], i),
            ):
                n = nodes[i]
                out.append(f"<h4>{e(n['name'])}</h4><p>{e(n['text'])}</p>")
    return "\n".join(out + ["</html>"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("command", choices=["check", "import", "render"])
    p.add_argument("snapshot", type=Path)
    p.add_argument("--db", type=Path)
    args = p.parse_args()
    raw = args.snapshot.read_bytes()
    if args.command == "check":
        c, v, n, l = validate(raw)
        print(c, v, len(n), "nodes", len(l), "edges")
    elif args.command == "render":
        print(render(raw))
    else:
        if not args.db:
            p.error("import requires --db outside the clone")
        print(load(database(args.db, "public.sql"), raw))


if __name__ == "__main__":
    main()
