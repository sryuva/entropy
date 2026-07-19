# State amendment overlays

ECBC 2017 is notified state-by-state, and several states amend limits or add
requirements. Each file here is an OVERLAY applied on top of the national
schema at check time:

- `match`: which base clause ids the overlay modifies
- `override_limits`: replaces the national limit for the state
- `additional_clauses`: state-specific clauses that do not exist nationally

Overlays follow the same verification rule as the national schema:
`verified: false` until two reviewers confirm against the state notification.
