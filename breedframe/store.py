import json
import os
import uuid
import math
import shutil
from pathlib import Path

from PIL import Image

from .config import DATA, MAX_PHOTOS, ACTION_BUDGET
from .contracts import RegionSelection
from .evidence import build_report
from .images import normalize_image
from .presentation import describe_assessment

REGION_ID = "region-1"


def _reject_link(path):
    if path.is_symlink():
        raise ValueError("Linked case files and directories are not supported.")
    return path


def _photo(case, photo_id):
    # Use the same numbering as add_photo, even if saved metadata has been edited.
    for index, photo in enumerate(case["photos"], start=1):
        name = f"photo-{index}"
        if photo_id == name and photo["id"] == name:
            return name, photo
    raise ValueError("Unknown photo ID")


class Store:
    def __init__(self, root=DATA):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)

    def directory(self, case_id):
        try:
            name = uuid.UUID(hex=case_id).hex
        except (ValueError, AttributeError, TypeError):
            raise ValueError("Invalid case ID") from None
        if name != case_id:
            raise ValueError("Invalid case ID")
        return _reject_link(self.root / name)

    def case_files(self):
        for directory in self.root.iterdir():
            if directory.is_symlink() or not directory.is_dir():
                continue
            path = directory / "case.json"
            if not path.is_symlink() and path.is_file():
                yield path

    def save(self, case):
        directory = self.directory(case["id"])
        directory.mkdir(exist_ok=True, mode=0o700)
        target = directory / "case.json"
        temp = _reject_link(directory / "case.tmp")
        temp.write_text(json.dumps(case, indent=2))
        temp.chmod(0o600)
        os.replace(temp, target)

    def load(self, case_id):
        path = _reject_link(self.directory(case_id) / "case.json")
        case = json.loads(path.read_text())
        if case["id"] != case_id:
            raise ValueError("Case identifier does not match its saved directory.")
        return case

    def create(self, raw):
        case = dict(
            id=uuid.uuid4().hex,
            status="new",
            photos=[],
            events=[],
            attempts={},
            report=None,
            request=None,
            runs=[],
            mode="agent",
            version=2,
        )
        return self.add_photo(case, raw)

    def add_photo(self, case, raw):
        if case["status"] not in {"new", "awaiting_photo", "incomplete", "complete"}:
            raise ValueError("This case is not accepting another photo.")
        if len(case["photos"]) >= MAX_PHOTOS:
            raise ValueError("This case already has three photos.")
        normalized, metadata = normalize_image(raw)
        if any(p["sha256"] == metadata["sha256"] for p in case["photos"]):
            raise ValueError("This is the same image. Add a different photo to supply new evidence.")
        photo_id = f"photo-{len(case['photos']) + 1}"
        directory = self.directory(case["id"])
        directory.mkdir(exist_ok=True, mode=0o700)
        target = _reject_link(directory / f"{photo_id}.png")
        target.write_bytes(normalized)
        target.chmod(0o600)
        case["photos"].append(dict(id=photo_id, **metadata))
        case.pop("baseline", None)
        case["attempts"][photo_id] = 0
        case["status"] = "ready"
        case["request"] = None
        self.archive_report(case)
        case.pop("followup_unavailable", None)
        self.save(case)
        return case

    def archive_report(self, case):
        if case.get("report"):
            case.setdefault("report_history", []).append(case["report"])
        case["report"] = None

    def review_subject(self, case, review):
        """Confirm or undo a borderline subject check without running either model."""
        self.require_stopped(case)
        assessment = describe_assessment(case)
        if (
            case["photos"][-1]["id"] != review.photo_id
            or assessment["review_result_id"] != review.result_id
            or assessment["subject_confirmed"] == review.clear
        ):
            raise ValueError("This subject check is no longer available for that result.")
        case["events"].append(
            dict(
                id=len(case["events"]) + 1,
                kind="user_action",
                photo_id=review.photo_id,
                status="ok",
                input=review.model_dump(),
                output=dict(action="review_subject", result_id=review.result_id, clear=review.clear),
            )
        )
        self.save(case)
        return case

    def finish_partial(self, case):
        if case["status"] not in {"awaiting_photo", "incomplete", "complete"}:
            raise ValueError("Wait for the current operation to stop.")
        self.archive_report(case)
        case["report"] = build_report(case, completed_by="user")
        case["request"] = None
        case["followup_unavailable"] = True
        case["status"] = "complete"
        case["events"].append(
            dict(
                id=len(case["events"]) + 1,
                kind="user_action",
                status="ok",
                photo_id=case["photos"][-1]["id"],
                output={"action": "finish_partial", "reason": "No additional photo supplied."},
            )
        )
        self.save(case)
        return case

    def retry(self, case):
        if case["status"] != "incomplete":
            raise ValueError("Only interrupted cases can be retried.")
        if case["attempts"][case["photos"][-1]["id"]] >= ACTION_BUDGET:
            raise ValueError(
                "This photo's action budget is exhausted. Add a photo or finish a partial report."
            )
        case["status"] = "ready"
        case["events"].append(
            dict(
                id=len(case["events"]) + 1,
                kind="user_action",
                status="ok",
                photo_id=case["photos"][-1]["id"],
                output={"action": "retry", "budget_reset": False},
            )
        )
        self.save(case)
        return case

    def add_region(self, case, selection):
        args = RegionSelection.model_validate(selection)
        if case["status"] not in {"awaiting_photo", "complete", "incomplete"}:
            raise ValueError("Wait for the current operation to stop before selecting a region.")
        photo = case["photos"][-1]
        if args.photo_id != photo["id"] or photo.get("regions"):
            raise ValueError("Select one region on the current photo only.")
        if case["attempts"][photo["id"]] > ACTION_BUDGET - 2:
            raise ValueError("At least two actions must remain to investigate a region and finish.")
        if args.left >= args.right or args.top >= args.bottom:
            raise ValueError("Select a rectangle with positive width and height.")
        bounds = (
            math.floor(args.left * photo["width"]),
            math.floor(args.top * photo["height"]),
            math.ceil(args.right * photo["width"]),
            math.ceil(args.bottom * photo["height"]),
        )
        if bounds[2] - bounds[0] < 16 or bounds[3] - bounds[1] < 16:
            raise ValueError("Select a region at least 16 pixels wide and high.")
        if bounds == (0, 0, photo["width"], photo["height"]):
            raise ValueError("The whole photo is already available. Select a smaller region.")
        source = self.photo_path(case, photo["id"])
        path = _reject_link(source.with_name(f"{source.stem}-{REGION_ID}.png"))
        with Image.open(source) as image:
            image.crop(bounds).save(path)
        path.chmod(0o600)
        region = dict(
            id=REGION_ID,
            source="user_selection",
            parent_photo_id=photo["id"],
            bounds=list(bounds),
            normalized_bounds=[args.left, args.top, args.right, args.bottom],
        )
        photo["regions"] = [region]
        case.pop("baseline", None)
        self.archive_report(case)
        case["events"].append(
            dict(
                id=len(case["events"]) + 1,
                kind="user_region",
                photo_id=photo["id"],
                status="ok",
                input=selection,
                output=region,
            )
        )
        case["status"], case["request"] = "ready", None
        self.save(case)
        return case

    def region_path(self, case, photo_id, region_id):
        name, photo = _photo(case, photo_id)
        if region_id != REGION_ID or not any(r["id"] == REGION_ID for r in photo.get("regions", [])):
            raise ValueError("Unknown user-selected region.")
        return _reject_link(self.directory(case["id"]) / f"{name}-{REGION_ID}.png")

    def delete(self, case):
        self.require_stopped(case)
        shutil.rmtree(self.directory(case["id"]))

    @staticmethod
    def require_stopped(case):
        if case["status"] in {"ready", "running"} or case.get("baseline", {}).get("status") == "running":
            raise ValueError("Stop the current operation before deleting the case.")

    def clear(self):
        cases = []
        for path in self.case_files():
            case = self.load(path.parent.name)
            self.require_stopped(case)
            cases.append(case)
        # Validate every case before deleting any, including cases beyond the UI's recent list.
        for case in cases:
            self.delete(case)
        return len(cases)

    def photo_path(self, case, photo_id):
        name, _ = _photo(case, photo_id)
        return _reject_link(self.directory(case["id"]) / f"{name}.png")

    def recover(self):
        for target in self.case_files():
            case = self.load(target.parent.name)
            if case.get("baseline", {}).get("status") == "running":
                case["baseline"] = {
                    "status": "failed",
                    "error": "Application restarted during baseline inference.",
                }
                self.save(case)
            if case["status"] in {"running", "ready"}:
                for event in case["events"]:
                    if event.get("status") == "running":
                        event["status"] = "error"
                        event["output"] = {
                            "error": "Execution interrupted by application restart; result not recorded."
                        }
                case["status"] = "incomplete"
                case["stop_reason"] = (
                    "Application restarted before this assessment finished. Prior results retained."
                )
                self.save(case)
