# Mudzi Implementation Roadmap

Phases are gated by evidence (fidelity metrics, reviewer capacity, funding), not by dates
alone. Durations assume a small core team (1–2 engineers, 1 clinical lead, part-time
reviewers) — realistic for a grant-funded academic project.

## Phase 0 — Foundation (weeks 1–6)  ← *scaffolded in this repository*
- [x] Vision critique, architecture, governance model, roadmap (this docs set)
- [x] Repository scaffold: source registry, core data model, agent contract, audit log
- [x] Evidence Discovery agent v0: WHO IRIS harvest (OAI-PMH), mental-health filtering,
      licence tagging, SQLite catalog with update detection; tests + CI
- [x] Inquiry Engine v0: supply-side corpus gap scan (missing languages, thin priority
      conditions, catalogue-only licences) emitting gap records with denominators; CLI + tests
- [x] Verify IRIS OAI-PMH endpoint & rate limits against live service; harvest full WHO MH
      catalog (2026-07-09: 272,999 records swept, 7,697 MH resources catalogued; harvester
      retry-hardened after a mid-run timeout)
- [ ] Recruit clinical editorial lead + 4–6 founding reviewers (EN/FR)
- [ ] Funding applications drafted (Wellcome, Grand Challenges Canada, NIHR GHR)

**Exit criteria:** live catalog of WHO mental-health resources refreshing daily; governance
roles filled on paper.

## Phase 1 — Pilot pipeline, narrow and deep (months 2–6)
- Knowledge Object schema + Synthesis agent over **12 flagship WHO resources**
  (mhGAP-IG 2.0, mhGAP-HIG, PM+ ×2, Thinking Healthy, Self-Help Plus, Doing What Matters,
  LIVE LIFE, QualityRights core, iSupport, EQUIP, Caregiver Skills Training)
- Fidelity QA harness (citation grounding, numeric invariance, disclaimer injection,
  safe-messaging rules) — *blocking* for all artifacts
- Review workbench v1 (can be as simple as a structured GitHub-PR flow at this scale)
- Translation agent: EN + FR; 4 core formats (plain-language summary, FAQ, CHW guide,
  patient/family leaflet); glossary + translation memory seeded by reviewers
- Static public site v1 with attribution/licence blocks, helpline directory (10 countries),
  privacy-preserving analytics
- Impact Discovery v0: supply-side coverage-vs-burden gap map (publishable output)
- Research Question Registry v0: Inquiry Engine gap records published on the site with
  denominators, rubric scores (burden × certainty × actionability × equity), and versioning;
  novelty checks against PACTR + ClinicalTrials.gov before anything is labelled "untested"

**Exit criteria:** 12 resources × 4 formats × 2 languages live; 100% artifacts pass QA
harness; ≥95% pass human review without safety-class corrections; cost-per-artifact known.

## Phase 2 — Breadth: formats, audiences, channels (months 6–12)
- Render-on-demand for the long-tail formats (slides via PPTX template derived from the
  WMHD deck, infographics, video/podcast scripts, X/LinkedIn/Instagram content,
  WhatsApp learning series) — channel queues with human-visible scheduling
- Audience expansion: policymakers, teachers, faith leaders, students
- Public read-only API + OpenAPI spec; PWA offline mode + download packs
- Correction/errata protocol live and tested with a simulated retraction drill
- Evaluation dashboards public; first automated quarterly impact report

**Exit criteria:** full format matrix available on demand; a correction propagates to all
renderings and channels within 24h in a drill.

## Phase 3 — Federation & languages (months 12–20)
- Source federation: UNICEF, UNHCR, Africa CDC, first Ministry of Health + WHO
  Collaborating Centre partners; per-source licence policies and trust review
- Primary-literature ingestion begins: PubMed E-utilities + PMC OA subset, AJOL,
  preprint servers (flagged `unreviewed`, publication-watch links to journal versions);
  Cochrane catalogued link-only per licence engine
- Evidence Appraisal agent pilot: structured study extraction (T1) + methodologist-signed
  certainty grading (T2) on one narrow topic; study dedup/linkage proven before any counting
- Contradiction detection across sources with editorial escalation policy
- Languages: Arabic, Portuguese, Swahili (each gated on a reviewer pool + glossary)
- Researcher data access: data-access committee, secure aggregate dataset exports
- Independent external evaluation partner engaged

**Exit criteria:** ≥3 federated sources live; ≥4 languages; first external evaluation report.

## Phase 4 — Implementation intelligence (months 20–30)
- Impact Discovery v2: demand-side gap hypotheses, research-priority memos,
  funding-priority briefs, collaboration recommendations
- Consented research programme: implementation experience surveys, adaptation reports,
  outcome stories (ethics approvals in place)
- Living syntheses across the corpus; supersession handling proven on a real WHO update
- Living reviews with declared update triggers per conclusion ("what evidence would change
  this"), watched by Discovery; Inquiry Engine v2 hypothesis memos (T2, PICO-structured,
  labelled machine-generated)
- Sustainability decision point: institutional home, hosting commitments, funding renewal

**Deliberately deferred beyond Phase 4:** SMS/USSD/IVR channels, adaptive/interactive
clinical decision aids (SaMD legal review first), additional languages, model fine-tuning.

## Standing workstreams (all phases)
- Governance board + community advisory panel meet quarterly ([GOVERNANCE.md](GOVERNANCE.md))
- Security reviews at each phase boundary; red-team of the QA harness
- Cost-per-artifact and infra spend published in dashboards
- Reviewer recruitment, training, and credited recognition
