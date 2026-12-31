"""CLI entry point for SilenceScope."""

import argparse
import json
import sys

from . import __version__
from .engine import evaluate
from .model import Invalid, policy, read, silences


def describe(report):
    yield f"SilenceScope {__version__} | {report['decision']}"
    for row in report["alerts"]:
        line = (f"{row['id']} total={row['totalUs'] / 1e6:.13g}s "
                f"longest={row['longestUs'] / 1e6:.13g}s")
        if "addedUs" in row:
            line += f" added={row['addedUs'] / 1e6:.13g}s removed={row['removedUs'] / 1e6:.13g}s"
        yield line
        for gap in row["unapproved"]:
            yield f"  unapproved {gap['silence']} [{gap['start']}, {gap['end']})"
    for row in report["groups"]:
        yield f"group {row['id']} deficit={row['deficitUs'] / 1e6:.13g}s"
        if row["deficits"]:
            yield f"  worst {row['worstAt']} {json.dumps(row['mutedBy'], sort_keys=True)}"
    for item in report["violations"]:
        yield item["code"] + " " + (item.get("alert") or item["group"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Audit planned Alertmanager silences offline.",
                                     allow_abbrev=False)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("policy", help="trusted policy JSON")
    parser.add_argument("snapshot", help="candidate v2 silence array")
    parser.add_argument("--baseline", help="earlier v2 silence array")
    parser.add_argument("--deny-new", action="store_true", help="block any added muted time")
    parser.add_argument("--json", action="store_true", help="print deterministic JSON")
    args = parser.parse_args(argv)
    try:
        rules = policy(read(args.policy))
        candidate = silences(read(args.snapshot))
        baseline = silences(read(args.baseline)) if args.baseline is not None else None
        report = evaluate(rules, candidate, baseline, deny_new=args.deny_new)
    except Invalid as error:
        print(f"INVALID: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True, separators=(",", ":"))
          if args.json else "\n".join(describe(report)))
    return int(report["decision"] == "BLOCK")


if __name__ == "__main__":
    sys.exit(main())
