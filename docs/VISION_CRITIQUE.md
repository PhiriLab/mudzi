# Vision Critique — Pan-African Mental Health Knowledge Translation and Implementation Intelligence Platform (Mudzi)

*Status: v1.1 — pre-architecture critique (Part I, July 2026) plus critique of the
expanded "intelligence platform" vision (Part II, July 2026)*

This document critiques the founding vision before any code was written, identifies missing
components, and proposes concrete improvements. The architecture ([ARCHITECTURE.md](ARCHITECTURE.md))
and roadmap ([ROADMAP.md](ROADMAP.md)) implement the improved version of the vision, not the
original one.

---

## 1. What the vision gets right

- **The problem is real and well-framed.** WHO mental health resources (mhGAP-IG, PM+,
  Self-Help Plus, Thinking Healthy, QualityRights) are high-quality, free, and dramatically
  under-implemented across Africa. Knowledge translation (KT) — not evidence generation —
  is the bottleneck. Building for the "last mile" of evidence is the right target.
- **Federation-first is correct.** Designing the source model to be multi-organisation from
  day one avoids a costly re-architecture when UNICEF, Africa CDC, or Ministry sources join.
- **Privacy defaults are right.** Aggregated, anonymised analytics by default with opt-in
  consent for research is the correct posture and matches both GDPR-class law and African
  frameworks (Malabo Convention, POPIA, Kenya DPA 2019, Nigeria NDPA 2023).
