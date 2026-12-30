"""Mechanical comparisons of recorded observations. No generated visual claims."""

from .config import MAX_PHOTOS
from .dog_count import counter_issue
from .screening import screen_issue
from .subjects import MIN_LANDMARK, MIN_TENTATIVE_DOG_SCORE, STRONG_LANDMARK, clear_detection, single_subject
from .suggestions import breed_key, supported_breed, usable_suggestions

MIN_SCORE = 0.5
MIN_MARGIN = 0.15
RANK_TOOLS = {"classify_breed", "classify_region"}


REASON_TEXT = {
    "low_resolution": "The image has too few pixels for a useful breed comparison.",
    "exposure": "The measured brightness suggests lost image detail.",
    "low_detail": "The photo has little visible detail.",
    "subject_low_resolution": "The possible dog occupies too few source pixels for a reliable comparison.",
    "subject_exposure": "The area around the possible dog looks very dark or bright.",
    "subject_low_detail": "The area around the possible dog has little visible detail.",
    "face_exposure": "The lighting makes the dog’s face hard to see.",
    "face_unverified": "Scout couldn’t see one dog’s face clearly enough.",
    "breed_uncertain": "The models don’t have enough evidence for a reliable list. This breed may be outside Scout’s coverage.",
    "small_subject": "The possible dog takes up a small part of the frame.",
    "no_dog_detected": "Scout couldn’t verify one clear dog in this view.",
    "multiple_dogs": "The local detector found more than one possible dog.",
    "ambiguous_scores": "The leading classifier scores are close or weak.",
    "insufficient_evidence": "The available measurements do not establish a reliable visual match.",
    "conflicting_views": "The recorded views disagree on the leading class.",
}


def successful(case, tool=None):
    return [
        e
        for e in case["events"]
        if e.get("kind") == "tool" and e["status"] == "ok" and (tool is None or e["tool"] == tool)
    ]


def weak(output):
    return (
        not output["candidates"]
        or output["candidates"][0]["score"] < MIN_SCORE
        or output["margin"] < MIN_MARGIN
    )


def recovered_subject(detection):
    """A second detection or a lighting recovery can only yield a tentative list."""
    face = detection.get("face", {})
    return bool(
        detection.get("retry_reason") or face.get("contrast_recovered") or face.get("dark_detail_recovered")
    )


def ranking_issue(output, detection):
    """Apply the same checks before storing a new ranking and when reopening it."""
    if output.get("withheld_reason") in {
        "no_dog_detected",
        "breed_uncertain",
        "face_unverified",
        "multiple_dogs",
    }:
        return output["withheld_reason"]
    suggestions = output.get("suggestions")
    if not usable_suggestions(suggestions):
        return "no_dog_detected"
    dog_score = detection.get("dog_score")
    if type(dog_score) not in (float, int) or not MIN_TENTATIVE_DOG_SCORE <= dog_score <= 1:
        return "no_dog_detected"
    face = detection.get("face")
    face_score = face.get("score") if isinstance(face, dict) else None
    if type(face_score) not in (float, int) or not MIN_LANDMARK <= face_score <= 1:
        return "face_unverified"
    if not supported_breed(
        output,
        strong_face=face_score >= STRONG_LANDMARK,
        allow_pair_at_floor=not recovered_subject(detection),
    ):
        return "breed_uncertain"
    if detection.get("screen_required") or "screen" in output or face.get("dark_detail_recovered"):
        if issue := screen_issue(output.get("screen"), face, recovered=recovered_subject(detection)):
            return issue
    if detection.get("count_required") or "dog_count" in output:
        return counter_issue(output.get("dog_count"))
    return None


