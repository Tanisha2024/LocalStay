
import hashlib
import io
import re
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.models import Property, PropertyEvidence

from backend.ai.staytrust_schemas import (
    StayTrustAnalysisResponse,
    StayTrustIssue,
)


# Same private storage folder used by the existing StayTrust upload system.
EVIDENCE_STORAGE_DIR = (
    Path.home()
    / ".localstay"
    / "private_storage"
    / "property_evidence"
)

EVIDENCE_CATEGORIES = [
    "owner_identity",
    "contact",
    "address",
    "property_photo",
]

# Minimum image dimensions for this initial quality check.
MIN_IMAGE_WIDTH = 600
MIN_IMAGE_HEIGHT = 400

CATEGORY_KEYWORDS = {
    "owner_identity": [
        "aadhaar",
        "aadhar",
        "passport",
        "driving licence",
        "driving license",
        "voter id",
        "voter identity",
        "pan card",
        "identity card",
        "proof of identity",
        "uidai",
    ],
    "contact": [
        "contact number",
        "mobile number",
        "phone number",
        "telephone number",
        "email address",
        "subscriber details",
        "mobile bill",
        "telephone bill",
    ],
    "address": [
        "electricity bill",
        "water bill",
        "property tax",
        "municipal tax",
        "rent agreement",
        "lease agreement",
        "sale deed",
        "property address",
        "service address",
        "utility bill",
    ],
}


def _add_issue(
    issues: list,
    code: str,
    severity: str,
    message: str,
):
    """Append a structured issue to the analysis."""

    issues.append(
        StayTrustIssue(
            code=code,
            severity=severity,
            message=message,
        )
    )


def _safe_evidence_path(storage_key: str) -> Path:
    """
    Resolve an evidence file inside the private storage folder.
    Reject path traversal or invalid storage keys.
    """

    storage_root = EVIDENCE_STORAGE_DIR.resolve()

    if Path(storage_key).name != storage_key:
        raise ValueError("Invalid evidence storage reference.")

    file_path = (storage_root / storage_key).resolve()

    if file_path.parent != storage_root:
        raise ValueError("Evidence path is outside private storage.")

    return file_path


def _extract_pdf_text(content: bytes) -> tuple[str, str]:
    """
    Extract text locally from a digital PDF.

    Returns:
        extracted text
        readability status
    """

    try:
        reader = PdfReader(io.BytesIO(content), strict=False)

        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
            except Exception:
                decrypted = 0

            if not decrypted:
                return "", "unreadable"

        page_texts = []

        for page in reader.pages:
            page_texts.append(page.extract_text() or "")

        extracted_text = "\n".join(page_texts).strip()

        if not extracted_text:
            return "", "scanned_or_no_text"

        if len(extracted_text) < 30:
            return extracted_text, "scanned_or_no_text"

        return extracted_text, "readable"

    except Exception:
        return "", "unreadable"


def _inspect_image(content: bytes) -> tuple[str, str]:
    """
    Inspect an image locally without uploading or sending it elsewhere.

    Returns:
        empty text (no OCR is performed)
        readability status
    """

    try:
        with Image.open(io.BytesIO(content)) as image:
            image.verify()

        with Image.open(io.BytesIO(content)) as image:
            width, height = image.size

        if (
            width < MIN_IMAGE_WIDTH
            or height < MIN_IMAGE_HEIGHT
        ):
            return "", "low_quality"

        return "", "readable"

    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombError,
    ):
        return "", "unreadable"


def _normalise_text(value: str) -> str:
    """Convert text to lowercase searchable words."""

    value = value.lower()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    value = re.sub(r"\s+", " ", value)

    return value.strip()


def _suggest_category(
    extracted_text: str,
) -> str | None:
    """
    Suggest a category using local document keywords.

    This is a screening heuristic, not document authentication.
    """

    if not extracted_text:
        return None

    searchable_text = _normalise_text(extracted_text)

    category_scores = {}

    for category, keywords in CATEGORY_KEYWORDS.items():

        score = sum(
            1
            for keyword in keywords
            if _normalise_text(keyword) in searchable_text
        )

        category_scores[category] = score

    highest_score = max(category_scores.values(), default=0)

    if highest_score == 0:
        return None

    top_categories = [
        category
        for category, score in category_scores.items()
        if score == highest_score
    ]

    # Avoid guessing when two categories have equal evidence.
    if len(top_categories) != 1:
        return None

    return top_categories[0]


