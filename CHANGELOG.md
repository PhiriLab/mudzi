# Changelog

All notable changes to Mudzi are documented here.
Format: [Keep a Changelog](https://keepachangelog.com/) · Versions: MAJOR.MINOR.PATCH.MICRO

## [0.1.0.0] - 2026-07-09

### Added
- **Inquiry Engine v0** — ask "what is missing?" of the evidence catalog:
  `mudzi gaps` reports missing priority languages, absent or thin mhGAP priority
  conditions, condition × language holes, and licence-locked knowledge. Every gap
  statement carries its denominator (what was scanned, when, from which sources),
  and condition × language claims are limited to languages the classifier can
  actually read (EN/FR) so published absences are always checkable.
- Expanded vision: critique Part II (the "intellectual collaborator" mandate),
  epistemic data layer (studies, claims with update triggers, evidence gaps,
  research questions) and two new agents (Evidence Appraisal, Inquiry Engine)
  in the architecture; primary-literature phases added to the roadmap.
- Source registry entries for PubMed/PMC OA, African Journals Online, Cochrane
  Library (catalogue-and-link only) and medRxiv, with per-source licence policy.

### Changed
- The WHO IRIS harvester now survives multi-hour unattended runs: transient
  network failures, 5xx responses and throttling (429/408, honouring
  Retry-After) are retried with exponential backoff. Verified with a full live
  sweep of 272,999 records (7,697 mental-health resources catalogued).
- OAI-PMH protocol errors (e.g. an expired resumption token) now fail loudly
  instead of being recorded as a successful — but silently partial — harvest.
- Live harvesting refuses sources whose protocol the harvester does not speak,
  instead of sending OAI-PMH queries to arbitrary endpoints.

### Fixed
- CC BY-NC / BY-NC-ND rights text is no longer misclassified as transformable
  CC BY: non-commercial variants are catalogue-only until a governance decision
  adds explicit licence families for them.
- `mudzi gaps`/`mudzi list` on a mistyped catalog path no longer silently create
  an empty database and report false "everything is missing" gaps.
- Gap-report language counts are per resource (not per language tag), region-
  tagged language codes (`en-US`, `pt_BR`) are recognised, and gap evidence IDs
  are source-qualified so identical IDs from different sources cannot collide.
