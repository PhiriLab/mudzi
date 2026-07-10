# Mudzi System Architecture

*v1.1 — implements the corrected vision per [VISION_CRITIQUE.md](VISION_CRITIQUE.md),
including the epistemic layer from the expanded vision (critique Part II)*

## 1. Design principles

1. **Evidence integrity is enforced, not promised.** Every artifact is generated from a
   canonical Knowledge Object with mechanical citation checks; publication is impossible
   without provenance, licence disclaimers, and (where required) reviewer sign-off.
2. **Autonomy tiers (T0–T3).** Automation everywhere it is safe; named humans at the gates
   where harm lives. See critique §2.1.
3. **Canonical Knowledge Object, render on demand.** One expensive, reviewed synthesis per
   source resource; cheap deterministic-ish renderings into formats/channels.
4. **Low-bandwidth first.** Static publication, tiny pages, offline-capable PWA, printable
   packs. The website must be usable on a 2G connection and a $50 Android phone.
5. **Boring, replaceable infrastructure.** Postgres + object storage + a job queue + static
   site. Every AI model behind an interface. No component a small team can't operate.
6. **Everything auditable.** Append-only event log for agent actions; W3C-PROV-style
   provenance on artifacts; open dashboards.

## 2. System overview

```
                        ┌─────────────────────────────────────────────┐
                        │                GOVERNANCE PLANE              │
                        │  policies-as-code · audit log · dashboards   │
                        └──────────────────────┬──────────────────────┘
                                               │ constrains all agents
 ┌───────────┐   ┌────────────┐   ┌────────────▼───┐   ┌─────────────┐   ┌──────────────┐
 │  SOURCES  │──▶│ DISCOVERY  │──▶│   SYNTHESIS    │──▶│ TRANSLATION │──▶│ PUBLICATION  │
 │ WHO IRIS  │   │ agent (T0) │   │  agent (T1/2)  │   │ agent (T2)  │   │ agent (T0/1) │
 │ UNICEF …  │   │ harvest,   │   │ Knowledge      │   │ renderings, │   │ static site, │
 └───────────┘   │ catalogue, │   │ Objects, living│   │ languages,  │   │ downloads,   │
                 │ licence,   │   │ syntheses      │   │ audiences   │   │ channel      │
                 │ updates    │   └───────┬────────┘   └──────┬──────┘   │ queues       │
                 └────────────┘           │                   │          └──────┬───────┘
                                  ┌───────▼───────────────────▼──────┐          │
                                  │        REVIEW WORKBENCH          │          │
                                  │ human gates T2/T3 · glossaries · │          │
                                  │ reviewer credit · fidelity QA    │          │
                                  └──────────────────────────────────┘          │
                 ┌────────────┐          ┌──────────────┐                       │
                 │  IMPACT    │◀─────────│  EVALUATION  │◀──────────────────────┘
                 │ DISCOVERY  │          │ agent (T0)   │   privacy-preserving analytics
                 │ agent (T1) │          └──────────────┘
                 └────────────┘
```

Agents are **stateless workers consuming typed jobs from a queue**; all state lives in the
data layer. Adding a new specialist agent = adding a new worker + job type; no redesign.

## 3. Data layer

### 3.1 Stores
- **Postgres** — system of record (catalog, KOs, artifacts, reviews, events, analytics
  aggregates). `pgvector` extension for embeddings (RAG over the corpus). Phase 0 uses
  SQLite with the same schema shape to stay dependency-free.
- **Object storage** (S3-compatible) — source PDFs, rendered artifacts (PDF/PPTX/PNG).
- **Static site output** — the public face; generated, versioned, CDN-served.

### 3.2 Core entities (database design)
```
source            (id, name, org, type, base_url, harvest_protocol, licence_family,
                   trust_status, autonomy_policy, added_at)
resource          (id, source_id, native_id, title, url, languages[], date_issued,
                   subjects[], licence, checksum, first_seen, last_seen, status
                   [active|superseded|withdrawn], superseded_by)
knowledge_object  (id, resource_id, version, status[draft|in_review|approved|retired],
                   structure jsonb  -- sections, claims, each claim with citation locator
                   , created_by_model, approved_by, approved_at)
artifact          (id, ko_id, ko_version, format, language, audience, tier,
                   status[draft|qa_failed|in_review|approved|published|retracted],
                   content_ref, disclaimers[], rendered_at, published_url, version)
review            (id, subject_type, subject_id, reviewer_id, decision, notes, at)
reviewer          (id, name, credentials, languages[], countries[], roles[])
glossary_entry    (language, term, approved_translation, notes, reviewer_id)
event             (id, at, agent, job_type, subject, payload jsonb)   -- append-only audit
analytics_daily   (date, country, language, artifact_id, views, downloads)  -- aggregates only
helpline          (country, org, phone, hours, scope, verified_at)

-- Epistemic layer (critique Part II §8); lands with the phases that need it
study             (id, resource_id, design, pico jsonb, countries[], population jsonb,
                   sample_size, review_status[peer-reviewed|preprint], extraction_confidence)
study_link        (study_id, linked_study_id, kind[preprint-of|registry-entry|duplicate])
claim             (id, ko_id|review_id, text, citation_locators[], certainty
                   [grade: high|moderate|low|very-low], certainty_signed_by,
                   update_triggers jsonb)  -- "what evidence would change this conclusion"
evidence_gap      (id, kind[language|condition|population|geography|intervention|licence],
                   statement, denominator jsonb  -- what was searched, when, which sources
                   , evidence jsonb, rubric_scores jsonb, status, version)
research_question (id, gap_id, pico jsonb, rationale, novelty_checked_against[],
                   status[open|under-study|answered|retired], tier, version)
```
Claims inside a KO carry **citation locators** (source resource + page/section), which is
what makes mechanical fidelity checking possible. Gap and question records carry a
**denominator** — an "absence of evidence in our corpus" claim is meaningless without
stating what the corpus covered at the time.

