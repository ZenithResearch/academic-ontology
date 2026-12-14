# How the Academic Ontology extends Zenith

Use [the portable vocabulary](../vocabulary.jsonld) with a course on its own. To interpret that course in Zenith, also load [the extension](ontology.jsonld) and the [Normalized Core 0.1.0 module](https://zenith-research.ca/ontology/normalized/v0.1.0/modules/core.jsonld) named by its single OWL import. This draft defines no upstream terms or equivalences. The official module supplies all three required parent terms. No work management, messaging or other application imports are needed.

| Academic term | Formal relationship | Zenith parent | Meaning |
|---|---|---|---|
| ac:Study | rdfs:subClassOf | zn:Event | The [investigation](../TAXONOMY.md#when-is-a-study-an-event) occurred. Its plan and report are distinct. |
| ac:EvidenceLink | rdfs:subClassOf | zn:Artifact | The authored judgment is an output, even if the result is inconclusive. |
| ac:assessor | rdfs:subPropertyOf | zn:ATTRIBUTED_TO | Responsibility for an assessment implies attribution, with no grant of authority. |

In [the example](../examples/v2/course.jsonld), the second study reports disagreement on tray B. The assessment of its bearing on tray A is inconclusive. Zenith receives an event, an artifact and an attribution from that part of the graph. The direction of the judgment, its limitations and the fact that this was a replication stay in the academic vocabulary. A generic attribution cannot establish that someone assessed a claim.

## Compatibility outside those three axioms

[compatibility.json](compatibility.json) records the import, comparison baselines, candidate projections, schema checks and selected local terms. Its keys refer to [the source pins](../pins.json). The schema prefix means https://schema.org/ and zn means https://zenith-research.ca/ontology/terms/.

- A confirmed human or institution can be projected to a Zenith Person or Organization. A captured edition can be an Artifact. These are review decisions. The ontology asserts no blanket rule for external Schema.org types.
- [bridge.py](../bridge.py) exports individual, sourced statements under the Normalized evidence schema, preserving the predicate and a pointer into the hashed input. [domain.json](../domain.json) is a separate publisher-scoped Domain example.
- Core 0.6.0, 0.10.0 and 0.13.0 are historical or consumer comparison targets. Their shared namespace does not imply identical semantics. The extension imports only the Normalized Core module. It does not assert compatibility with every software release or admission to Zenith's registry.

## Reproduction

Run the [audit](../README.md#reproduce-the-external-checks). The verifier matches the module to the pinned manifest and its version IRI. It loads that document from the hash-checked cache so an RDF library never needs to follow live imports. It compares RDFS closure with and without the extension on both fixtures. Each must yield exactly two Event types, two Artifact types and two ATTRIBUTED_TO statements about course nodes when enabled. The portable graph must entail none of those six. Additional Zenith assertions in the combined course data fail the check.

Pin a Git commit when consuming this draft. Its IRIs identify terms independently of the selected checkout. For an upstream change, review the actual class and property definitions, update the manifest and module hashes together, and rerun both the closure and evidence checks before adopting it.
