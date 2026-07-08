# PAMHI Governance Model (v0)

## Bodies
- **Clinical Editorial Board** — owns Tier 2/3 sign-off policy, safe-messaging rules,
  correction/retraction decisions. Chaired by the clinical lead; majority of members
  practising in African health systems.
- **Community Advisory Panel** — lived-experience representatives, CHWs, faith and
  community leaders; reviews audience-facing content classes and cultural adaptation policy.
- **Data Access Committee** — approves researcher access to aggregate datasets and any
  consented individual-level research.
- **Technical Steering** — architecture, security, model selection, open-source releases.

## Non-negotiable invariants (enforced in code, audited quarterly)
1. No artifact publishes without source attribution + licence-required disclaimers.
2. No alteration of scientific recommendations; numeric values must match source exactly.
3. Tier 2/3 content never publishes without named human sign-off recorded in the audit log.
4. Suicide/self-harm/abuse content always Tier 3, always carries localized helplines.
5. No individual-level data collection without explicit informed consent and DAC approval.
6. All agent actions are logged append-only; logs retained ≥5 years.
7. Public content free forever; no accounts, paywalls, or third-party trackers.

## Licences
- Code: Apache-2.0. Documentation: CC BY 4.0.
- Derived content inherits source licence (typically CC BY-NC-SA 3.0 IGO) with mandated
  adaptation/translation disclaimers; WHO name/logo never used as endorsement.

## Accountability
- Reviewer identity and credentials on file; reviewer credit displayed on artifacts.
- Correction/errata protocol: versioned artifacts, propagation to all renderings and
  channels, public changelog.
- Annual transparency report: content volumes, corrections, refusals, costs, funding.
