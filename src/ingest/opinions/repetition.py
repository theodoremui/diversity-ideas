"""Repeated passages in published imports, checked before body hashing."""

from collections import Counter


def texan(ps, marked):
    # Two complete articles touch in one paragraph at the end of a bio.
    n = len(ps) // 2
    if (
        len(ps) % 2 == 1
        and n >= 4
        and len(ps[0].split()) >= 15
        and ps[n] == ps[-1] + ps[0]
        and ps[1:n] == ps[n + 1 : -1]
        and ps[-1].endswith(".")
    ):
        return ps[:n] + ps[-1:]
    # A letter appears both before and after its heading in a mailbag.
    for i in range(3, len(ps) // 2):
        if (
            ps[i] in marked
            and ps[2 * i + 1] in marked
            and ps[i] != ps[2 * i + 1]
            and ps[i - 1].startswith("— ")
            and ps[:i] == ps[i + 1 : 2 * i + 1]
        ):
            return ps[i:]
    return ps


def guardian(ps, marked):
    # A debate's second response has a detached drop cap and then
    # reappears in full with its heading and both lines of its signature.
    for i in range(1, len(ps) - 7):
        if len(ps[i]) != 1 or not ps[i].isupper() or (len(ps) - i) % 2:
            continue
        mid = (len(ps) + i) // 2
        if (
            ps[mid] in marked
            and ps[mid].endswith("?")
            and ps[i] + ps[i + 1] == ps[mid + 1]
            and ps[i + 2 : mid] == ps[mid + 2 :]
            and ps[-2].startswith("—")
            and ps[-1].endswith("Editor")
        ):
            return ps[:i] + ps[mid:]
    return ps


def dartmouth(ps):
    # A pasted ending can begin and end mid-paragraph. The bridge must
    # contain the conclusion and the exact end of the preceding paragraph.
    if not ps[-1].endswith(".") or len(ps[-1]) < 80:
        return ps
    ending = ps[-1][:-1]
    for mid in range(len(ps) // 2, len(ps) - 3):
        bridge = ps[mid]
        start = mid - (len(ps) - mid - 2)
        if (
            bridge.startswith(ending + " ")
            and len(bridge) > len(ending) + 80
            and ps[start - 1].endswith(bridge[len(ending) :])
            and ps[start:mid] == ps[mid + 1 : -1]
        ):
            return ps[:mid] + ps[-1:]
    return ps


def contiguous(ps):
    # Require at least three complete sentences in three consecutive
    # paragraphs with identical boundaries. A single quotation can recur.
    for j in range(3, len(ps) - 2):
        for length in range(3, min(j, len(ps) - j) + 1):
            if ps[j - length] != ps[j]:
                continue
            block = ps[j - length : j]
            if (
                block == ps[j : j + len(block)]
                and all(p.endswith((".", "!", "?")) for p in block)
                and sum(len(p.split()) for p in block) >= 100
            ):
                return ps[:j] + ps[j + len(block) :]
    return ps


def reconcile(key, paragraphs, flags, marked=()):
    if len(paragraphs) < 2:
        return paragraphs
    ps = paragraphs
    if key == "utaustin":
        ps = texan(ps, marked)
    elif key == "ucsd" and "signed_opinion_roundtable" in flags:
        ps = guardian(ps, marked)
    elif key == "dartmouth":
        ps = dartmouth(ps)
    elif key == "uoregon" and len(set(ps)) != len(ps):
        ps = contiguous(ps)
    if ps != paragraphs:
        flags.append("repeated_source_block")
    repeated = [len(p.split()) for p, count in Counter(ps).items() if count > 1]
    if any(n >= 80 for n in repeated) or sum(n for n in repeated if n >= 40) >= 100:
        flags.append("long_repeated_passage")
    return ps
