
from pathlib import Path
import pandas as pd


# ==========================================
# 1. PROJECT PATHS
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_PATH = PROJECT_ROOT / "data" / "properties.csv"

OUTPUT_PATH = (
    PROJECT_ROOT / "data" / "processed" / "properties_clean.csv"
)


# ==========================================
# 2. EXPECTED DATASET COLUMNS
# ==========================================

REQUIRED_COLUMNS = [
    "slug",
    "name",
    "owner_ref",
    "city",
    "state",
    "locality",
    "property_type",
    "description",
    "price_per_night",
    "cleaning_fee",
    "platform_fee",
    "max_guests",
    "bedrooms",
    "bathrooms",
    "amenities",
    "image_url",
    "check_in_time",
    "check_out_time",
    "cancellation_policy",
    "listing_status",
    "is_active",
    "owner_identity_status",
    "contact_status",
    "address_status",
    "photo_review_status",
    "last_verified_at",
    "step_free_entrance",
    "lift_available",
    "wheelchair_accessible_room",
    "accessible_bathroom",
    "accessible_parking"
]


# ==========================================
# 3. VALID VALUES
# ==========================================

LISTING_STATUSES = {
    "draft", "pending", "approved", "rejected"
}

VERIFICATION_STATUSES = {
    "not_reviewed", "pending", "verified", "rejected"
}

ACCESSIBILITY_VALUES = {
    "yes", "no", "unknown"
}


# ==========================================
# 4. HELPER FUNCTIONS
# ==========================================

def clean_boolean(value):
    """Convert common text values into Python booleans."""

    value = str(value).strip().lower()

    if value in ("true", "1", "yes"):
        return True

    if value in ("false", "0", "no"):
        return False

    raise ValueError(f"Invalid boolean value: {value}")


def clean_amenities(value):
    """Clean and standardize pipe-separated amenities."""

    if pd.isna(value):
        return ""

    amenities = [
        item.strip()
        for item in str(value).split("|")
        if item.strip()
    ]

    # Remove duplicates while preserving their order.
    amenities = list(dict.fromkeys(amenities))

    return "|".join(amenities)


# ==========================================
# 5. MAIN CLEANING FUNCTION
# ==========================================

