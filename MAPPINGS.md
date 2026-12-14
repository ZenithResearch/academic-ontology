# Compatibility report · 14 December 2026

The profile uses Schema.org terms directly. Zenith and Book Nook are separate consumers with versioned contracts. The portable samples remain independent. [The optional extension](zenith/README.md) imports Zenith Normalized Core 0.1.0 and adds two subclass axioms and one subproperty axiom. It declares no OWL equivalence and makes no upstream changes. [pins.json](pins.json) lists the 29 public URLs and SHA-256 hashes used by [verify.py](verify.py).

## Schema.org 30.1

Checked both releases against the [versioned HTTPS vocabulary](https://schema.org/version/30.1/schemaorg-current-https.jsonld). PyLD expanded all 28 nodes per snapshot. The audit follows subclass links to compare the example properties with domainIncludes and rangeIncludes, and checks the local vocabulary separately. These are vocabulary and example checks. Schema.org guidance allows broader usage. No general inference engine or search engine acceptance is claimed.

| Direct reuse | Profile decision or gap |
|---|---|
| [Course](https://schema.org/Course), EducationalOrganization, Person, [Role](https://schema.org/Role), provider, author | ac:staff and ac:holder scope teaching roles independently of authorship. |
| [LearningResource](https://schema.org/LearningResource), learningResourceType, hasPart, position | Module, lesson, instructional lecture and activity are resource kinds. LearningResource and [Quiz](https://schema.org/Quiz) are marked pending in 30.1. |
| [DefinedTerm](https://schema.org/DefinedTerm), DefinedTermSet, [teaches](https://schema.org/teaches), [assesses](https://schema.org/assesses) | ac:axis separates subject and learning outcome. ac:broader provides a local tree. |
| [ScholarlyArticle](https://schema.org/ScholarlyArticle), Book, [exampleOfWork](https://schema.org/exampleOfWork), [citation](https://schema.org/citation) | Explicit work and edition IDs, source of URL and verbatim assignment citation. A citation alone supplies no stance. |
| ItemList, [ListItem](https://schema.org/ListItem), item, position | ac:readings connects lesson to list. ac:priority and ac:locator describe a use. |
| [Claim](https://schema.org/Claim), Question, about | ac:Method, ac:Study, ac:EvidenceLink and their properties preserve study design, outcome, direction, attribution, replication and limitations. |

## Which Zenith?

| Source checked | Observed scope |
|---|---|
| Published release manifests | Checked [Core 0.13.0](https://zenith-research.ca/ontology/v0.13.0/manifest.json) at 142f515675d4127736676c9e7a8b1bb158621eae and [DevGraph extension 0.1.0](https://zenith-research.ca/ontology/devgraph/v0.1.0/manifest.json) at 6789e9e754c00339db34801a9c4615fa9276a740. Both live manifests matched the SHA-256 pins. Core has no imports. The extension pins that Core manifest and OWL document. |
| [Plural discovery](https://zenith-research.ca/.well-known/zenith-ontologies) → [published index](https://zenith-research.ca/ontology/registry/v1/releases/04fb5df8cd65911cbb1dce8b9e3386239f0c820f5e5e6832cfb50ea6d90493af/index.json) | Current package hashes select Core **0.10.0**, Zendo Core 0.1.8, Zenith Shared 0.1.0 and Concierge 0.5.0. Each says semanticAcceptance = not-asserted. Zendo depends on Core 0.8.0 and Concierge. Concierge depends on Core 0.8.0. Shared defines Product. |
| [Singular discovery](https://zenith-research.ca/.well-known/zenith-ontology) | Separately reports 0.8.0. Using this endpoint alone would yield a different baseline. |
| [Normalized 0.1.0](https://zenith-research.ca/ontology/normalized/v0.1.0/README.md), [source](https://github.com/ZenithResearch/zenith-ontology-normalized/tree/4a5e54d744c0b1ed0e4dc5750ad98eb52dd11bc2) | New release line retaining the zn term namespace. Its root imports Core, Work, Directory, Request Management, Vocabulary and Messaging modules. Evidence is a schema package. Core 0.13.0 is comparison provenance. This line is absent from the published current list above. |
| [Book Nook 0.5.0 ontology](https://github.com/bananawalnut/booknook/blob/0649fa0f00fd790a24c10d94be805c3b286b1d70/ontology/v0.5.0/ontology.jsonld) | Imports Book Nook 0.4.0 and Zenith 0.6.0. Version 0.4.0 imports 0.3.0 and Zenith 0.6.0. Version 0.3.0 defines the reading classes and imports Zenith 0.6.0. |

## What the tests establish

- The inspected definitions of zn:Person, zn:Organization, zn:Artifact and zn:ExternalLink have identical descriptions in Core 0.6.0, 0.10.0, 0.13.0 and Normalized 0.1.0. The examples project one human to Person, one institution to Organization and two edition records to Artifact as captured outputs. A URI by itself is insufficient to establish an artifact. ExternalLink is a possible reference wrapper. These three projections are candidate type lookups only. The separate RDFS test verifies the Study, EvidenceLink and assessor axioms.
- [domain.json](domain.json) passes the [Normalized Domain schema](https://zenith-research.ca/ontology/normalized/v0.1.0/schemas/domain.schema.json). The Domain covers a publisher's scoped subject area. Its vocabularyRef points to the term set. It has no broader field. Keep topic hierarchies in the subject vocabulary. StatusSet and StatusValue concern status.
- [bridge.py](bridge.py) projects 12 relationships per fixture into [SourcedRelation](https://zenith-research.ca/ontology/normalized/v0.1.0/schemas/evidence.schema.json) records including nested [ArtifactRef](https://zenith-research.ca/ontology/normalized/v0.1.0/schemas/core.schema.json). Each pointer resolves to the original property in the exact hashed snapshot and matches its expanded triple. This proves what the course asserted. A paper's actual passage still needs the edition and locator. Textual judgments remain in the graph.
- None of those four baselines defines zn:Course or zn:Claim. The three inspected Core releases include zn:SUPPORTED_BY with a label. The Normalized modules omit it. Work containment and assignment have operational meanings. A lesson need not be a Task, an objective an AcceptanceCriterion, or a teaching role a Seat. No operational permissions follow.

**Independent Zenith alignment proposal.** Publish a separate, version-pinned outbound adapter with its own tests and loss report. Start with confirmed human → schema:Person and institution → schema:Organization. Emit schema:CreativeWork only for an authored artifact and schema:url only for a known public location. Preserve the original ID, type and provenance. Exclude private directory details, authority, credentials and operational state. Let each consumer pin one baseline. Any reverse import needs its own identity and permission review. This could ship independently of the Academic Ontology.

## Book Nook source review

Checked upstream main and the matching local checkout at [0649fa0](https://github.com/bananawalnut/booknook/tree/0649fa0f00fd790a24c10d94be805c3b286b1d70). Its [README](https://github.com/bananawalnut/booknook/blob/0649fa0f00fd790a24c10d94be805c3b286b1d70/README.md) identifies SDK 0.4.3 and app 2026112901 as previews. This review covered source and release records only.

| Implemented foundation | Needed for this workflow |
|---|---|
| [Rust model](https://github.com/bananawalnut/booknook/blob/0649fa0f00fd790a24c10d94be805c3b286b1d70/crates/core/src/model.rs) has Book, Edition, content-addressed assets, source evidence, reading passes, locations, blocks and annotations. The preview supports Margin and EPUB, PDF and legacy MOBI6. | Map work and edition IDs to local records. Add lesson and assignment context, research questions and private evidence links. Handle external material without pretending each URL supplies a readable asset. |
| [Import code](https://github.com/bananawalnut/booknook/blob/0649fa0f00fd790a24c10d94be805c3b286b1d70/crates/core/src/imports.rs) handles Goodreads and Kindle, source digests, provenance and locally edited fields. | Add a reviewed clone importer, publisher and fork handling, version history and change preview. No course importer surfaced in the inspected Rust and Swift sources. |
| [Reading ontology](https://github.com/bananawalnut/booknook/blob/0649fa0f00fd790a24c10d94be805c3b286b1d70/ontology/v0.3.0/ontology.jsonld) distinguishes reading progress and edition-specific content. The Rust models reject unknown fields. | Keep the prototype separate from portable archives. App sync, migration, consent, device testing and conflict handling remain open. |

## Read-only course check

At [Memory and Meaning 1d1df22](https://github.com/bananawalnut/memory-and-meaning/tree/1d1df22bec06cb3ad06744b22cc6262475c12589/resources), 212 unique catalog IDs and 160 lists expanded as JSON-LD. All 377 positions resolved to 198 resources. 64 resources recur across lists. The 14 outside lists remain discoverable as further reading. Week W56 resolves in order to ref-0001, ref-0010 and ref-0061.

The [authoring guide](https://github.com/bananawalnut/memory-and-meaning/blob/1d1df22bec06cb3ad06744b22cc6262475c12589/tools/README.md) defines first-citation order. It says nothing about required reading, prerequisites or completeness of the lesson map. Keep catalog IDs intact, including separate editions where already identified. Preserve alternate links as supplied and review file identity before anchoring. An instructor-maintained supplement could add stable course, lesson, work, edition and assignment IDs, a revision, optionality, locators and objectives. Section IDs and catalog IDs can seed matching suggestions. Reordering alone should never migrate annotations.

Run `python3 catalog.py "$HOME/Research/memory-and-meaning/resources" --plan` to print a metadata preview containing source digests, verbatim resource records and ordered references with section links. The adapter reads a constrained JSON shape. It does not check network availability, assign priority, import the full course or modify the app.
