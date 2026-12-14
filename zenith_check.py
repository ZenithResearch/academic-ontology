"""Check the opt-in graph against the pinned Zenith module using RDFS closure."""

import json

from owlrl import DeductiveClosure, RDFS_Semantics
from rdflib import OWL, RDF, RDFS, Graph, Namespace, URIRef

from academic_ontology import CONTEXT, ROOT

AC = Namespace(CONTEXT["ac"])
ZN = Namespace("https://zenith-research.ca/ontology/terms/")
SCHEMA = Namespace(CONTEXT["@vocab"])


def graph(doc):
    return Graph().parse(data=json.dumps(doc), format="json-ld")


def check_extension(data, pins, vocab):
    folder = ROOT / "zenith"
    profile = json.loads((folder / "compatibility.json").read_bytes())
    extension = graph(json.loads((folder / profile["ontology"]).read_bytes()))
    header = URIRef(profile["profile"])
    module = profile["import"]["module"]
    iri = URIRef(pins[module][0])
    assert set(extension.subject_objects(OWL.imports)) == {(header, iri)}
    manifest = data[profile["import"]["manifest"]]
    assert manifest["version"] == profile["import"]["version"]
    assert pins[module][1] == next(
        f["sha256"] for f in manifest["files"] if f["path"] == "modules/core.jsonld"
    )
    core = graph(data[module])
    assert (None, OWL.versionIRI, iri) in core
    assert not list(core.objects(None, OWL.imports))
    for pred, kind in ((RDFS.subClassOf, OWL.Class), (RDFS.subPropertyOf, OWL.ObjectProperty)):
        for child, parent in extension.subject_objects(pred):
            assert (child, RDF.type, kind) in extension
            assert (parent, RDF.type, kind) in core
    for version in (1, 2):
        course = graph(json.loads((ROOT / f"examples/v{version}/course.jsonld").read_bytes()))
        portable = graph(vocab) + course
        studies = set(course.subjects(RDF.type, AC.Study))
        records = set(course.subjects(RDF.type, AC.EvidenceLink))
        assessors = set(course.subject_objects(AC.assessor))
        assert len(studies) == len(records) == len(assessors) == 2
        expected = {(s, RDF.type, ZN.Event) for s in studies}
        expected |= {(s, RDF.type, ZN.Artifact) for s in records}
        expected |= {(s, ZN.ATTRIBUTED_TO, o) for s, o in assessors}
        closure = DeductiveClosure(RDFS_Semantics)
        closure.expand(portable)
        assert all(t not in portable for t in expected)
        joined = portable + extension + core
        closure.expand(joined)
        # Only inspect facts about course nodes. Do not count vocabulary axioms as data.
        subjects = set(course.subjects(RDF.type, None))
        actual = {
            (s, p, o)
            for s, p, o in joined
            if s in subjects
            and (str(p).startswith(str(ZN)) or (p == RDF.type and str(o).startswith(str(ZN))))
        }
        assert actual == expected, (actual - expected, expected - actual)
        print(f"PASS release {version}: opt-in RDFS inferred exactly six Zenith facts")
    return profile
