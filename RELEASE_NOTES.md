# SilenceScope v1.0.0

First public version of the offline Alertmanager silence impact analyzer.

- Review mute windows against per-alert approvals, cumulative and consecutive budgets.
- Find group coverage deficits and identify the silences active at the worst instant.
- Compare added and recovered intervals using the same inventory for both snapshots.
- Integrate with automation using deterministic JSON and exit codes 0, 1 and 2.

Requires Python 3.11+. No runtime dependencies. Includes a wheel, source distribution and SHA256SUMS.
The CLI accepts a restricted matcher language. It does not verify alert delivery. See README and SECURITY.md before operational use.