def compare(case, *, require_subject=True, include_suggestions=True):
    """Only the historical offline replays use the pre-detector comparison."""
    events = successful(case)
    # A user's answer applies only to that exact whole-image or crop ranking.
    reviews = {
        (e["photo_id"], e["output"]["result_id"]): e["output"]["clear"]
        for e in case["events"]
        if e.get("kind") == "user_action"
        and e["status"] == "ok"
        and e["output"].get("action") == "review_subject"
    }
    views, blockers, eligible = [], [], []
    votes = {}
    suggestion_leaders = set()
    for photo in case["photos"]:
        inspection = next(
            (e for e in events if e["photo_id"] == photo["id"] and e["tool"] == "inspect_image"), None
        )
        ranks = [e for e in events if e["photo_id"] == photo["id"] and e["tool"] in RANK_TOOLS]
        flags = inspection["output"]["quality_flags"] if inspection else []
        view = dict(
            photo_id=photo["id"],
            inspection_event_id=inspection["id"] if inspection else None,
            quality_flags=flags,
            detection=inspection["output"].get("detection") if inspection else None,
            rankings=[],
            leading_class_ids=[],
        )
        for event in ranks:
            output = event["output"]
            region = event["tool"] == "classify_region"
            own_flags = output.get("quality_flags", flags) if region else flags
            detection = output.get("region_inspection", {}).get("detection") if region else view["detection"]
            if require_subject and not single_subject(detection) and not own_flags:
                own_flags = ["subject_unchecked"]
            # Older cases only contain ViT evidence. A failed or non-dog ResNet
            # result in a new case must never fall back to the ViT's guesses.
            suggestions = output.get("suggestions")
            has_suggestions = usable_suggestions(suggestions)
            # Saved pre-landmark cases retain their original confirmation rule.
            checked_face = bool(detection and ("pose_revision" in detection or "face" in detection))
            if checked_face and not own_flags:
                if issue := ranking_issue(output, detection):
                    own_flags = [issue]
            elif "suggestions" in output and not own_flags and not has_suggestions:
                own_flags = ["no_dog_detected"]
            confirmed = reviews.get((photo["id"], event["id"])) is True
            row = dict(
                event_id=event["id"],
                region_id=event.get("input", {}).get("region_id"),
                candidates=[] if own_flags else output["candidates"],
                weak_scores=weak(output),
                quality_flags=own_flags,
                detection=detection,
                subject_confirmed=confirmed,
                needs_confirmation=bool(
                    require_subject
                    and not checked_face
                    and not own_flags
                    and not confirmed
                    and not clear_detection(detection)
                ),
            )
            if include_suggestions and has_suggestions and not own_flags:
                row["suggestions"] = suggestions
            view["rankings"].append(row)
            # A rejected frame cannot veto a good retake or a user-selected subject.
            if not inspection or own_flags or row["needs_confirmation"]:
                continue
            if has_suggestions:
                suggestion_leaders.add(suggestions["native_top_id"])
            top = output["candidates"][0]
            view["leading_class_ids"].append(top["class_id"])
            # Only a first-pass view meeting the original requirements can
            # support a single-breed headline.
            subject = detection.get("subject", {}) if checked_face else {}
            strong_view = not checked_face or (
                clear_detection(detection)
                and not recovered_subject(detection)
                and min(subject.get("width", 0), subject.get("height", 0)) >= 160
                and breed_key(top) == breed_key(suggestions["candidates"][0])
            )
            if strong_view and not weak(output) and not top.get("unresolved_label", False):
                eligible.append(event["id"])
            for rank, candidate in enumerate(output["candidates"], 1):
                entry = votes.setdefault(
                    candidate["class_id"],
                    dict(
                        class_id=candidate["class_id"],
                        label=candidate["label"],
                        unresolved_label=candidate.get("unresolved_label", False),
                        observations=[],
                    ),
                )
                entry["observations"].append(
                    dict(
                        photo_id=photo["id"],
                        event_id=event["id"],
                        region_id=row["region_id"],
                        rank=rank,
                        score=candidate["score"],
                    )
                )
        view["leading_class_ids"] = sorted(set(view["leading_class_ids"]))
        views.append(view)
    ranked_views = [v for v in views if v["leading_class_ids"]]
    leaders = {i for v in ranked_views for i in v["leading_class_ids"]}
    relation = "no_ranking" if not ranked_views else "single_photo"
    # Class IDs are model-specific. A leader change within either model
    # blocks the assessment. Never count the second model as another vote.
    if len(leaders) > 1 or len(suggestion_leaders) > 1:
        relation = "disagreement"
        blockers.append("Recorded rankings disagree on the leading class, including any region comparisons.")
    elif len(ranked_views) > 1:
        relation = "agreement"
    current = views[-1]
    selections = case["photos"][-1].get("regions", [])
    current_ids = {
        r["event_id"] for r in current["rankings"] if not selections or r["region_id"] == selections[-1]["id"]
    }
    eligible = [i for i in eligible if i in current_ids]
    if not current["inspection_event_id"]:
        blockers.append("The current photo has not been inspected.")
    if not current["rankings"]:
        blockers.append("The current photo has no classifier result.")
    elif any(r["event_id"] in current_ids and r["needs_confirmation"] for r in current["rankings"]):
        blockers.append("The current view needs confirmation of a single clear dog.")
    elif not eligible and any(
        r["event_id"] in current_ids and r["weak_scores"] and not r["quality_flags"]
        for r in current["rankings"]
    ):
        blockers.append("The breed scores are too low or too close for a single match.")
    elif not eligible:
        blockers.append(
            "Current results have quality concerns, weak scores, or an unresolved published label."
        )
    # A new unclassified user region is evidence still awaiting investigation.
    region_ids = {r["region_id"] for r in current["rankings"]}
    if any(r["id"] not in region_ids for r in case["photos"][-1].get("regions", [])):
        blockers.append("The selected region has not been classified.")
    candidates = []
    for entry in votes.values():
        observations = entry["observations"]
        entry["supporting_photo_ids"] = sorted({o["photo_id"] for o in observations if o["rank"] == 1})
        entry["top5_photo_ids"] = sorted({o["photo_id"] for o in observations})
        entry["rank_sum"] = sum(
            min(o["rank"] for o in observations if o["photo_id"] == p) for p in entry["top5_photo_ids"]
        )
        candidates.append(entry)
    candidates.sort(
        key=lambda c: (
            -len(c["supporting_photo_ids"]),
            -len(c["top5_photo_ids"]),
            c["rank_sum"],
            c["class_id"],
        )
    )
    messages = {
        "no_ranking": "No usable ranking is available for comparison.",
        "single_photo": "Only one photo contributes evidence. Agreement across photos is untested.",
        "agreement": f"The leading class agrees across {len(ranked_views)} photographs. This does not verify breed identity.",
        "disagreement": "The leading class changes across recorded views. The assessment remains inconclusive.",
    }
    return dict(
        version=2,
        relation=relation,
        summary=messages[relation],
        views=views,
        ranked_photo_count=len(ranked_views),
        candidates=candidates[:5],
        blockers=blockers,
        report_eligible_ids=eligible if not blockers else [],
        policy_note="A single match also requires a ViT score of at least 0.5 and a lead of at least 0.15. These thresholds are uncalibrated.",
        aggregation="Order by distinct-photo leading votes, then top-five appearances, then summed best ranks. Never average raw scores. Crops share their parent photo's vote.",
    )


