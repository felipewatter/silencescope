# Input and report contract · v1

All inputs are separate UTF-8 JSON files up to 4 MiB each. Duplicate keys, floating-point tokens, unknown fields in modeled objects, wrong types and invalid ranges stop the analysis. IDs are case-sensitive ASCII strings matching `[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,79}`. Modeled strings have a 256-character maximum and reject ASCII control characters, DEL and surrogate code points.

## Time

Use `YYYY-MM-DDTHH:MM:SS[.ffffff]Z` or a numeric offset such as `-03:00`. Provide one to six fractional digits when present. No naive times, leap seconds, unknown offset `-00:00` or implicit rounding. Every interval is half-open, start included and end excluded. Its end must be strictly later. All computations use integer UTC microseconds.

## Trusted policy

See [policy.json](../examples/policy.json). All keys are required.

| Key | Meaning |
|---|---|
| version | Integer 1 |
| startsAt, endsAt | Evaluation horizon of at most 31 days |
| alerts | 1–500 objects, each with id, labels, maxTotalSeconds and maxContinuousSeconds |
| groups | 0–100 objects, each with id, distinct known members and minUnsilenced from 1 through member count |
| approvals | 0–5000 objects, each with alert, silence, ticket, startsAt and endsAt |

Budgets are integer seconds from 0 to 2678400. Zero forbids any positive duration. Equality with a budget passes. Alert and group IDs must be unique within their respective collections. An alert requires 1–64 string labels with names matching `[a-zA-Z_][a-zA-Z0-9_]*` and a nonempty alertname. Duplicate label sets are rejected, treating missing and empty as equivalent. An approval identifies one alert and silence. Multiple approvals for the same pair are unioned. The alert must exist. The silence may be absent from one of the snapshots. Ticket is a required identifier, never an authorization check against a ticketing system.

## Snapshot

A list of 0–2000 silences in a subset of the [Alertmanager v2 representation](https://github.com/prometheus/alertmanager/blob/main/api/v2/openapi.yaml). Each requires a unique id, startsAt, endsAt and 1–32 matchers. Metadata fields comment, createdBy, updatedAt, status and annotations are accepted and ignored. Time is derived exclusively from the supplied intervals. An empty list asserts that there are no silences. Verify completeness before running.

Each matcher has name, value, boolean isRegex and optional boolean isEqual (default true). All matchers must hold. Missing labels compare as the empty string. isEqual=false negates the entire comparison. For isRegex=false the value is literal. For isRegex=true only the following [anchored matcher](https://github.com/prometheus/alertmanager/blob/main/pkg/labels/matcher.go) subset is implemented.

- Up to 16 alternatives separated by a vertical bar.
- Each alternative contains ASCII letters, digits, underscores, colons, slashes, spaces or hyphens. An empty alternative matches an empty label.
- A final `.*` allows a prefix match. For example `prod|edge-.*` accepts exactly prod or any string starting with edge-. A standalone `.*` matches all values.
- Other syntax, including arbitrary dots, groups, character classes, escapes and explicit anchors, exits 2 even outside the horizon. Never discard an unsupported rule to obtain a pass.

Operational limits per snapshot are 2 million potential matcher alternatives across alert pairs within the horizon and 25000 actual alert/silence matches. Group processing allows 50000 combined merged intervals and witness lookups. Exceeding a limit rejects the entire analysis.

## Report

`--json` returns schema, decision, horizon, baseline and denyNew flags, arrays alerts, groups and violations. See [report.json](../examples/report.json). Windows have start and end UTC strings.

- Each alert exposes totalUs, longestUs, merged intervals, matched silence IDs and unapproved portions per silence. Unapproved portions may overlap. Never sum them as outage time.
- Supplying a baseline adds addedUs, removedUs, added and removed. These compare the union of muted time for the same labels against each snapshot.
- Each group exposes minimum, deficitUs and disjoint deficits with available counts. On failure, worstAt and mutedBy identify all matching silences for each muted member at the earliest worst instant.
- Violations contain code and alert or group. One finding per rule and subject. Input errors emit a diagnostic to stderr and no report.

Exit 0 means PASS, 1 means BLOCK and 2 means invalid input or invocation. Treat any other exit, empty report or unexpected schema as an execution failure.
