"""Compare normalized source and stored decision pairs in local, isolated test folders."""

import argparse
from collections import Counter
from hashlib import sha256
import json
from audit import HERE, rows, write

ROOT = HERE.parents[2]
DATA = ROOT / "data/recognition-assessment"


def checked(folder, entry, number):
    assert entry["n"] == number
    raw = (folder / "cases" / entry["case"] / "case.json").read_bytes()
    assert sha256(raw).hexdigest() == entry["digest"]
    return json.loads(raw)


def audit_saved(name):
    new = DATA / "scout-pairs" / ("run-" + name)
    old = DATA / ("scout-pairs/run-baseline" if name == "fresh" else f"scout-guard/run-{name}-3")

    def journal(folder):
        return [json.loads(line) for line in (folder / "completed.jsonl").read_text().splitlines()]

    result = rows(HERE / (name + ".csv"))
    stats = Counter()
    for index, (s0, s1, row) in enumerate(zip(journal(old), journal(new), result, strict=True), 1):
        a, b = checked(old, s0, index), checked(new, s1, index)
        assert a["photos"][0]["sha256"] == b["photos"][0]["sha256"]
        x, y = a["events"][0]["output"], b["events"][0]["output"]
        y["detection"].pop("count_required", None)
        if x["quality_flags"] != y["quality_flags"] or x["detection"] != y["detection"]:
            stats["inspection_differences"] += 1
        x, y = a["events"][1], b["events"][1]
        assert x["tool"] == y["tool"]
        if y["tool"] != "classify_breed":
            stats["before_classification"] += 1
            continue
        before, after = x["output"], y["output"]

        def verdict(output):
            screen = output.get("screen", {})
            return tuple(screen.get(k) for k in ("in_scope", "agrees", "visibility"))

        assert verdict(before) == verdict(after)
        if row["display"] == "list":
            original = before["suggestions"]["candidates"][:3]
            retained = after["suggestions"]["candidates"][:3]
            assert len(retained) == 3 and [
                (x["class_id"], x["native_rank"], x["label"]) for x in original
            ] == [(x["class_id"], x["native_rank"], x["label"]) for x in retained]
            stats["same_order"] += 1
        else:
            assert not after["candidates"] and "native_top_id" not in after["suggestions"]
            assert "candidates" not in after["suggestions"]
            stats["redacted"] += 1
            if row["previous"] == "list":
                assert after["withheld_reason"] == "multiple_dogs"
                assert after["dog_count"]["multiple"]
                stats["newly_redacted"] += 1
    assert sum(stats[k] for k in ("same_order", "redacted", "before_classification")) == len(result)
    return dict(
        dataset=name,
        checked=len(result),
        **{
            k: stats[k]
            for k in (
                "before_classification",
                "same_order",
                "redacted",
                "newly_redacted",
                "inspection_differences",
            )
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("544", "1332", "fresh"))
    only = parser.parse_args().only
    if only:
        print(audit_saved(only))
    else:
        records = [audit_saved(n) for n in ("544", "1332", "fresh")]
        write("case-audit.csv", records)
        print(records)
