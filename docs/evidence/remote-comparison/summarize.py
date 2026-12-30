"""Rebuild the tables from the redacted paired decisions without inference or case data."""

from collections import defaultdict
import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOP = {"1", "2", "3"}
SCORED = {"clear", "original supported"}


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def save(filename, values):
    with (HERE / filename).open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(values[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(values)


def tally(name, rows):
    n = len(rows)
    shown = [x for x in rows if int(x["current_names"])]
    scored = all(x["group"] in SCORED for x in rows)
    out = dict(group=name, n=n, old_shown=n, shown=len(shown), hidden=n - len(shown))
    if scored:
        before = sum(x["remote_rank"] in TOP for x in rows)
        now = sum(x["current_rank"] in TOP for x in shown)
        kept = sum(x["remote_rank"] in TOP and x["current_rank"] in TOP for x in shown)
        same = sum(x["remote_rank"] in TOP for x in shown)
        out.update(
            old_hits=before,
            hits=now,
            old_wrong=n - before,
            wrong=len(shown) - now,
            old_hits_on_shown=same,
            kept=kept,
            gained=now - kept,
            lost_in_ranking=same - kept,
            lost_to_hiding=before - same,
            old_first=sum(x["remote_rank"] == "1" for x in rows),
            first=sum(x["current_rank"] == "1" for x in shown),
            old_first_on_shown=sum(x["remote_rank"] == "1" for x in shown),
            old_top5=sum(x["remote_rank"] != "miss" for x in rows),
        )
        assert now - before == out["gained"] - out["lost_in_ranking"] - out["lost_to_hiding"]
    return out


def bucket(rows, field):
    parts = defaultdict(list)
    for r in rows:
        parts[r[field]].append(r)
    return [tally(k, v) for k, v in sorted(parts.items())]


def summarize():
    rows = read(HERE / "paired.csv")
    assert len({r["photo"] for r in rows}) == len(rows) == 2650
    for r in rows:
        assert r["remote_names"] == "5" and r["current_names"] in ("0", "3")
        assert bool(r["reason"]) == (r["current_names"] == "0")
        if r["group"] in SCORED:
            assert r["remote_rank"] in TOP | {"4", "5", "miss"}
            assert r["current_rank"] in TOP | {"miss", "hidden"}
            assert (r["current_rank"] == "hidden") == bool(r["reason"])
        else:
            assert not r["remote_rank"] and not r["current_rank"]
    main = [r for r in rows if r["dataset"] != "51"]
    original = [r for r in rows if r["dataset"] == "51"]
    clear = [r for r in main if r["group"] == "clear"]
    controls = [r for r in main if r["group"] not in ("clear", "cropped single")]
    edge = [r for r in main if r["group"] == "cropped single"]
    assert (len(main), len(clear), len(controls), len(edge), len(original)) == (2599, 1124, 1379, 96, 51)
    readers = read(HERE.parent / "scout-second-review/blind-ratings.csv")

    def both(r):
        rating = readers[int(r["n"]) - 1]
        assert rating["n"] == r["n"]
        return rating["preview"] == "clear"

    subsets = [tally("all clear", clear), *bucket(clear, "dataset")]
    subsets.extend(
        [
            tally("1332 both clear", [r for r in clear if r["dataset"] == "1332" and both(r)]),
            tally(
                "1332 Oxford", [r for r in clear if r["dataset"] == "1332" and r["photo"].startswith("pet-")]
            ),
            tally(
                "1332 ImageNetV2",
                [r for r in clear if r["dataset"] == "1332" and r["photo"].startswith("inv2-")],
            ),
            tally("original supported", [r for r in original if r["group"] == "original supported"]),
        ]
    )
    save("clear.csv", subsets)
    save("hidden-clear.csv", bucket([r for r in clear if r["reason"]], "reason"))
    save(
        "controls.csv",
        [
            tally("all should hide", controls),
            *bucket(controls, "dataset"),
            *bucket(controls, "group"),
            tally("cropped singles, unscored", edge),
            tally(
                "original remainder, unscored", [r for r in original if r["group"] != "original supported"]
            ),
        ],
    )
    save("breeds.csv", bucket(clear, "reference"))
    blocks = []
    for field in ("reason", "breed_check"):
        for value in sorted({r[field] for r in main if r[field]}):
            subset = [r for r in main if r[field] == value]
            good = [r for r in subset if r["group"] == "clear"]
            excluded = [r for r in subset if r["group"] not in ("clear", "cropped single")]
            blocks.append(
                dict(
                    breakdown=field,
                    category=value,
                    clear=len(good),
                    clear_old_hit=sum(r["remote_rank"] in TOP for r in good),
                    should_hide=len(excluded),
                    unsupported=sum(r["group"] == "unsupported" for r in excluded),
                    limited=sum(r["group"] == "limited" for r in excluded),
                    groups=sum(r["group"] in ("group", "cropped group") for r in excluded),
                    unscored=len(subset) - len(good) - len(excluded),
                )
            )
    save("rejections.csv", blocks)


if __name__ == "__main__":
    summarize()