- **Attribution and evidence integrity as invariants** ("never alter scientific
  recommendations", "every output references its source") are the right non-negotiables —
  the architecture must *enforce* them mechanically, not merely state them.
- **The Impact Discovery Agent is the most original idea** — treating "negative space"
  (unaccessed resources, unserved regions, missing languages) as a first-class research
  output is genuinely novel in this domain.

## 2. Critical flaws in the vision as stated

### 2.1 "Minimal human intervention" is the wrong goal for clinical content
A fully autonomous pipeline that generates community health worker guides, clinical decision
aids, and dosage-adjacent content, then auto-publishes to WhatsApp and social media, is a
patient-safety incident waiting to happen. One hallucinated contraindication or mistranslated
dose in a CHW guide can cause real harm, and errors propagate faster than corrections on
messaging platforms.

**Fix:** reframe from *minimal human intervention* to *minimal human effort with mandatory
human sign-off at safety-critical gates*. The architecture defines four **autonomy tiers**:

| Tier | Content class | Human role |
|------|---------------|-----------|
| T0 — Autonomous | Discovery, cataloguing, metadata, update detection | None (post-hoc audit log) |
| T1 — Audited | Plain-language summaries, FAQs, social snippets *derived verbatim-adjacent from source* | Random-sample audit, automated fidelity checks |
| T2 — Gated | CHW guides, implementation guides, patient leaflets, all translations | Named reviewer sign-off before publication |
| T3 — Panel | Clinical decision aids, anything touching medication, suicide/self-harm content | Clinical editorial panel sign-off |

Automation drives cost per artifact toward zero; humans stay where liability and harm live.
Tiers can loosen per content-type as fidelity metrics accumulate evidence of safety.

### 2.2 Licensing is treated as a footnote; it is actually a gating constraint
Most WHO publications are **CC BY-NC-SA 3.0 IGO**. Adaptation and translation are permitted,
but with binding conditions: mandatory adaptation/translation disclaimers ("This translation
was not created by WHO; WHO is not responsible for its content"), no WHO logo, share-alike on
derivatives, and **non-commercial only** (which constrains future sustainability models).
Some WHO materials are *not* CC-licensed at all. Federated sources will have heterogeneous
licences.

**Fix:** a **licence compliance engine** in the ingestion layer: every source registry entry
carries a licence family; every derived artifact inherits licence obligations and the correct
disclaimers are injected mechanically at render time; resources with unknown/restrictive
licences are catalogued (link + metadata only) but never transformed.

### 2.3 Combinatorial explosion of outputs
20 output formats × 12 audiences × 6 languages ≈ **1,400+ artifacts per source resource**.
Pre-generating everything for hundreds of resources means enormous inference cost, an
unreviewable QA burden, and a long tail of stale artifacts nobody reads.

**Fix:** generate one canonical, structured, richly-cited **Knowledge Object (KO)** per
resource (the expensive, carefully reviewed step), then **render on demand** into formats.
Pre-generate only a small "core pack" (summary, FAQ, CHW guide, leaflet) per resource;
everything else is rendered from the KO when requested or when demand signals justify it.
This also makes corrections tractable: fix the KO once, re-render everywhere.

### 2.4 No crisis-safety pathway
The vision generates suicide-prevention and self-harm content for the public with no mention
of safe-messaging guidelines or crisis signposting.

**Fix:** a mandatory **safety layer**: all public-facing artifacts touching suicide,
self-harm, or abuse (a) follow WHO/IASP safe-reporting guidelines, (b) embed
country-localised helpline directories (maintained as data, not prose), and (c) are always
Tier 3. This is non-negotiable infrastructure, not content polish.

### 2.5 Cultural adaptation cannot be fully automated — and shouldn't be
"Culturally relevant" translation done entirely by models, with no Africans in the loop,
reproduces the extractive dynamic the platform exists to correct, and will produce subtle
conceptual errors (idioms of distress, stigma vocabulary, faith framings) that automated
metrics won't catch.

**Fix:** make the **in-country reviewer network a first-class system component** — a reviewer
workbench, per-language terminology glossaries and translation memories that reviewers
curate, named credit on artifacts, and a community advisory board in governance. The AI
drafts; the network validates and localises.

### 2.6 Evaluation circularity
The platform measuring its own impact with its own agents will flatter itself. "Which
resources are rarely accessed" is uninterpretable without denominators and baselines.

**Fix:** publish evaluation datasets and dashboard definitions openly; pre-register the
evaluation framework; partner with an independent academic group for periodic external
evaluation; distinguish *reach* metrics (defensible) from *implementation/outcome* claims
(require consented study designs).

### 2.7 No sustainability or cost model
"Sustainable" appears throughout, but nothing addresses who pays for inference, hosting,
WhatsApp Business API fees, or reviewer honoraria — and the NC licence closes off many
revenue routes.

**Fix:** design for **near-zero marginal cost**: static-site-first publishing, render-on-
demand, aggressive caching, small models for routine tasks, batch inference. Include a
funding workstream in the roadmap (grants: Wellcome, Grand Challenges Canada, NIHR global
health; institutional hosting by a university WHO Collaborating Centre). Track and publish
cost-per-artifact as a platform metric.

### 2.8 Auto-posting to social platforms is higher-risk than it looks
Platform ToS for automated posting, error amplification, no retraction protocol, and
engagement-optimisation pressure all cut against "autonomous social dissemination".

**Fix:** social content is *prepared* automatically but *published* through scheduled,
human-visible queues (Tier 1/2 by content class), with a **versioned correction and errata
protocol**: every artifact carries a version + permalink; corrections propagate to all
renderings; retraction notices are pushed to channels where an erroneous artifact appeared.

### 2.9 Regulatory edge: clinical decision aids
Interactive "clinical decision aids" can cross into software-as-a-medical-device territory
in some jurisdictions.

**Fix:** in early phases, decision aids are static, source-faithful reproductions of
WHO algorithms (e.g., mhGAP-IG decision trees) with explicit provenance — not novel
interactive logic. Legal review before anything adaptive ships.

### 2.10 Impact Discovery Agent has a cold-start problem
Its questions ("which resources are rarely accessed?", "which barriers recur in feedback?")
require months of usage data that won't exist at launch.

**Fix:** phase it. At launch it runs on *supply-side* signals that exist on day one
(corpus coverage by language/condition/audience vs. WHO burden-of-disease data — a
"coverage vs. burden" gap map). Demand-side intelligence activates once analytics
accumulate. This gives it real output from month one without pretending to insight it
cannot have.

## 3. Missing components (not in the vision at all)

1. **Review workbench + reviewer identity/credit system** (the human half of the pipeline).
2. **Licence compliance engine** (§2.2).
3. **Crisis-safety layer and localized helpline directory** (§2.4).
4. **Correction/errata/retraction protocol** with artifact versioning (§2.8).
5. **Fidelity QA harness**: automated checks that generated artifacts do not contradict
   their source (citation-grounding checks, claim-alignment scoring, numeric-value
   invariance tests, forbidden-content rules) run on every artifact before any gate.
6. **Terminology & translation memory layer** per language — consistency across artifacts
   is impossible without it.
7. **Provenance model** (W3C PROV-style): every artifact traceable to source resource,
   prompt/template version, model version, reviewer, and date. Required for trust,
   debugging, and research reproducibility.
8. **Model abstraction + evaluation**: no LLM vendor lock-in; per-task model routing
   (small models for routine transforms); regression evals so model upgrades don't silently
   change clinical content.
9. **Abuse/misinformation surface management**: comment/feedback channels will attract
   spam and harmful content; feedback intake needs moderation.
10. **Security plane**: authenticated researcher access implies accounts, roles, audit
    logs, and a data-access committee — none specified.
11. **Distribution channels beyond the web**: the vision says "offline" but not how.
    Concrete: PWA with offline caching, printable PDF packs, low-size downloads (<1 MB
    targets), and partner-mediated distribution (training institutions, CHW programmes).
    SMS/USSD/IVR are flagged as future work with real telco cost implications.
12. **Deletion/update semantics**: what happens when WHO supersedes or withdraws a
    document (e.g., mhGAP-IG v3 replacing v2)? Needs supersession chains and automatic
    "outdated" banners on derived artifacts.
13. **A name.** Resolved: **Mudzi** — Chichewa/Chinyanja for *village* — chosen by the
    founder from "it takes a whole village to raise a child" and the ubuntu concept
    (*umuntu ngumuntu ngabantu*). An African-language name avoids the Ubuntu-OS
    trademark collision while keeping the communal ethic at the centre of the identity.

## 4. Improvements to scope and sequencing

The single most important change: **prove the full pipeline narrow and deep before going
wide.** Phase 1 targets:

- **~12 flagship WHO resources** (mhGAP-IG 2.0, mhGAP-HIG, PM+ individual & group,
  Thinking Healthy, Self-Help Plus, Doing What Matters in Times of Stress, LIVE LIFE
  suicide prevention, QualityRights core modules, iSupport, EQUIP, Caregiver Skills
  Training) — chosen for licence clarity, implementation relevance, and audience spread.
- **2 languages** (English, French), **4 core formats**, **3 audiences**
  (CHWs, primary care, patients/carers).
- Full pipeline: discovery → KO synthesis → gated translation → static publication →
  analytics — with every invariant (attribution, licence, fidelity, safety) enforced.

Everything else in the vision survives, but as roadmap phases contingent on the pilot's
fidelity metrics and reviewer-network capacity, not as launch scope.

## 5. Verdict

The vision is fundable and buildable, but only after replacing "autonomous end-to-end" with
"autonomous where safe, gated where clinical", making licensing and safety mechanical
invariants, collapsing the output matrix into canonical Knowledge Objects with on-demand
rendering, and cutting Phase 1 scope to a provable pilot. The architecture that follows is
designed so that the *original* ambition (full format matrix, many languages, federation,
impact discovery) remains reachable without redesign — it is sequenced, not abandoned.

---

# Part II — Critique of the expanded vision (July 2026)

The founder restated and expanded the vision: Mudzi should be an **"intellectual
collaborator rather than a search engine"** — continuously asking *what are we missing,
what assumptions are we making, whose voices are absent, which populations are invisible,
which interventions are untested, what evidence would change our conclusions* — and it
should ingest the primary literature (PubMed, Cochrane Library, African Journals Online,
preprint servers) and produce **living reviews with methodological appraisal**, not only
knowledge translation of WHO guidance.

Part I's corrections all stand (autonomy tiers, licence engine, canonical KOs, safety
layer, reviewer network). This part critiques only what is *new*.

## 6. What the expansion gets right

- **The intellectual-collaborator framing is the platform's strongest identity.** A search
  engine over WHO PDFs already exists (IRIS). A system that maps the *negative space* of
  African mental-health evidence — and publishes the map — does not. This is the moat and
  the research contribution.
- **"What evidence would change our conclusions?" is exactly the right question.** It is
  value-of-information reasoning, and it converts a living review from a document into an
  instrument: each conclusion carries declared *update triggers* (e.g. "an adequately
  powered RCT of intervention X in population Y"), and discovery watches for them.
- **Explicit uncertainty and honest contradiction reporting** extend Part I's transparency
  invariants naturally; nothing in the existing architecture resists them.

## 7. New flaws introduced by the expansion

### 7.1 Appraising primary literature is a different — and riskier — capability than KT
Part I's pipeline transforms *already-synthesised, already-appraised* guidance (WHO
resolves the evidence questions; Mudzi translates the answers). Living reviews over
PubMed/AJOL/preprints put Mudzi in the evidence-adjudication business: risk-of-bias
assessment, effect-size comparison, certainty grading. Failure modes are new and worse:
hallucinated appraisals, double-counting the same trial via its preprint and journal
versions, treating unreviewed preprints as evidence, and miscounting multi-country studies.
**Fix:** a dedicated **Evidence Appraisal agent** whose *structured extraction* (PICO,
design, sample, effects) is T1-audited but whose *appraisal conclusions* (risk of bias,
GRADE-style certainty) are **T2 — signed by a named methodologist**. Automated GRADE
without a human methodologist is not credible and should never ship. Preprints are
first-class *records* but flagged `unreviewed` and excluded from conclusions by default;
a publication-watch job links them to their journal version (supersession chains from
Part I §3.12 reused). Study deduplication (DOI/PMID/trial-registry-ID linkage) is
mandatory before any counting.

### 7.2 The named sources are not uniformly usable — the vision assumes they are
- **Cochrane Library is not open access.** Abstracts and plain-language summaries are
  freely readable; full reviews are paywalled in most countries (free access in many
  African countries via HINARI/Research4Life is *read* access, not reuse rights).
  Cochrane content is therefore **catalogue-and-link only** under Part I's licence
  engine — cite it, point to it, never transform it.
- **PubMed** is a metadata/abstract index, not a full-text corpus; reusable full text is
  limited to the **PMC Open Access subset**, which carries per-article licences.
- **AJOL** aggregates hundreds of journals with heterogeneous licences; per-item licence
  resolution is required, exactly as the registry already does per-source.
The licence-compliance engine from Part I §2.2 already has the right shape; the fix is
scope-honesty: the vision must not promise synthesis over sources it may only cite.

### 7.3 Curiosity outputs are claims too — and can become authoritative noise
A published "evidence gap" or machine-generated hypothesis carries the platform's
authority. Three specific dangers:
1. **Absence-of-evidence errors.** "Our corpus contains nothing on X" is a statement
   about *the corpus*, not the world. Every gap statement must carry its denominator
   (what was searched, when, which sources) — the *missingness of the missingness map*
   must itself be reported.
2. **Volume without prioritisation is spam.** A generator can emit unlimited plausible
   research questions. Each candidate must be scored against a declared rubric —
   disease burden × evidence certainty × actionability × equity weight — and only the
   top slice published.
3. **False novelty.** "Untested intervention" claims must survive a check against trial
   registries (PACTR, ClinicalTrials.gov) before publication, or the platform will
   embarrass itself announcing gaps that are already funded studies.
**Fix:** gap statements and hypotheses flow through the same artifact machinery as
everything else: provenance, confidence, versioning, and a tier (T1 for mechanical
coverage gaps, T2 for research-priority memos and hypotheses). They land in a public,
versioned **Research Question Registry** where each entry shows its evidence, its
rubric scores, and its status (open / under study / answered / retired).

### 7.4 "Whose voices are absent?" requires metadata that sources do not carry
Population demographics, study country, author affiliation and funding are not reliable
Dublin Core fields; answering equity questions honestly requires a structured extraction
schema (population, setting, country, age group, funder, author region) with per-field
confidence — and the humility to report "unknown" as unknown. Equity analyses over
low-confidence extractions must say so on their face.

### 7.5 Hypothesis generation must be constrained to stay scientific
Machine-generated hypotheses are only useful if they are **falsifiable, PICO-structured,
grounded in cited observations, and labelled as machine-generated**. They are research
prompts, never clinical recommendations — a hard forbidden-content rule in the QA
harness, same class as "no new clinical recommendations" from Part I.

## 8. Missing components introduced by the expansion

1. **Evidence Appraisal agent** (§7.1) with structured study extraction + human-signed
   certainty grading.
2. **Study/claim data model**: `study`, `claim` (with citation locators — extends the KO
   claims model), `study_link` (preprint↔publication, trial-registry linkage).
3. **Inquiry Engine** (the curiosity mandate as a component, not a slogan): runs a
   standing question battery over the corpus, emits `evidence_gap` and
   `research_question` records with denominators, rubric scores, and provenance.
4. **Research Question Registry** as a public, versioned platform output.
5. **Update triggers on living-review conclusions** (the operational form of "what
   evidence would change our conclusions"), watched by Discovery.
6. **Trial-registry adapters** (PACTR, ClinicalTrials.gov) for novelty checks — read-only,
   catalogue-class.
7. **New source adapters**: PubMed E-utilities, PMC OA subset, AJOL, preprint servers —
   each entering through the existing registry with per-source licence policy.

## 9. Verdict on the expansion

The expansion is right in direction and additive in architecture: nothing in Part I's
design must be redesigned — agents are queue workers, sources are registry entries, and
curiosity outputs are artifacts under the same governance. But it must be **sequenced with
the same discipline as Part I**: the Inquiry Engine can ship a v0 on day one using
supply-side signals the catalog already holds (extending §2.10's cold-start fix), while
literature synthesis with appraisal is a later phase gated on a named methodologist, the
study data model, and deduplication — because a wrong gap map wastes a grant application,
but a wrong appraisal in a living review misleads everyone downstream of it.
