"""Demonstrate a private sidecar using only synthetic records. No app writes."""

import json
import tempfile
from pathlib import Path

from academic_ontology import ROOT, database, load, require

BASE = "https://example.org/fieldschool/"
COURSE = BASE + "course"


def seed(private):
    rows = [
        (
            "a",
            "guide1",
            "annotation",
            {"pass": "p1", "selector": "§1", "quote": "visible dots once"},
            None,
        ),
        (
            "b",
            "counts",
            "progress",
            {"completed": True, "assignment": BASE + "prep", "edition": BASE + "guide1"},
            None,
        ),
        ("c", "counts", "note", {"text": "Compare the result with the uncovered tray."}, None),
        ("d", "claim", "question", {"text": "Did the readers miss the same dot?"}, None),
        (
            "e",
            "paper1",
            "evidence",
            {
                "claim": BASE + "claim",
                "locator": "Table 1",
                "quote": "both observers recorded 11",
                "stance": "inconclusive",
                "url": BASE + "old-paper",
            },
            "d",
        ),
    ]
    with private:
        private.executemany(
            "INSERT INTO learner_record VALUES (?,?,?,?,?,?,?)",
            [(i, COURSE, 1, BASE + t, k, json.dumps(p), other) for i, t, k, p, other in rows],
        )


def review(public, private, course):
    # Resolve the original target before ever checking the current snapshot.
    rev = public.execute(
        "SELECT max(rev) FROM course_release WHERE course_id=?", (course,)
    ).fetchone()[0]

    def find(v, i):
        row = public.execute(
            "SELECT body FROM resource_node WHERE course_id=? AND rev=? AND node_id=?", (course, v, i)
        ).fetchone()
        return json.loads(row[0]) if row else None

    for kind, origin, i, body in private.execute(
        "SELECT kind,origin_rev,target_id,payload FROM learner_record WHERE course_id=? ORDER BY record_id",
        (course,),
    ):
        old, current, details = find(origin, i), find(rev, i), json.loads(body)
        status = "current"
        if not old:
            status = "missing origin"
        elif not current:
            status = "historical only"
        elif kind == "progress" and "assignment" in details:
            assignment = find(rev, details["assignment"])
            if not assignment or assignment["item"]["@id"] != details["edition"]:
                status = "review changed assignment"
        elif kind in ("annotation", "evidence") and (
            not details.get("quote") or current.get("text", "").count(details["quote"]) != 1
        ):
            status = "review anchor"
        yield kind, status


def records(db):
    return db.execute("SELECT * FROM learner_record ORDER BY record_id").fetchall()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        public = database(Path(tmp) / "library.db", "public.sql")
        private = database(Path(tmp) / "learner.db", "private.sql")
        for v in [1, 2, 2]:
            data = (ROOT / f"examples/v{v}/course.jsonld").read_bytes()
            print(f"release {v}", load(public, data))
            if v == 1:
                seed(private)
                before = records(private)
            require(records(private) == before, "personal records changed")
            for kind, status in review(public, private, COURSE):
                print(" ", kind, status)
        public.close()
        private.close()
