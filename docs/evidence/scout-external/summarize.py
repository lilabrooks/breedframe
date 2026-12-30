"""Read the published CSVs only. Show counts and recreate the per-breed table."""

from collections import Counter, defaultdict
import csv
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent


def read(name):
    with (HERE / name).open(newline="") as f:
        return list(csv.DictReader(f))


def counts(rows, previous=False):
    status, position = ("previous", "previous_position") if previous else ("display", "position")
    totals = Counter(row[status] for row in rows)
    selected = [r[position] for r in rows if r[status] == "list"]
    ranks = Counter(selected)
    return dict(
        lists=totals["list"],
        hit=sum(ranks[k] for k in "123"),
        first=ranks["1"],
        miss=ranks["miss"],
        hidden=totals["hidden"],
    )


def is_clear(r):
    return r["cohort"] == "shared" and r["preview"] == "clear"


def by_breed(rows):
    groups = defaultdict(list)
    for row in rows:
        if row["cohort"] == "shared":
            groups[row["reference"]].append(row)
    assert len(groups) == 110
    for breed, cases in sorted(groups.items()):
        clear = [r for r in cases if is_clear(r)]
        previous = counts(clear, True)
        yield dict(
            breed=breed,
            dataset=cases[0]["dataset"],
            photos=len(cases),
            clear=len(clear),
            **{"previous_" + k: v for k, v in previous.items()},
            **counts(clear),
            excluded_shown=sum(not is_clear(r) and r["display"] != "hidden" for r in cases),
        )


def report(name, rows):
    print(name, len(rows), counts(rows, True), "->", counts(rows))
    print(
        "  additions",
        Counter((r["added_by"], r["retry_reason"], r["position"]) for r in rows if r["added_by"]),
    )
    print("  hidden", Counter(r["reason"].split()[0] for r in rows if r["display"] == "hidden"))
    print("  misses", [r["n"] for r in rows if r["position"] == "miss"])


def run():
    rows = read("results.csv")
    assert len(rows) == len({r["photo"] for r in rows}) == 1332
    for row, src in zip(rows, read("inputs.csv"), strict=True):
        assert all(src[k] == row[k] for k in src.keys() & row.keys())
        assert (row["previous"] != row["display"]) == bool(row["added_by"])
        if row["previous"] != "hidden":
            assert row["previous_position"] == row["position"]
        if not is_clear(row):
            assert not row["position"] and not row["top3"]
        elif row["display"] == "list":
            assert row["position"] in ("1", "2", "3", "miss") and len(row["top3"].split(" | ")) == 3

    print(
        "Displays and devices",
        Counter((r["display"], r["device"], r["resnet_device"], r["fallback"]) for r in rows),
    )
    clear = [r for r in rows if is_clear(r)]
    assert len(clear) == 673
    report("All clear", clear)
    for dataset in sorted({r["dataset"] for r in clear}):
        report(dataset, [r for r in clear if r["dataset"] == dataset])
    nearby = {r["photo"] for r in json.loads((HERE / "overlap.json").read_text())["near"]}
    report("Excluding potential Stanford overlap", [r for r in clear if r["photo"] not in nearby])

    excluded = [r for r in rows if not is_clear(r)]
    cohorts = defaultdict(list)
    for row in excluded:
        key = "shared-" + row["preview"] if row["cohort"] == "shared" else row["cohort"]
        cohorts[key].append(row)
    cohorts["total"] = excluded
    cohorts["limited within breed sources (overlap)"] = [
        r for r in rows if r["preview"] == "limited" and r["cohort"] in {"shared", "unsupported", "truncated"}
    ]
    for group, items in sorted(cohorts.items()):
        print(
            group,
            len(items),
            sum(r["previous"] != "hidden" for r in items),
            "->",
            sum(r["display"] != "hidden" for r in items),
        )
    print(
        "Exposures",
        [(r["n"], r["cohort"], r["preview"], r["added_by"]) for r in excluded if r["display"] != "hidden"],
    )
    breeds = list(by_breed(rows))
    with (HERE / "by-breed.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=breeds[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(breeds)
    for dataset in sorted({r["dataset"] for r in breeds}):
        subset = [r for r in breeds if r["dataset"] == dataset]
        print(
            dataset,
            "breeds",
            len(subset),
            "with clear",
            sum(r["clear"] > 0 for r in subset),
            "with hits",
            sum(r["hit"] > 0 for r in subset),
            "with gains",
            sum(r["hit"] > r["previous_hit"] for r in subset),
        )


if __name__ == "__main__":
    run()