def _find_duplicate_evidence(
    db: Session,
    evidence: PropertyEvidence,
    target_hash: str,
) -> list[int]:
    """
    Find exact duplicate files submitted for the same property.
    """

    other_records = db.scalars(
        select(PropertyEvidence).where(
            PropertyEvidence.property_id == evidence.property_id,
            PropertyEvidence.id != evidence.id,
        )
    ).all()

    duplicate_ids = []

    for other in other_records:

        try:
            other_path = _safe_evidence_path(
                other.storage_key
            )

            if not other_path.is_file():
                continue

            other_hash = hashlib.sha256(
                other_path.read_bytes()
            ).hexdigest()

            if other_hash == target_hash:
                duplicate_ids.append(other.id)

        except (OSError, ValueError):
            continue

    return duplicate_ids


def _find_missing_categories(
    evidence_records: list[PropertyEvidence],
) -> list[str]:
    """
    Categories with no pending or verified evidence submission.

    Rejected-only categories require a new submission.
    """

    submitted_categories = {
        item.evidence_type
        for item in evidence_records
        if item.review_status in {"pending", "verified"}
    }

    return [
        category
        for category in EVIDENCE_CATEGORIES
        if category not in submitted_categories
    ]


def _check_address_consistency(
    extracted_text: str,
    property_record: Property,
) -> str | None:
    """
    Check whether digital address-document text visibly contains
    any recorded property location component.

    Absence is a manual-review flag, not proof of mismatch.
    """

    if not extracted_text:
        return None

    searchable_text = _normalise_text(extracted_text)

    location_parts = [
        property_record.locality,
        property_record.city,
        property_record.state,
    ]

    recorded_parts = [
        _normalise_text(part)
        for part in location_parts
        if part and len(_normalise_text(part)) >= 3
    ]

    if not recorded_parts:
        return None

    matched_parts = [
        part
        for part in recorded_parts
        if part in searchable_text
    ]

    if not matched_parts:
        return (
            "The extracted document text does not visibly contain "
            "the recorded property locality, city or state. "
            "Manually compare the complete address."
        )

    return None