def clean_properties():

    print("\n========== LOCALSTAY DATA CLEANING ==========")

    # Check whether the original file exists.
    if not INPUT_PATH.exists():
        raise FileNotFoundError(
            f"Original dataset not found: {INPUT_PATH}"
        )

    # Load the original dataset.
    df = pd.read_csv(INPUT_PATH)

    print("\nOriginal dataset shape:", df.shape)

    if df.empty:
        raise ValueError("Original dataset is empty.")

    # ======================================
    # 6. CHECK REQUIRED COLUMNS
    # ======================================

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    # Keep columns in the expected order.
    df = df[REQUIRED_COLUMNS].copy()

    # ======================================
    # 7. CLEAN TEXT COLUMNS
    # ======================================

    text_columns = [
        "slug",
        "name",
        "owner_ref",
        "city",
        "state",
        "locality",
        "property_type",
        "description",
        "amenities",
        "image_url",
        "check_in_time",
        "check_out_time",
        "cancellation_policy",
        "listing_status",
        "owner_identity_status",
        "contact_status",
        "address_status",
        "photo_review_status",
        "step_free_entrance",
        "lift_available",
        "wheelchair_accessible_room",
        "accessible_bathroom",
        "accessible_parking"
    ]

    for col in text_columns:
        df[col] = df[col].astype("string").str.strip()

    # Standardize status values.
    status_columns = [
        "listing_status",
        "owner_identity_status",
        "contact_status",
        "address_status",
        "photo_review_status",
        "step_free_entrance",
        "lift_available",
        "wheelchair_accessible_room",
        "accessible_bathroom",
        "accessible_parking"
    ]

    for col in status_columns:
        df[col] = df[col].str.lower()

    # Optional image URLs can remain missing.
    df["image_url"] = df["image_url"].replace("", pd.NA)

    # ======================================
    # 8. CHECK MISSING REQUIRED VALUES
    # ======================================

    optional_columns = {
        "image_url",
        "last_verified_at"
    }

    required_data_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in optional_columns
    ]

    for col in required_data_columns:

        missing = df[col].isna() | df[col].eq("")

        if missing.any():
            raise ValueError(
                f"Missing required values in {col}: "
                f"{int(missing.sum())} rows"
            )

    # ======================================
    # 9. CLEAN NUMERIC COLUMNS
    # ======================================

    numeric_columns = [
        "price_per_night",
        "cleaning_fee",
        "platform_fee",
        "max_guests",
        "bedrooms",
        "bathrooms"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="raise"
        )

    if (df["price_per_night"] <= 0).any():
        raise ValueError("Property prices must be greater than zero.")

    if (df["cleaning_fee"] < 0).any():
        raise ValueError("Cleaning fees cannot be negative.")

    if (df["platform_fee"] < 0).any():
        raise ValueError("Platform fees cannot be negative.")

    if (df["max_guests"] <= 0).any():
        raise ValueError("Maximum guest capacity must be positive.")

    if (df["bedrooms"] < 0).any():
        raise ValueError("Bedrooms cannot be negative.")

    if (df["bathrooms"] < 0).any():
        raise ValueError("Bathrooms cannot be negative.")

    # Room counts and guest capacity must be whole numbers.
    integer_columns = [
        "max_guests",
        "bedrooms",
        "bathrooms"
    ]

    for col in integer_columns:

        if (df[col] % 1 != 0).any():
            raise ValueError(
                f"{col} must contain whole numbers."
            )

        df[col] = df[col].astype("int64")

    # ======================================
    # 10. CLEAN BOOLEAN COLUMN
    # ======================================

    df["is_active"] = df["is_active"].apply(clean_boolean)

    # ======================================
    # 11. CLEAN AMENITIES
    # ======================================

    df["amenities"] = df["amenities"].apply(clean_amenities)

    if (df["amenities"] == "").any():
        raise ValueError("Some properties have no amenities.")

    # ======================================
    # 12. VALIDATE TIME COLUMNS
    # ======================================

    for col in ["check_in_time", "check_out_time"]:

        valid_time = df[col].str.fullmatch(
            r"(?:[01]\d|2[0-3]):[0-5]\d"
        )

        if not valid_time.fillna(False).all():
            raise ValueError(
                f"Invalid time values found in {col}."
            )

    # ======================================
    # 13. VALIDATE LISTING STATUSES
    # ======================================

    invalid_listing_statuses = (
        set(df["listing_status"].dropna())
        - LISTING_STATUSES
    )

    if invalid_listing_statuses:
        raise ValueError(
            f"Invalid listing statuses: {invalid_listing_statuses}"
        )

    # ======================================
    # 14. VALIDATE VERIFICATION STATUSES
    # ======================================

    verification_columns = [
        "owner_identity_status",
        "contact_status",
        "address_status",
        "photo_review_status"
    ]

    for col in verification_columns:

        invalid = (
            set(df[col].dropna())
            - VERIFICATION_STATUSES
        )

        if invalid:
            raise ValueError(
                f"Invalid values in {col}: {invalid}"
            )

    # ======================================
    # 15. VALIDATE ACCESSIBILITY VALUES
    # ======================================

    accessibility_columns = [
        "step_free_entrance",
        "lift_available",
        "wheelchair_accessible_room",
        "accessible_bathroom",
        "accessible_parking"
    ]

    for col in accessibility_columns:

        invalid = (
            set(df[col].dropna())
            - ACCESSIBILITY_VALUES
        )

        if invalid:
            raise ValueError(
                f"Invalid accessibility values in {col}: {invalid}"
            )

    # ======================================
    # 16. CLEAN VERIFICATION DATES
    # ======================================

    original_dates = df["last_verified_at"].copy()

    parsed_dates = pd.to_datetime(
        original_dates,
        errors="coerce"
    )

    invalid_dates = (
        original_dates.notna()
        & parsed_dates.isna()
    )

    if invalid_dates.any():
        raise ValueError(
            "Invalid dates found in last_verified_at."
        )

    df["last_verified_at"] = parsed_dates

    # ======================================
    # 17. CHECK DUPLICATE PROPERTY SLUGS
    # ======================================

    duplicate_slugs = df[df["slug"].duplicated()]

    if not duplicate_slugs.empty:
        raise ValueError(
            "Duplicate property slugs found: "
            f"{duplicate_slugs['slug'].tolist()}"
        )

    # ======================================
    # 18. SAVE CLEANED DATASET
    # ======================================

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Save to a temporary file first.
    # This avoids replacing the output with a partial file.
    temporary_path = OUTPUT_PATH.with_name(
        "properties_clean.tmp"
    )

    df.to_csv(
        temporary_path,
        index=False
    )

    temporary_path.replace(OUTPUT_PATH)

    # ======================================
    # 19. FINAL REPORT
    # ======================================

    print("\nData cleaning completed successfully!")

    print("\nOriginal rows:", len(df))
    print("Cleaned rows:", len(df))
    print("Total columns:", len(df.columns))

    print("\nMissing values:")
    print(df.isna().sum())

    print("\nDuplicate slugs:", df["slug"].duplicated().sum())

    print("\nCleaned dataset preview:")
    print(df.head(3).to_string(index=False))

    print("\nSaved cleaned dataset to:")
    print(OUTPUT_PATH)


# ==========================================
# 20. PROGRAM ENTRY POINT
# ==========================================

if __name__ == "__main__":
    clean_properties()
