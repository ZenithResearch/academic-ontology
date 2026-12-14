# Academic Ontology · Taxonomy and definitions

**What did someone do, what did they write about it, and what can we conclude?** Those three questions identify different things. A researcher counts objects. A paper reports the counts. A reader judges whether they support a claim. The three can have different authors, dates and identifiers.

This guide covers the [public course format](course.schema.json), [local vocabulary](vocabulary.jsonld) and [private learner records](private.sql). It ends with [proposed additions](#proposed-additions). The public importer accepts only the current profile.

## When is a study an event?

Only when **study** means the investigation that actually took place. An investigation can span months and contain many observations. Duration alone does not settle its classification. The deciding question is whether the record refers to something people did.

| Ordinary language | What the speaker means | Representation |
|---|---|---|
| “Memory is my field of study.” | A subject | Topic |
| “Study chapter three.” | An instruction | Reading assignment or learning activity |
| “I studied for an hour.” | A learner's activity in time | Learning session, proposed |
| “We designed a study but never ran it.” | A plan | Research plan, proposed |
| “We conducted the study twice.” | Two occurrences, potentially following one plan | Two conducted investigations if independently identified |
| “The study is on page 12.” | A written account of research | Work, edition and locator |
| “The study found agreement.” | A reported result | Outcome of an investigation |

The public label for `ac:Study` is **Conducted investigation**. The [Zenith extension](zenith/ontology.jsonld) places it under [zn:Event](https://zenith-research.ca/ontology/normalized/v0.1.0/modules/core.jsonld), which covers an identifiable happening or change. That inference applies only when the extension is loaded. The profile asserts no equivalence to [Schema.org Event](https://schema.org/Event). For provenance, [W3C PROV's Activity](https://www.w3.org/TR/prov-dm/#term-Activity) is a useful comparison for work unfolding over time.

The current importer requires a method, reporting edition and outcome. It therefore captures **reported** investigations. It cannot yet express an ongoing investigation with no result. A report may describe several investigations. Describing the same investigation in a second article does not create another occurrence. The current single reporting-edition field limits that case.

## How to read this taxonomy

A **class** identifies a kind of thing. A **relationship** connects two things. A **field** records a value. A **facet** lets us classify one thing in several ways. A lecture can be about memory, teach comparison and be required for a particular lesson. Only the first of those is its subject.

A module is **part of** a course and is a kind of learning resource. A research paper can **report** an investigation. A citation can **refer to** the paper without endorsing any of its claims.

In the tables, unprefixed code terms are [Schema.org](https://schema.org/) names in the public graph. The `ac:` prefix identifies this repository's vocabulary. The `zn:` prefix identifies Zenith terms. The definitions describe how this profile uses each term.

## 1. People and institutions

| Concept | Definition | Representation |
|---|---|---|
| Educational institution | Organization that provides the course. | `EducationalOrganization` linked from `Course` by `provider` |
| Person | Human participant who can hold several roles or author several works. | `Person` |
| Role | A person's function in a particular course, such as instructor. It confers no software permissions. | `Role` with `roleName`. The course points to the role through `ac:staff` and the role to the person through `ac:holder`. |
| Author | Person credited with creating a work or lecture. Teaching from a book does not confer authorship. | `author` |
| Assessor | Person who takes responsibility for a judgment about evidence. This role concerns the claim, distinct from marking a quiz. | `ac:assessor` on the assessment record |

## 2. Subjects and learning outcomes

| Concept | Definition | Representation |
|---|---|---|
| Term set | A named vocabulary maintained for a purpose, such as a subject index or a set of competencies. | `DefinedTermSet` |
| Term | A concept with its own identity and a label in a term set. | `DefinedTerm` with `inDefinedTermSet` |
| Classification axis | The question a term answers. | `ac:axis` is either `topic` or `objective`. |
| Topic | What a resource or course is about, such as repeatability. | A topic term reached through `about` on the course |
| Broader topic | Immediate, more general subject in the same set. Repeatability can sit under research methods. | `ac:broader` goes from narrower to broader. The current profile permits one parent and forbids cycles. |
| Learning objective | A capability the learner should demonstrate, such as comparing two counts and explaining one limitation. | An objective term reached through `teaches` or `assesses` |
| Domain | A publisher's stated area of responsibility and scope. It can refer to an entire term set. | Optional Zenith `zn:Domain` in [domain.json](domain.json), outside the course graph |

## 3. Curriculum and instruction

| Concept | Definition | Representation |
|---|---|---|
| Course | A reusable sequence of instruction with a provider, subjects and modules. An actual offering has separate identity. | `Course` |
| Learning resource | Material designed to help someone learn. | `LearningResource` with a `learningResourceType` |
| Module | An ordered subdivision of a course grouping lessons. | Kind `module` |
| Lesson | A unit that brings objectives, a reading list and instructional materials together. | Kind `lesson` |
| Lecture | Instructional content prepared for learners. The current format stores text and an author. A delivery at a particular time is a separate occurrence. | Kind `lecture` |
| Learning activity | An exercise or instruction describing what a learner should do. | Kind `activity` with `text` and `teaches` |
| Assessment | A prompt or instrument intended to evaluate an objective. The current format supports a quiz. A particular learner's answer is separate. | `Quiz` with `text` and `assesses` |
| Part and sequence | Containment tells us what belongs together. Position tells us in what order to encounter it. | `hasPart` for containment. One-based `position` orders modules and lessons within their parent. |

## 4. Works, editions and readings

| Concept | Definition | Representation |
|---|---|---|
| Work | An intellectual creation that can persist across publications. | A `CreativeWork`, `Book`, `ScholarlyArticle` or `WebPage` with an author and optional `identifier` |
| Book | A book-length work or its particular edition. | `Book` |
| Paper | A scholarly article that may report, review or argue for something. | `ScholarlyArticle` |
| Web page | A web publication or a particular version of one. | `WebPage` |
| Edition | A particular realization of a work against which a reader can cite a passage. | Same available types as a work, with `exampleOfWork`, a text `version`, `url`, URL provenance and optional `text` |
| Source | A resource used to ground a statement. Being a source depends on the use. | A claim or lesson uses `citation`. A conducted investigation points to its reporting edition via `ac:source`. |
| Reading list | An ordered collection of reading assignments for a lesson. | `ac:readings` links the lesson to an `ItemList` whose `itemListElement` links identify assignments. |
| Reading assignment | One use of an edition in one list. Assigning the same article in two lessons creates two uses. | `ListItem` with `item` pointing to the edition and `position` within the list |
| Priority | Whether the instructor requires this use of a reading. | `ac:priority` is `required` or `optional`. Citation order alone supplies neither. |
| Citation as assigned | The wording the instructor used to identify a reading. | `ac:asCited` |
| Locator | A specific place in the selected edition, such as a page, table or section. | `ac:locator` on an assignment or evidence assessment |
| URL provenance | Where the recorded primary link came from. A corrected link need not imply a change of edition. | `ac:urlSource` alongside `url` |

The [catalog adapter](catalog.py) also preserves external records such as datasets, software and theses. It records section links and citation order. These records do not automatically become assigned editions.

## 5. Research and evidence

| Concept | Definition | Representation |
|---|---|---|
| Research question | Something the researcher seeks to resolve. In this draft a public question must concern an existing claim. | `Question` with `text` and `about` |
| Claim | A specific factual assertion that others can examine. Recording it does not establish its truth. | `Claim` with `text` and `citation` |
| Method | A reusable description of how to investigate something. | `ac:Method` with `description`. A conducted investigation points to it via `ac:method`. |
| Conducted investigation | One identifiable inquiry actually undertaken using a method. | `ac:Study` |
| Outcome | What the reporting source says the investigation found. | `ac:outcome` as text |
| Replication attempt | A later investigation intended to test whether an earlier finding holds. The relation records intent independently of success. | `ac:replicates` points from the new investigation to the earlier one. |
| Evidence | A result, observation or other material considered in relation to a claim. This draft locates evidence through a reported outcome and a passage. | No standalone evidence class. Follow the investigation to its source and inspect the assessment's locator. |
| Evidence assessment | One person's documented judgment about how a particular investigation bears on a particular claim. Other people may disagree. | `ac:EvidenceLink` uses `ac:study` for the investigation and `ac:claim` for the proposition. The optional Zenith parent is `zn:Artifact`. |
| Stance | The direction of the assessor's judgment. | `ac:stance` is `supports`, `challenges` or `inconclusive`. |
| Limitation | A reason the inference may be weaker or narrower than it first appears. | `ac:limitation` on the assessment |
| Attribution | Who made the assessment. This alone cannot verify identity or grant authority. | The optional Zenith extension places `ac:assessor` under `zn:ATTRIBUTED_TO`. |

### A worked distinction

In the [sample course](examples/v2/course.jsonld) two observers both report 11 on tray A. One later reports 10 and the other 11 on tray B.

| Claim under review | What the counts warrant |
|---|---|
| “The observers agreed on A.” | The first pair supports this claim. The second pair concerns another tray. |
| “The observers always agree.” | The second pair challenges this broader claim. |
| “There were exactly 11 objects on A.” | Agreement alone is inconclusive. Both observers could have missed the same object. |

Only the first claim is encoded in the fixture. The other two show why stance belongs to a particular **assessment of a claim**. They also show why a second observation on a different tray might test generalization. Calling it a replication calls for specifying the finding the investigators intended to test.

## 6. Personal learning and research

These five record kinds live in a separate private database. Each has its own identity, course ID, original revision, target and payload. A record may refer to another private record. The [demonstration](learner.py) illustrates possible payloads. The public importer does not read or publish them.

| Record | Definition | Example |
|---|---|---|
| `annotation` | A reader's mark attached to a passage in an edition. | Quotation, section and reading pass |
| `progress` | A learner's record of advancement through a lesson or assignment. | Completed under the first edition, replacement requires review |
| `note` | Personal writing attached to a resource or lesson. | An alternative explanation for agreement |
| `question` | A learner's own inquiry, which may remain tentative. | “Did both readers miss the same dot?” |
| `evidence` | A private connection between a source passage and a line of inquiry. | A quotation linked to a private question and a public claim |

## 7. Publication and provenance

| Concept | Definition |
|---|---|
| Stable identity | `@id` identifies a thing across releases. `name` is its readable label and `@type` says what kind of thing it is. |
| Course release | One complete public graph for one course. The course's integer `version` orders its releases. |
| Snapshot digest | SHA-256 of the exact file bytes. It can detect changed bytes. It cannot verify who published them. |
| Node | A record of one identified thing in one snapshot. |
| Edge | A directed, named relationship between nodes in the same snapshot. |
| Sourced relation | A statement about a subject, predicate and object, plus an artifact reference and pointer to the original field. [The bridge](bridge.py) produces these for selected research links. A pointer verifies what the snapshot says. Checking the underlying evidence requires reading the cited source. |

## Proposed additions

These terms are for discussion. The public importer does not yet accept them as distinct record types.

| Area | Candidate definitions |
|---|---|
| Institution | **Department** groups an institution's teaching or research responsibilities. **Programme** organizes courses toward a larger educational goal. **Credential** records an awarded qualification. |
| Delivery | **Course offering** is a particular delivery of a course, comparable to [CourseInstance](https://schema.org/CourseInstance). **Enrollment** relates a learner to an offering. **Session** is one occurrence of instruction or independent learning. |
| Assessment | **Attempt** is one learner's response to an assessment. **Rubric** defines the evaluation criteria. **Feedback** records a response to the learner's work. |
| Research | **Research project** coordinates people and resources around an inquiry. **Research plan** describes intended work and can exist before anyone acts. **Hypothesis** is a tentative, testable answer. **Observation** is an individual finding. **Dataset** collects observations. **Analysis** is the work of interpreting them. |
| Argument | **Premise** is a statement used in reasoning. **Inference** connects premises to a conclusion. **Counterargument** contests a premise, inference or conclusion. These would let a reader engage with a proof or interpretation without inventing an empirical investigation. |
