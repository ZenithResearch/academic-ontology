"""Keep the portable vocabulary, opt-in entailments and candidate mappings distinct."""

import json
import unittest

from academic_ontology import CONTEXT, ROOT

ZENITH = ROOT / "zenith"
PROFILE = json.loads((ZENITH / "compatibility.json").read_bytes())
DOCUMENT = json.loads((ZENITH / PROFILE["ontology"]).read_bytes())
PINS = json.loads((ZENITH / PROFILE["sourcePins"]).read_bytes())
VOCAB = json.loads((ROOT / "vocabulary.jsonld").read_bytes())
AXIOMS = {
    "ac:Study": ("rdfs:subClassOf", "zn:Event"),
    "ac:EvidenceLink": ("rdfs:subClassOf", "zn:Artifact"),
    "ac:assessor": ("rdfs:subPropertyOf", "zn:ATTRIBUTED_TO"),
}


class ZenithExtensionTests(unittest.TestCase):
    def test_opt_in_import(self):
        ctx = DOCUMENT["@context"]
        self.assertEqual(CONTEXT["ac"], ctx["ac"])
        self.assertEqual(VOCAB["@context"]["ac"], ctx["ac"])
        self.assertEqual(ctx["zn"], "https://zenith-research.ca/ontology/terms/")
        self.assertNotIn(ctx["zn"], json.dumps(VOCAB))
        header = DOCUMENT["@graph"][0]
        self.assertEqual(header["@type"], "owl:Ontology")
        self.assertEqual(header["@id"].replace("ac:", ctx["ac"]), PROFILE["profile"])
        pin = PROFILE["import"]["module"]
        self.assertEqual(header["owl:imports"], {"@id": PINS[pin][0]})
        self.assertEqual(
            PINS[pin][0], "https://zenith-research.ca/ontology/normalized/v0.1.0/modules/core.jsonld"
        )
        self.assertNotIn(pin, PROFILE["comparisonOnly"])

    def test_only_reviewed_axioms(self):
        terms = {n["@id"] for n in VOCAB["@graph"]}
        axioms = DOCUMENT["@graph"][1:]
        self.assertEqual(len(axioms), len(AXIOMS))
        self.assertEqual({n["@id"] for n in axioms}, set(AXIOMS))
        self.assertTrue(set(AXIOMS) <= terms)
        self.assertTrue(set(PROFILE["localOnly"]) <= terms - set(AXIOMS))
        for n in axioms:
            predicate, parent = AXIOMS[n["@id"]]
            self.assertEqual(set(n), {"@id", "@type", "rdfs:comment", predicate})
            self.assertEqual(n[predicate], {"@id": parent})
