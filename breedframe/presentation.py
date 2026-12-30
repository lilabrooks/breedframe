"""One decision for the browser and readable export. Keep raw rankings opt-in."""

from .evidence import REASON_TEXT, compare, current_flags
from .suggestions import MATCH_LIMIT

SCORE_NOTE = (
    "A model can suggest a breed for an unfamiliar dog or even an object. "
    "Scores are uncalibrated and do not measure ancestry."
)


def display_candidates(ranking):
    if not ranking:
        return []
    return [
        dict(
            **candidate,
            display_label=(candidate["label"][:1].upper() + candidate["label"][1:].replace("_", " "))
            + (" (label incomplete)" if candidate.get("unresolved_label") else ""),
            score_text=f"{candidate['score'] * 100:.1f}%",
        )
        for candidate in ranking["candidates"]
    ]


def describe_assessment(case, comparison=None):
    comparison = comparison if comparison is not None else compare(case)
    view = comparison["views"][-1]
    report = case.get("report") or {}
    status = case.get("status")
    rankings = view["rankings"]
    current = rankings[-1] if rankings else None
    # An unprocessed or failed selection must never inherit the whole-frame result.
    regions = case["photos"][-1].get("regions", [])
    if regions and (not current or current["region_id"] != regions[-1]["id"]):
        current = None
    source = None
    if current:
        source = f"{view['photo_id']} · {current['region_id'] or 'whole photo'} · event {current['event_id']}"
    candidates = display_candidates(current)
    result = dict(
        tag="INCONCLUSIVE",
        photo_rejected=False,
        title="No reliable breed match",
        detail="The available evidence is insufficient to name a breed.",
        context="",
        action=None,
        review_result_id=None,
        subject_confirmed=False,
        source=source,
        candidates=[],
        possible_matches=[],
        guesses=candidates,
        score_note=SCORE_NOTE,
    )
    flags = current_flags(comparison)
    partial = report.get("completed_by") == "user"
    finished = status == "complete" and report.get("outcome") in {"visual_matches", "inconclusive"}
    paused = status == "awaiting_photo" and bool(case.get("request"))
    can_show = (finished or paused) and not partial and bool(view["inspection_event_id"])
    if can_show and not flags and current and current["subject_confirmed"]:
        result.update(review_result_id=current["event_id"], subject_confirmed=True)
    if status in {"ready", "running"}:
        result.update(
            tag="IN PROGRESS",
            title="Checking this view",
            detail="The assessment is still in progress.",
            guesses=[],
            source=None,
        )
    elif status == "incomplete":
        result.update(
            tag="STOPPED",
            title="Assessment interrupted",
            detail="The investigation stopped before a result was ready. Review the activity above.",
        )
    elif regions and not current:
        result.update(detail="There is no classification for the selected area.", action="retake")
    elif flags:
        reason = flags[0]
        result.update(guesses=[], source=None)
        if reason == "subject_unchecked":
            result.update(detail="This saved ranking has no single-dog check.")
        elif reason == "detector_unavailable":
            result.update(
                detail="The local dog detector was unavailable. Dog presence is unverified.",
                context="Check the local detector setup and try again.",
            )
        elif reason == "breed_uncertain":
            result.update(
                detail=REASON_TEXT[reason], context="You can try a different angle.", action="retake"
            )
        else:
            can_select = reason in {"no_dog_detected", "multiple_dogs"} and not regions
            if reason == "multiple_dogs":
                guidance = (
                    "Select just one dog and keep every part of the other dog outside the box, or try another photo."
                    if can_select
                    else "Try a new photo with only one dog in the frame, including at the edges."
                )
            elif can_select:
                guidance = "Mark one dog if you can see it clearly, or use a closer photo with the face and body visible."
            elif reason == "face_unverified":
                guidance = (
                    "Try a photo with one dog facing the camera and nothing blocking its eyes or muzzle."
                )
            elif reason.endswith("exposure"):
                guidance = "Use even light on the dog’s face. Avoid a bright window behind the dog."
            elif reason in {"small_subject", "subject_low_resolution", "low_resolution"}:
                guidance = "Move closer so the dog fills more of the frame. Use the full-resolution photo."
            else:
                guidance = "Try a closer, sharper photo with the face and body in view."
            result.update(
                title="Photo not suitable",
                photo_rejected=True,
                detail=REASON_TEXT.get(reason, "There is a quality concern with this view."),
                context=guidance,
                action="select" if can_select else "retake",
            )
    elif not candidates:
        result.update(detail="The current photo has no classification result.", action="retake")
    elif comparison["relation"] == "disagreement":
        result.update(
            title="The views disagree",
            detail="Different views suggest different breeds. A single match would be misleading.",
            action="retake",
        )
    elif candidates[0].get("unresolved_label"):
        result.update(detail="The model’s leading label is incomplete. It cannot support a breed match.")
    elif can_show and current["needs_confirmation"]:
        result.update(
            title="Is one real dog clearly visible?",
            detail="Scout couldn’t tell for sure. Confirm only if you can see one real dog clearly.",
            context="For a statue, toy, or unclear subject, leave the guesses hidden or try another photo.",
            review_result_id=current["event_id"],
            action="retake",
        )
    elif (
        can_show
        and finished
        and report.get("outcome") == "visual_matches"
        and report.get("selected_result_id") == current["event_id"]
        and current["event_id"] in comparison["report_eligible_ids"]
    ):
        result.update(
            tag="VISUAL MATCH",
            title=f"Top visual match: {candidates[0]['display_label']}",
            detail=f"Model score: {candidates[0]['score_text']}",
            context=comparison["summary"],
            candidates=candidates[:MATCH_LIMIT],
            guesses=candidates if len(candidates) > MATCH_LIMIT else [],
        )
    elif can_show and (paused or report["outcome"] == "inconclusive"):
        # Keep legacy cases readable. New tentative names and opt-in details
        # come from the same ResNet observation on the selected view.
        if "suggestions" in current:
            candidates = display_candidates(current["suggestions"])
            result.update(
                source=f"{source} · ResNet-50",
                guesses=candidates,
                score_note="ResNet-50 ranks 1,000 classes. Only dog breeds are listed. ViT scores govern single matches. "
                + SCORE_NOTE,
            )
        context = "A different angle may help narrow the possibilities."
        if comparison["relation"] == "agreement":
            context = comparison["summary"]
        result.update(
            tag="TENTATIVE",
            title="Possible visual matches",
            detail="Scout can’t identify a single breed reliably. The correct breed may be outside this list.",
            context=context,
            possible_matches=[c["display_label"] for c in candidates[:MATCH_LIMIT]],
        )
    elif current["weak_scores"]:
        result.update(
            detail="The breed scores are low or closely ranked.",
            context="Try a well-lit view with one dog’s face and body in focus. Any guesses are tentative.",
            action="retake",
        )
    if partial:
        result.update(
            tag="PARTIAL ASSESSMENT", context="You saved this case with the available evidence.", action=None
        )
    return result


def allow_direct_comparison(case, assessment):
    """A direct pass uses the whole photo, never a potentially rejected crop or parent."""
    return bool(
        not case["photos"][-1].get("regions") and (assessment["possible_matches"] or assessment["candidates"])
    )
