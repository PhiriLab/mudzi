# Phiri Product Intelligence Layer (PPIL) v1

Mudzi uses the regulated-health PPIL profile. Telemetry is a governance-controlled implementation signal, not a clinical record.

## Allowed by default
Service health, latency, feature exposure, coarse workflow stage, completion/failure, model/provider metadata, token/cost metrics, and de-identified aggregate implementation metrics.

## Prohibited by default
Patient/service-user text, clinical narratives, diagnoses linked to individuals, names, emails, phone numbers, addresses, identifiers, free-text prompts/responses, uploaded document contents, and secrets/tokens.

## Rules
1. PPIL is the only product telemetry interface.
2. Analytics is disabled until the applicable governance/consent basis permits it.
3. Session replay is disabled for Mudzi unless separately approved.
4. AI traces contain metadata only by default.
5. Every event schema is versioned and must answer a defined product, safety, research, or engineering question.
6. PostHog is an adapter target, not a dependency of domain code.

Architecture: `Mudzi -> PPIL -> governance/redaction gate -> backend adapter -> PostHog`.
