import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from academic_ontology import ROOT, database, load, render
from learner import BASE, COURSE, records, review, seed

V1, V2 = [(ROOT / f"examples/v{v}/course.jsonld").read_bytes() for v in (1, 2)]


def change(raw, key, **fields):
    d = json.loads(raw)
    next(n for n in d["@graph"] if n["@id"] == BASE + key).update(fields)
    return json.dumps(d).encode()


class ImportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "public.db"
        self.db = database(self.path, "public.sql")
        self.private = database(Path(tmp.name) / "private.db", "private.sql")
        self.addCleanup(self.db.close)
        self.addCleanup(self.private.close)
        self.assertEqual(load(self.db, V1), "inserted")
        seed(self.private)

    def test_reimport_preserves_personal_records_and_history(self):
        before = records(self.private)
        self.assertEqual(len(before), 5)
        self.assertEqual(load(self.db, V2), "updated")
        self.assertEqual(load(self.db, V2), "unchanged")
        self.db.close()
        self.db = database(self.path, "public.sql")
        self.addCleanup(self.db.close)
        self.assertEqual(records(self.private), before)
        self.assertEqual(
            dict(review(self.db, self.private, COURSE)),
            {
                "annotation": "historical only",
                "progress": "review changed assignment",
                "note": "current",
                "question": "current",
                "evidence": "current",
            },
        )
        self.assertEqual(
            self.db.execute("SELECT source_bytes FROM course_release ORDER BY rev").fetchall(),
            [(V1,), (V2,)],
        )
        self.assertEqual(
            self.db.execute("""SELECT rev, target_id FROM resource_edge
             WHERE predicate='itemListElement' ORDER BY rev,ordinal""").fetchall(),
            [(1, BASE + "prep"), (1, BASE + "result"), (2, BASE + "result"), (2, BASE + "prep")],
        )
        urls = self.db.execute(
            "SELECT body FROM resource_node WHERE node_id=? ORDER BY rev", (BASE + "paper1",)
        )
        self.assertEqual(
            [json.loads(r[0])["url"] for r in urls], [BASE + "old-paper", BASE + "corrected-paper"]
        )
        self.assertFalse(self.db.execute("PRAGMA foreign_key_check").fetchall())
        self.assertNotIn("learner_record", "".join(self.db.iterdump()))
        self.assertNotIn("Did the readers", "".join(self.db.iterdump()))

    def test_stale_or_conflicting_release(self):
        load(self.db, V2)
        for bad in (V1, V2 + b" "):
            with self.assertRaises(ValueError):
                load(self.db, bad)

    def test_reused_edition_after_removal(self):
        load(self.db, V2)
        with self.assertRaisesRegex(ValueError, "new edition"):
            load(self.db, change(change(V1, "course", version=3), "guide1", text="different text"))

    def test_invalid_graph(self):
        for bad in (
            change(V2, "prep", position=1),
            change(V2, "trial", **{"ac:replicates": {"@id": BASE + "retry"}}),
            change(V2, "course", provider={"@id": BASE + "missing"}),
            change(V2, "lee", learnerNotes=[]),
            change(V2, "guide2", url="javascript:alert(1)"),
            change(V2, "result", item={"@id": BASE + "guide"}),
            V2.replace(b'"@graph":', b'"@graph": [], "@graph":'),
            V2.replace(b"@vocab", b"@base"),
        ):
            with self.subTest(data=bad[:20]), self.assertRaises(ValueError):
                load(self.db, bad)
        self.assertEqual(self.db.execute("SELECT max(rev) FROM course_release").fetchone(), (1,))

    def test_rollback_after_write(self):
        self.db.execute("""CREATE TRIGGER fail_insert BEFORE INSERT ON resource_edge
                         BEGIN SELECT RAISE(ABORT,'simulated failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            load(self.db, V2)
        for table in ("course_release", "resource_node", "resource_edge"):
            self.assertEqual(self.db.execute(f"SELECT DISTINCT rev FROM {table}").fetchall(), [(1,)])

    def test_independent_courses(self):
        second = V1.replace(b"fieldschool/course", b"fieldschool/other-course")
        self.assertEqual(load(self.db, second), "inserted")
        self.assertEqual(list(review(self.db, self.private, BASE + "other-course")), [])
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM resource_node").fetchone(), (56,))

    def test_static_reader(self):
        first = render(V1)
        self.assertLess(first.index("Counting guide"), first.index("Tray counts"))
        second = render(change(V2, "talk", text="<script>"))
        self.assertLess(second.index("Tray counts"), second.index("Counting guide"))
        self.assertIn("&lt;script&gt;", second)
        self.assertNotIn("<script>", second)

    def test_retargeting_assignment_to_unrelated_work(self):
        with self.assertRaisesRegex(ValueError, "new assignment ID"):
            load(self.db, change(V2, "prep", item={"@id": BASE + "paper1"}))

    def test_catalog_adapter(self):
        from catalog import stage

        ctx = {"@vocab": "https://schema.org/"}
        directory = self.path.parent
        items = [
            {
                "@id": BASE + x,
                "@type": "ScholarlyArticle",
                "name": x,
                "genre": "Paper",
                "url": BASE + "same-location",
            }
            for x in ("a", "b")
        ]
        (directory / "catalog.jsonld").write_text(json.dumps({"@context": ctx, "@graph": items}))
        target = directory / "reading-lists.jsonld"
        entries = [
            {"@type": "ListItem", "position": pos, "item": {"@id": BASE + i}}
            for pos, i in [(2, "a"), (1, "b"), (3, "a")]
        ]
        doc = {
            "@context": ctx,
            "@graph": [{"@type": "ItemList", "@id": BASE + "section", "itemListElement": entries}],
        }
        target.write_text(json.dumps(doc))
        _, resources, lists = stage(directory)
        self.assertEqual(len(resources), 2)
        self.assertEqual(lists[BASE + "section"]["references"], [BASE + "b", BASE + "a", BASE + "a"])
        entries[0]["item"]["@id"] = BASE + "missing"
        target.write_text(json.dumps(doc))
        with self.assertRaisesRegex(ValueError, "unknown reference"):
            stage(directory)


class TaxonomyTests(unittest.TestCase):
    def test_public_vocabulary_and_course_types_are_documented(self):
        guide = (ROOT / "TAXONOMY.md").read_text()
        vocab = json.loads((ROOT / "vocabulary.jsonld").read_bytes())
        schema = json.loads((ROOT / "course.schema.json").read_bytes())
        types = schema["properties"]["@graph"]["items"]["properties"]["@type"]["enum"]
        for node in vocab["@graph"]:
            self.assertTrue(node["rdfs:label"].strip())
            self.assertTrue(node["rdfs:comment"].strip())
        for term in set(types) | {node["@id"] for node in vocab["@graph"]}:
            with self.subTest(term=term):
                self.assertIn(f"`{term}`", guide)