## 4. Agent framework

- **Contract:** every agent implements `run(job) -> [events, outputs]`, is idempotent
  (safe to retry), declares its autonomy tier per job type, and writes to the audit log.
- **Scheduling:** cron-triggered workflows (GitHub Actions in Phase 0/1; a proper scheduler
  e.g. Temporal/celery-beat when volume justifies it). Discovery daily; synthesis on new/
  changed resources; evaluation nightly; impact discovery weekly.
- **Model access:** a single `ModelRouter` interface (task → model, with per-task eval
  suites and pinned versions). Routine transforms use small/cheap models; KO synthesis uses
  frontier models. Model/prompt versions are recorded in provenance.
- **Fidelity QA harness** (runs before any human gate): citation-grounding check (every
  claim must ground in its cited span), numeric invariance (no number may differ from
  source), forbidden-content rules (no new clinical recommendations, no WHO logo, correct
  disclaimers present), safe-messaging rules for suicide/self-harm content, readability
  targets per audience.

### 4.1 The eight agents
| Agent | Tier(s) | Job types |
|---|---|---|
| Evidence Discovery | T0 | harvest source (OAI-PMH/RSS/sitemap/E-utilities), classify mental-health relevance, licence-tag, detect updates/supersessions, watch claim update-triggers |
| Evidence Appraisal | T1 extraction / T2 certainty | structured study extraction (PICO, design, sample, effects), dedup/linkage (preprint↔journal↔registry); certainty grading drafted by machine, **signed by a named methodologist** |
| Evidence Synthesis | T1 draft / T2 approve | build/refresh Knowledge Object, cross-resource living synthesis, contradiction flags |
| Knowledge Translation | T2 (T1 for social snippets) | render KO → format × language × audience; apply glossary/translation memory |
| Publication & Dissemination | T0 site build / T1 channels | build static site, produce download packs, queue channel content (WhatsApp/social) with human-visible scheduling |
| Evaluation | T0 | aggregate privacy-preserving analytics, dashboards, periodic impact reports |
| Impact Discovery | T1 | Phase 1: supply-side coverage-vs-burden gap maps; later: demand-side gap hypotheses from usage signals |
| Inquiry Engine | T0 corpus scans / T1 gap reports / T2 hypotheses | run the standing question battery over the corpus ("what is missing, whose voices are absent, which interventions untested"); emit evidence_gap + research_question records with denominators and rubric scores; novelty-check against trial registries; maintain the public Research Question Registry |

The **Inquiry Engine** is the "intellectual collaborator" mandate as a component. It is
distinct from Impact Discovery: Impact Discovery reasons over *usage* (what people access
and lack); the Inquiry Engine reasons over *the evidence base itself* (what science exists,
what it assumes, and what it has not asked). Both publish through the same artifact
machinery — a gap statement is a claim like any other, with provenance, confidence,
versioning, and a tier. Machine-generated hypotheses are always PICO-structured,
falsifiable, labelled machine-generated, and are never clinical recommendations
(forbidden-content rule in the QA harness).

## 5. Public platform

- **Static-first site** (Astro/Eleventy class) — resource library, per-KO pages, artifact
  downloads, dashboards. Pages budgeted < 100 KB critical path; PWA offline caching;
  print stylesheets. No login for the public, ever; no paywalls.
- **API** (FastAPI, Phase 2): read-only public endpoints
  `GET /resources`, `GET /resources/{id}`, `GET /resources/{id}/artifacts?format=&lang=&audience=`,
  `GET /gaps/coverage`, `GET /stats/reach`; authenticated researcher endpoints
  `GET /research/datasets/*` behind a data-access committee approval flow. OpenAPI spec
  published; all responses carry licence + attribution blocks.
- **Slides/leaflets rendering** targets PPTX/PDF via templates (the World Mental Health Day
  Keynote template supplied by the project lead serves as the visual reference; Keynote is
  proprietary, so templates are rebuilt as PPTX masters).

## 6. Analytics & research (privacy plane)

- No individual-level collection by default. Server-side aggregation of coarse geography
  (country), language, artifact, counts. No cookies requiring consent banners; no third-
  party trackers.
- Consented research participation (surveys, adaptation reports, outcome stories) is a
  separate, explicit flow with its own consent records and a data-access committee.
- Compliance targets: GDPR, Malabo Convention, POPIA (ZA), DPA 2019 (KE), NDPA 2023 (NG).

## 7. Deployment & operations

- **Monorepo, open source** (code Apache-2.0; generated content inherits source licences,
  typically CC BY-NC-SA 3.0 IGO with required disclaimers).
- Docker images per worker + web; docker-compose for dev; single small VM or fly.io-class
  host + CDN in production. GitHub Actions: CI (lint, tests, fidelity-harness regression
  suite) and scheduled agent workflows.
- Secrets in platform secret store; least-privilege tokens per agent; append-only audit.

## 8. Extension points (how the vision's full scope lands later)

- New source → one registry entry + a harvest adapter.
- New format → one renderer template + QA rules; no pipeline change.
- New language → glossary + translation memory + reviewer pool entry.
- New agent → new job type + worker; governed by the same tier policy table.
- SMS/USSD/IVR, interactive learning modules, adaptive decision aids: explicitly deferred;
  slots exist in the channel queue and renderer registry.
