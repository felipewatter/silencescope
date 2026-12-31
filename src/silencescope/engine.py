"""Exact interval arithmetic on half-open spans, measured in microseconds."""

from collections import defaultdict

from .model import Policy, Silence, Span, require, utc


def union(spans):
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = merged[-1][0], max(b, merged[-1][1])
        else:
            merged.append((a, b))
    return merged


def difference(left, right):
    """Subtract a union of windows, advancing each cursor monotonically."""
    right = union(right)
    out = []
    j = 0
    for a, b in union(left):
        while j < len(right) and right[j][1] <= a:
            j += 1
        while j < len(right) and right[j][0] < b:
            start, end = right[j]
            if start > a:
                out.append((a, start))
            a = max(a, end)
            if a >= b:
                break
            j += 1
        if a < b:
            out.append((a, b))
    return out


def clipped(span: Span, horizon: Span):
    return max(span[0], horizon[0]), min(span[1], horizon[1])


def impact(p: Policy, snapshot: dict[str, Silence]):
    """Index matches by alert. Cap cost even for a deliberately broad selector."""
    index = {key: {} for key in p.alerts}
    checks = hits = 0
    for sid in sorted(snapshot):
        silence = snapshot[sid]
        a, b = clipped(silence.span, p.horizon)
        if a >= b:
            continue
        checks += len(p.alerts) * sum(1 + m.value.count("|") if m.regex else 1
                                      for m in silence.matchers)
        require(checks <= 2_000_000, "matcher work limit exceeded")
        for key, alert in p.alerts.items():
            if all(m.matches(alert.labels) for m in silence.matchers):
                hits += 1
                require(hits <= 25_000, "impact limit exceeded")
                index[key][sid] = a, b
    return index


def duration(spans):
    return sum(b - a for a, b in spans)


def window(span):
    return {"start": utc(span[0]), "end": utc(span[1])}


def deficits(group, windows):
    """One event pair per merged span. Batch endpoints before testing quorum."""
    deltas = defaultdict(int)
    for key in group.members:
        for start, end in windows[key]:
            deltas[start] += 1
            deltas[end] -= 1
    cuts = sorted(deltas)
    count = 0
    for start, end in zip(cuts, cuts[1:]):
        count += deltas[start]
        available = len(group.members) - count
        if available < group.minimum:
            yield start, end, available


def evaluate(p: Policy, candidate, baseline=None, *, deny_new=False):
    require(not deny_new or baseline is not None, "--deny-new requires --baseline")
    current = impact(p, candidate)
    before = impact(p, baseline) if baseline is not None else None
    merged = {key: union(hits.values()) for key, hits in current.items()}
    alerts, groups, violations = [], [], []
    for key in sorted(p.alerts):
        alert = p.alerts[key]
        spans = merged[key]
        total = duration(spans)
        longest = max((b - a for a, b in spans), default=0)
        unapproved = []
        for sid, span in current[key].items():
            gaps = difference([span], p.approvals.get((key, sid), []))
            unapproved.extend({"silence": sid, **window(gap)} for gap in gaps)
        row = dict(id=key, totalUs=total, longestUs=longest,
                   intervals=list(map(window, spans)), matched=sorted(current[key]),
                   unapproved=unapproved)
        reasons = []
        if unapproved:
            reasons.append("SS01")
        if total > alert.total:
            reasons.append("SS02")
        if longest > alert.continuous:
            reasons.append("SS03")
        if before is not None:
            old = union(before[key].values())
            added = difference(spans, old)
            removed = difference(old, spans)
            row.update(added=list(map(window, added)), addedUs=duration(added),
                       removed=list(map(window, removed)), removedUs=duration(removed))
            if deny_new and added:
                reasons.append("SS05")
        violations.extend(dict(code=code, alert=key) for code in reasons)
        alerts.append(row)

    work = 0
    for key in sorted(p.groups):
        group = p.groups[key]
        work += sum(len(merged[m]) for m in group.members)
        require(work <= 50_000, "group work limit exceeded")
        gaps = list(deficits(group, merged))
        record = dict(id=key, minimum=group.minimum, deficitUs=sum(b - a for a, b, _ in gaps),
                      deficits=[dict(**window((a, b)), available=n) for a, b, n in gaps])
        if gaps:
            # One exact witness at the first instant of the worst deficit.
            start, _, _ = min(gaps, key=lambda gap: gap[2])
            work += sum(len(current[m]) for m in group.members)
            require(work <= 50_000, "group work limit exceeded")
            witness = {}
            for member in group.members:
                active = [sid for sid, (a, b) in current[member].items() if a <= start < b]
                if active:
                    witness[member] = active
            record.update(worstAt=utc(start), mutedBy=witness)
            violations.append(dict(code="SS04", group=key))
        groups.append(record)
    return dict(schema=1, decision="BLOCK" if violations else "PASS",
                horizon=window(p.horizon), baseline=before is not None, denyNew=deny_new,
                alerts=alerts, groups=groups, violations=violations)
