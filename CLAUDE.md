# Mudzi — agent notes

Open-source Pan-African mental health knowledge translation platform.
Read `docs/VISION_CRITIQUE.md` before changing scope; `docs/ARCHITECTURE.md`
before changing the data model or agents. Phase 0 is stdlib-only Python ≥3.11.

Run tests: `PYTHONPATH=src python3 -m unittest discover -s tests`

## Skill routing

When the user's request matches an available skill, invoke it via the Skill tool. When in doubt, invoke the skill.

Key routing rules:
- Product ideas/brainstorming → invoke /office-hours
- Strategy/scope → invoke /plan-ceo-review
- Architecture → invoke /plan-eng-review
- Design system/plan review → invoke /design-consultation or /plan-design-review
- Full review pipeline → invoke /autoplan
- Bugs/errors → invoke /investigate
- QA/testing site behavior → invoke /qa or /qa-only
- Code review/diff check → invoke /review
- Visual polish → invoke /design-review
- Ship/deploy/PR → invoke /ship or /land-and-deploy
- Save progress → invoke /context-save
- Resume context → invoke /context-restore
- Author a backlog-ready spec/issue → invoke /spec
