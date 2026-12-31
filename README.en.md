# SilenceScope

[Português](README.md) · [Data contract](docs/SCHEMA.md) · [Threat model](docs/THREAT_MODEL.md) · [CI](.github/workflows/ci.yml) · [MIT](LICENSE)

**How long could a maintenance change mute every alert for a service?** SilenceScope evaluates proposed Prometheus Alertmanager silences against an independent alert inventory. It checks per-alert approvals, continuous and cumulative budgets, simultaneous coverage and newly muted intervals. The Python CLI runs offline without credentials or third-party runtime dependencies.

## A maintenance collision

Two overlapping silences affect the API for 20 and 25 minutes, with 10 minutes in common. The API is therefore muted for 35 minutes. An external probe is also muted from 10:20 to 10:35 UTC. The checkout group requires one unsilenced alert. Removing m3 alone still leaves a five-minute gap. The revised plan removes m3 and moves the start of m2 to 10:25.

![The proposed plan leaves both alerts muted for 15 minutes. The revised schedule eliminates that gap.](docs/images/timeline.svg)

Regenerate this figure with `python scripts/timeline.py`. The [reference report](examples/report.json) lists the responsible silence IDs at the first instant of the worst deficit.

## Install and run

Use Python 3.11+ in an isolated environment. Building from source may require network access. The release wheel installs with `python -m pip install --no-index --no-deps path/to/wheel.whl`.

```bash
git clone https://github.com/felipewatter/silencescope.git
cd silencescope
python -m venv .venv
source .venv/bin/activate
python -m pip install .
silencescope examples/policy.json examples/approved.json
silencescope examples/policy.json examples/candidate.json --baseline examples/baseline.json --json
```

On Windows PowerShell use `.\\.venv\\Scripts\\Activate.ps1`. The first analysis passes. The second intentionally exits 1. Use `python -m silencescope` as an alternative entry point.

```mermaid
flowchart TD
    P["Policy and inventory"] --> V{"Valid inputs?"}
    S["Plan and optional baseline"] --> V
    V -->|No| I["INVALID · 2"]
    V -->|Yes| M["Match labels and clip windows"]
    M --> A["Per-silence approvals"]
    M --> U["Merge by alert"]
    U --> D["Budgets and deltas"]
    U --> G["Group coverage"]
    A --> R{"Any violation?"}
    D --> R
    G --> R
    R -->|Yes| B["BLOCK · 1"]
    R -->|No| O["PASS · 0"]
```

## Checks

| Code | Condition |
|---|---|
| SS01 | Any time outside an approval for this alert and silence |
| SS02 | Total muted time above budget |
| SS03 | Continuous muted time above budget, including adjacent windows |
| SS04 | Fewer unsilenced alerts than required by the group |
| SS05 | Any new interval relative to the baseline with `--deny-new` |

Approvals only affect SS01. Differences are informational unless strict mode is requested. A shifted interval can create a regression even with identical total duration. Output uses UTC timestamps and integer microseconds for fields ending in Us. Invalid data exits 2. Treat both nonzero codes as blockers.

## Operating boundary

Start from [the example policy](examples/policy.json). Define the actual labels at the Alertmanager boundary, including alerts that rarely fire. Review the inventory and approvals separately from the change. Compare a complete v2 silence export with a proposed snapshot. Keep reports private and check the real IDs again after deployment.

Only the [documented matcher subset](docs/SCHEMA.md) is supported. This experimental model has not been independently audited. It cannot establish export completeness, source independence, alert firing, routing, inhibition or notification delivery. Verify those separately.

## Development

Run `python -m unittest discover -s tests -v`. Build a wheel in an empty directory with `python -m pip wheel . --no-deps -w dist`, then run `python scripts/smoke.py dist`. The workflow tests three Python versions on Linux, Windows and macOS before a release job can run for this repository's main branch.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changes](CHANGELOG.md) · [Upstream API](https://github.com/prometheus/alertmanager/blob/main/api/v2/openapi.yaml)

Independent project by [Felipe Watter](https://github.com/felipewatter). MIT license.
