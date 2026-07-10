# TODOS

## Governance & People

### Recruit clinical editorial lead + founding reviewers
**Priority:** P0
Recruit the clinical editorial lead and 4–6 founding reviewers (EN/FR) required
before any T2/T3 content can ship (ROADMAP Phase 0 exit criterion).

### Draft funding applications
**Priority:** P1
Wellcome, Grand Challenges Canada, NIHR Global Health Research. Use the
full-corpus gap findings (Swahili: 5/7,697 resources; Portuguese condition
holes) as evidence of need.

## Evidence Discovery

### Enable the scheduled daily harvest
**Priority:** P1
The WHO IRIS endpoint is verified and the harvester is retry-hardened; flip the
scheduled-harvest GitHub Actions workflow from manual trigger to daily cron.

### Replace keyword classifier with embedding classifier
**Priority:** P2
Phase 1: the keyword classifier produces visible false positives on the live
corpus (e.g. hazardous-waste and indoor-air-quality documents matched via broad
terms). Add human spot-audit of exclusions.

## Licence Compliance

### Add explicit CC BY-NC / BY-NC-ND licence families
**Priority:** P1
BY-NC rights text is currently classified UNKNOWN (catalogue-only) to avoid
granting adaptation rights wrongly. A governance decision is needed on whether
CC BY-NC (which permits non-commercial adaptation) becomes a transformable
family; BY-NC-ND must remain non-transformable. Re-tag existing catalog rows
after the decision.

## Agents

### Audit failed agent runs
**Priority:** P2
Discovery and Inquiry agents only write their audit record on success; an
exception mid-run leaves no trace in the append-only log (governance
invariant #6). Add run-started and run-failed events to the agent contract.

## Inquiry Engine

### Per-language condition keywords (ar/pt/sw) with native-speaker review
**Priority:** P1
Condition × language gap claims are restricted to en/fr because the keyword
lists are EN/FR-only. Drafting Arabic/Portuguese/Swahili condition terms needs
reviewer sign-off (see docs/VISION_CRITIQUE.md §2.5) before the cross-product
scan can honestly cover those languages.

### Report classifier precision alongside gap denominators
**Priority:** P2
Gap statements are only as honest as the classifier feeding them; publish a
precision estimate with each gap report once the Phase 1 classifier lands.

### Rubric scoring for gaps
**Priority:** P2
Score gaps by burden × certainty × actionability × equity before publishing a
Research Question Registry (ROADMAP Phase 1; critique Part II §7.3).

## Completed
