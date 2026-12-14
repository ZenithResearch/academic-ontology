# Academic Ontology

**Design draft · 14 December 2026.** A Schema.org profile for teaching, reading and research. A course can assign a particular edition, cite a claim and record how different investigators evaluate the evidence. A learner can keep notes and questions linked to the original passages as the course changes.

[Read the taxonomy and definitions](TAXONOMY.md) · [Inspect a course](examples/v2/course.jsonld) · [Review the import contract](DESIGN.md)

[The optional Zenith extension](zenith/README.md) specializes Normalized Core 0.1.0. An investigation that took place qualifies as a Zenith Event. The event is the work performed. A paper can describe several such events. An authored evidence assessment is an Artifact. Identifying its assessor implies attribution. The [JSON-LD ontology](zenith/ontology.jsonld) encodes those relationships. The [compatibility record](zenith/compatibility.json) separates them from candidate mappings and schema checks.

Compare [the first release](examples/v1/course.jsonld) with [its revision](examples/v2/course.jsonld) or read the [source audit](MAPPINGS.md). The example course is fictional. Its passages are usable offline and the example.org links are placeholders.

### Try the update

Clone the repository and enter its directory.

```sh
git clone https://github.com/ZenithResearch/academic-ontology.git
cd academic-ontology
```

Use Python 3.11 or newer. The demo creates two databases in a temporary directory and removes them on exit. No server, app, account or external package is required.

```sh
python3 learner.py
python3 -m unittest -v
```

| After release 2 and an identical retry | Reader sees |
|---|---|
| Highlight on the first guide | Available on the historical edition |
| Completed lesson | Completion retained, changed assignment flagged |
| Lesson note and research question | Still linked after the lesson title changes |
| Evidence from table 1 | Original citation and URL preserved, new catalog URL available |

To inspect a persistent copy and generate a standalone reader, choose a fresh folder outside the clone.

```sh
out=$(mktemp -d)
python3 academic_ontology.py check examples/v1/course.jsonld
python3 academic_ontology.py import examples/v1/course.jsonld --db "$out/course.db"
python3 academic_ontology.py import examples/v2/course.jsonld --db "$out/course.db"
python3 academic_ontology.py import examples/v2/course.jsonld --db "$out/course.db"
python3 academic_ontology.py render examples/v2/course.jsonld > "$out/index.html"
python3 bridge.py examples/v2/course.jsonld > "$out/relations.json"
echo "$out"
```

Expected importer messages are `inserted`, `updated`, `unchanged`. Open the generated HTML directly. For static hosting, copy **only** the reviewed HTML and any separately licensed public material to a static directory. The renderer includes the lesson text and reading excerpts. It omits the research graph and all private state. The reference importer uses SQLite. The shared DDL targets MySQL 8 as well.

### Check another repository

```sh
python3 catalog.py "$HOME/Research/memory-and-meaning/resources"
```

This read-only adapter indexes the original metadata and checks ordered references in memory. It never follows external links. It cannot infer editions or release authority from a catalog.

### Reproduce the external checks

The optional audit uses curl and the Python packages in [requirements-audit.txt](requirements-audit.txt). Its first run downloads public documents to a separate cache and checks their hashes. Later runs can use the verified cache offline.

```sh
audit=$(mktemp -d)
python3 -m venv "$audit/env"
"$audit/env/bin/python" -m pip install -r requirements-audit.txt
"$audit/env/bin/python" verify.py "$audit/sources"
```

The pinned checks reproduce a snapshot. Refresh discovery separately before adopting a release. Book Nook integration remains a proposal. This draft has no Zenith registry admission or production privacy guarantees.