def request_reasons(case, comparison=None):
    if len(case["photos"]) >= MAX_PHOTOS or case.get("followup_unavailable"):
        return []
    comparison = comparison if comparison is not None else compare(case)
    current = comparison["views"][-1]
    if not current["inspection_event_id"]:
        return []
    flags = current_flags(comparison)
    if "detector_unavailable" in flags:
        return []  # Asking for another photo cannot fix the local installation.
    if flags and "subject_unchecked" not in flags:
        return list(flags)
    if comparison["relation"] == "disagreement":
        return ["conflicting_views"]
    if current["rankings"] and current["rankings"][-1]["weak_scores"]:
        return ["ambiguous_scores"]
    return ["insufficient_evidence"]


def current_flags(comparison):
    view = comparison["views"][-1]
    if view["rankings"]:
        return view["rankings"][-1]["quality_flags"]
    return view["quality_flags"]


def build_report(
    case, outcome="inconclusive", selected_result_id=None, completed_by="agent", *, require_subject=True
):
    from .config import LIMITATIONS

    comparison = compare(case, require_subject=require_subject)
    if outcome == "visual_matches" and selected_result_id not in comparison["report_eligible_ids"]:
        raise ValueError(
            "A visual report requires an eligible current result and no unresolved disagreement."
        )
    if outcome == "inconclusive" and selected_result_id is not None:
        raise ValueError("An inconclusive report must have selected_result_id=null.")
    ids = [e["id"] for e in successful(case) if e["tool"] in RANK_TOOLS | {"inspect_image"}]
    return dict(
        version=2,
        outcome=outcome,
        selected_result_id=selected_result_id,
        completed_by=completed_by,
        evidence_ids=ids,
        candidates=comparison["candidates"] if outcome == "visual_matches" else [],
        comparison=comparison,
        change=comparison["summary"],
        limitations=LIMITATIONS,
        quality_flags=current_flags(comparison),
        uncertainty="Breed identity and dog presence remain unverified by independent evidence.",
    )