def generate_staytrust_analysis(
    db: Session,
    evidence_id: int,
) -> StayTrustAnalysisResponse:
    """
    Analyse one evidence submission for an administrator.

    This function only reads files and database records.
    It never changes verification or listing status.
    """

    # 1. Find the evidence record.
    evidence = db.get(
        PropertyEvidence,
        evidence_id,
    )

    if evidence is None:
        raise LookupError("Evidence record not found.")

    # 2. Find its associated property.
    property_record = db.get(
        Property,
        evidence.property_id,
    )

    if property_record is None:
        raise LookupError("Associated property not found.")

    issues = []
    inconsistency_flags = []

    suggested_category = None
    extracted_text = ""

    # 3. Read the document from private storage.
    try:
        file_path = _safe_evidence_path(
            evidence.storage_key
        )

        if not file_path.is_file():
            raise FileNotFoundError

        content = file_path.read_bytes()

    except (OSError, ValueError):

        _add_issue(
            issues,
            "evidence_file_unavailable",
            "high",
            "The stored evidence file could not be accessed. "
            "Check the private storage record.",
        )

        return StayTrustAnalysisResponse(
            evidence_id=evidence.id,
            property_id=property_record.id,
            property_name=property_record.name,
            uploaded_category=evidence.evidence_type,
            category_assessment="not_assessable",
            readability_status="unreadable",
            missing_categories=_find_missing_categories(
                db.scalars(
                    select(PropertyEvidence).where(
                        PropertyEvidence.property_id
                        == property_record.id
                    )
                ).all()
            ),
            issues=issues,
            inconsistency_flags=[],
            summary=(
                "The evidence file could not be accessed. "
                "Manual administrator review is required."
            ),
        )

    # 4. Create a SHA-256 fingerprint.
    target_hash = hashlib.sha256(content).hexdigest()

    # 5. Inspect the file locally.
    if evidence.content_type == "application/pdf":

        extracted_text, readability_status = (
            _extract_pdf_text(content)
        )

    elif evidence.content_type in {
        "image/jpeg",
        "image/png",
        "image/webp",
    }:

        extracted_text, readability_status = (
            _inspect_image(content)
        )

    else:

        readability_status = "not_assessable"

    if readability_status == "unreadable":

        _add_issue(
            issues,
            "unreadable_evidence",
            "high",
            "The uploaded file could not be read by the local "
            "inspection library. Ask the host for a clearer file.",
        )

    elif readability_status == "low_quality":

        _add_issue(
            issues,
            "low_image_resolution",
            "warning",
            "The image resolution is below the configured "
            "minimum. Request a clearer image.",
        )

    elif readability_status == "scanned_or_no_text":

        _add_issue(
            issues,
            "pdf_without_extractable_text",
            "info",
            "No sufficient digital text was extracted. The PDF "
            "may be scanned or image-based. Manual visual review "
            "is required because OCR is not enabled.",
        )

    # 6. Infer a category only from extracted digital PDF text.
    suggested_category = _suggest_category(
        extracted_text
    )

    if evidence.content_type != "application/pdf":
        category_assessment = "uncertain"

    elif readability_status == "unreadable":
        category_assessment = "not_assessable"

    elif readability_status != "readable":
        category_assessment = "uncertain"

    elif suggested_category is None:
        category_assessment = "uncertain"

    elif suggested_category == evidence.evidence_type:
        category_assessment = "matches"

    else:
        category_assessment = "possible_mismatch"

        _add_issue(
            issues,
            "possible_category_mismatch",
            "warning",
            (
                "The document keywords suggest "
                f"'{suggested_category}', but it was uploaded "
                f"under '{evidence.evidence_type}'. "
                "Please verify the category manually."
            ),
        )

    # 7. Check for exact duplicate files for this property.
    duplicate_ids = _find_duplicate_evidence(
        db,
        evidence,
        target_hash,
    )

    if duplicate_ids:

        _add_issue(
            issues,
            "duplicate_evidence",
            "warning",
            (
                "An identical file was already submitted "
                f"under evidence record(s): {duplicate_ids}."
            ),
        )

    # 8. Find missing evidence categories.
    property_evidence = db.scalars(
        select(PropertyEvidence).where(
            PropertyEvidence.property_id == property_record.id
        )
    ).all()

    missing_categories = _find_missing_categories(
        property_evidence
    )

    for category in missing_categories:

        _add_issue(
            issues,
            "missing_evidence_category",
            "info",
            f"No pending or verified submission exists for '{category}'.",
        )

    # 9. Check address evidence against recorded property location.
    if evidence.evidence_type == "address":

        address_flag = _check_address_consistency(
            extracted_text,
            property_record,
        )

        if address_flag:

            inconsistency_flags.append(address_flag)

            _add_issue(
                issues,
                "address_requires_manual_comparison",
                "warning",
                address_flag,
            )

    # 10. Build a factual summary.
    if issues:

        summary = (
            f"Analysis identified {len(issues)} item(s) "
            "for administrator review. These are screening "
            "signals, not verification decisions."
        )

    else:

        summary = (
            "No automated screening issues were detected. "
            "The evidence still requires administrator review."
        )

    return StayTrustAnalysisResponse(
        evidence_id=evidence.id,
        property_id=property_record.id,
        property_name=property_record.name,
        uploaded_category=evidence.evidence_type,
        suggested_category=suggested_category,
        category_assessment=category_assessment,
        readability_status=readability_status,
        duplicate_evidence_ids=duplicate_ids,
        missing_categories=missing_categories,
        inconsistency_flags=inconsistency_flags,
        issues=issues,
        manual_review_required=True,
        summary=summary,
    )
