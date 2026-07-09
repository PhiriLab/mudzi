# Mudzi — Pan-African Mental Health Implementation Intelligence

**Mudzi** (Chichewa/Chinyanja: *village*) — named for the African proverb
*"it takes a whole village to raise a child"* and the ubuntu philosophy,
*umuntu ngumuntu ngabantu* — a person is a person through other people.
Mudzi is the village: an open-source commons that gives evidence-based mental
health knowledge back to the continent.

The platform transforms publicly available mental health evidence (starting with WHO
resources) into accessible, culturally relevant, actionable resources for Africa — with
mechanical enforcement of attribution, licensing, fidelity to source, and human sign-off
wherever clinical safety is at stake.

## Read first
| Document | What it is |
|---|---|
| [docs/VISION_CRITIQUE.md](docs/VISION_CRITIQUE.md) | Critique of the founding vision: flaws, missing components, improvements |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, data model, agent framework, API sketch |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Phased implementation roadmap with exit criteria |
| [docs/GOVERNANCE.md](docs/GOVERNANCE.md) | Governance bodies and non-negotiable invariants |

## Key design decisions (see critique for reasoning)
- **Autonomy tiers T0–T3**: fully autonomous cataloguing; audited summaries; human-gated
  clinical/translated content; panel-reviewed decision aids and suicide/self-harm content.
- **Canonical Knowledge Objects, render on demand** — not pre-generating the full
  20-formats × 12-audiences × 6-languages matrix.
- **Licence compliance engine**: resources without adaptation-permitting licences are
  catalogued (link + metadata) but never transformed; required disclaimers injected at render.
- **Low-bandwidth first**: static site, <100 KB pages, offline PWA, printable packs.

## Phase 0 status (this repository)
Working now, stdlib-only (Python ≥3.11, no dependencies):

```bash
# run the tests
PYTHONPATH=src python3 -m unittest discover -s tests -v

# harvest a saved OAI-PMH page into the catalog (deterministic demo)
PYTHONPATH=src python3 -m mudzi.cli discover --from-file tests/fixtures/oai_listrecords.xml --db catalog.db
PYTHONPATH=src python3 -m mudzi.cli list --db catalog.db

# ask "what is missing?" — supply-side gap scan of the catalog (Inquiry Engine v0)
PYTHONPATH=src python3 -m mudzi.cli gaps --db catalog.db

# live harvest of WHO IRIS (endpoint verified 2026-07-09; a full sweep takes ~1h)
PYTHONPATH=src python3 -m mudzi.cli discover --source who-iris --db catalog.db
```

Implemented: federated source registry with trust/licence policies · core data model with
autonomy tiers and licence families · agent contract with append-only audit log · Evidence
Discovery agent (OAI-PMH harvest, EN/FR mental-health classification, licence tagging,
new/updated/unchanged detection) · Inquiry Engine v0 (supply-side gap scan: missing
priority languages, absent/thin mhGAP priority conditions, licence-locked knowledge —
every gap statement carries its denominator) · tests · CI · scheduled-harvest workflow
(manual trigger; daily cron pending — see TODOS.md).

## Licences
Code: Apache-2.0 · Documentation: CC BY 4.0 · Derived content inherits its source licence
(typically CC BY-NC-SA 3.0 IGO) with mandated adaptation/translation disclaimers. The WHO
name and emblem are never used to imply endorsement.
