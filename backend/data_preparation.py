from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns 

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# STEP 3: Locate the properties CSV file

DATA_PATH = PROJECT_ROOT / "data" / "properties.csv"

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Dataset not found:{DATA_PATH}"
    )
properties=pd.read_csv(DATA_PATH)
print("\n==============LOCALSTAY DATASET=============")
print("\n First five records:")
print(properties.head())
print("\nDataset dimensions:")
print(properties.shape)
print("\nColumn names:")
print(properties.columns.tolist())
print("\nData types and non-null counts:")
properties.info()
print("\nMissing values:")
print(properties.isnull().sum())
print("\nDuplicate property slugs:")
print(properties['slug'].duplicated().sum())
print("\nPrice statistics:")
print(properties["price_per_night"].describe())

print("\nProperties by city:")
print(properties["city"].value_counts())

print("\nProperties by category:")
print(properties["property_type"].value_counts())

print("\n========== INSPECTION COMPLETE ==========")

print("\n==========DATA QUALITY VALIDATION ========")
required_columns=[
    'slug',
    'name',
    'owner_ref',
    'city',
    'state',
    'property_type',
    'price_per_night',
    'max_guests',
    'listing_status'
]
missing_columns=[
    column 
    for column in required_columns
    if column not in properties.columns
]
print("\nMissing required columns:")
print(missing_columns)
# 2. Check missing values in critical fields

required_fields = [
    "slug",
    "name",
    "owner_ref",
    "city",
    "price_per_night",
    "max_guests"
]

print("\nMissing values in critical fields:")

print(
    properties[required_fields]
    .isnull()
    .sum()
)


# 3. Check duplicate property identifiers

duplicate_slugs = properties[
    properties["slug"].duplicated(keep=False)
]

print("\nDuplicate property records:")
print(duplicate_slugs[["slug", "name"]])


# 4. Validate nightly prices

invalid_prices = properties[
    properties["price_per_night"] <= 0
]

print("\nInvalid nightly prices:")
print(invalid_prices[["slug", "price_per_night"]])


# 5. Validate additional fees

invalid_fees = properties[
    (properties["cleaning_fee"] < 0) |
    (properties["platform_fee"] < 0)
]

print("\nRecords with invalid fees:")
print(invalid_fees[["slug", "cleaning_fee", "platform_fee"]])


# 6. Validate guest capacity

invalid_capacity = properties[
    properties["max_guests"] <= 0
]

print("\nProperties with invalid guest capacity:")
print(invalid_capacity[["slug", "max_guests"]])


# 7. Validate accessibility status values

accessibility_columns = [
    "step_free_entrance",
    "lift_available",
    "wheelchair_accessible_room",
    "accessible_bathroom",
    "accessible_parking"
]

allowed_accessibility_values = {
    "yes",
    "no",
    "unknown"
}

print("\nInvalid accessibility values:")

for column in accessibility_columns:

    invalid_values = properties[
        ~properties[column]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(allowed_accessibility_values)
    ]

    print(column, ":", len(invalid_values))


# 8. Convert verification date into datetime format

properties["last_verified_at"] = pd.to_datetime(
    properties["last_verified_at"],
    errors="coerce"
)

print("\nVerification date data type:")
print(properties["last_verified_at"].dtype)


print("\n========== VALIDATION COMPLETE ==========")


# ==========================================
# STEP 8: EXPLORATORY DATA ANALYSIS
# PRICE DISTRIBUTION
# ==========================================

print("\n========== PRICE ANALYSIS ==========")

# 1. Calculate price statistics

price_stats = properties["price_per_night"].describe()

print("\nNightly price statistics:")
print(price_stats)


# 2. Calculate mean and median

mean_price = properties["price_per_night"].mean()

median_price = properties["price_per_night"].median()

print("\nAverage nightly price:", mean_price)

print("Median nightly price:", median_price)


# 3. Configure the visualisation style

sns.set_theme(style="whitegrid")


# 4. Create the figure

plt.figure(figsize=(9, 5))


# 5. Draw the price distribution histogram

sns.histplot(
    data=properties,
    x="price_per_night",
    bins=8,
    kde=True
)


# 6. Display the mean and median

plt.axvline(
    mean_price,
    linestyle="--",
    label=f"Mean: INR {mean_price:.0f}"
)

plt.axvline(
    median_price,
    linestyle="-.",
    label=f"Median: INR {median_price:.0f}"
)


# 7. Add chart labels

plt.title("Distribution of Nightly Property Prices")

plt.xlabel("Price per Night (INR)")

plt.ylabel("Number of Properties")

plt.legend()


# 8. Improve chart spacing

plt.tight_layout()


# 9. Save our chart

EDA_DIR = PROJECT_ROOT / "data" / "eda_outputs"

EDA_DIR.mkdir(parents=True, exist_ok=True)

plt.savefig(
    EDA_DIR / "price_distribution.png",
    dpi=150
)


# 10. Display the chart

plt.show()

plt.close()


print("\nPrice distribution analysis complete.")


# ==========================================
# STEP 9: PROPERTY CATEGORY ANALYSIS
# ==========================================

print("\n========== PROPERTY CATEGORY ANALYSIS ==========")


# 1. Count properties by category

property_type_counts = properties["property_type"].value_counts()

print("\nProperties by category:")
print(property_type_counts)


# 2. Calculate category percentages

category_percentages = (
    properties["property_type"]
    .value_counts(normalize=True) * 100
)

print("\nCategory percentages:")
print(category_percentages.round(2))


# 3. Create a bar chart

plt.figure(figsize=(10, 6))

sns.barplot(
    x=property_type_counts.values,
    y=property_type_counts.index
)


# 4. Add chart labels

plt.title("Distribution of Property Categories")

plt.xlabel("Number of Properties")

plt.ylabel("Property Type")


# 5. Save and display the chart

plt.tight_layout()

plt.savefig(
    EDA_DIR / "property_category_distribution.png",
    dpi=150
)

plt.show()

plt.close()


print("\nProperty category analysis complete.")


# ==========================================
# STEP 10: GUEST CAPACITY ANALYSIS
# ==========================================

print("\n========== GUEST CAPACITY ANALYSIS ==========")


# 1. Count properties by maximum guest capacity

capacity_counts = (
    properties["max_guests"]
    .value_counts()
    .sort_index()
)

print("\nProperties by guest capacity:")
print(capacity_counts)


# 2. Calculate the average guest capacity

average_capacity = properties["max_guests"].mean()

print("\nAverage guest capacity:", average_capacity)


# 3. Visualise guest capacity

plt.figure(figsize=(8, 5))

sns.barplot(
    x=capacity_counts.index.astype(str),
    y=capacity_counts.values
)


# 4. Add labels

plt.title("Property Distribution by Guest Capacity")

plt.xlabel("Maximum Number of Guests")

plt.ylabel("Number of Properties")


# 5. Save chart

plt.tight_layout()

plt.savefig(
    EDA_DIR / "guest_capacity_distribution.png",
    dpi=150
)

plt.show()

plt.close()


print("\nGuest capacity analysis complete.")


# ==========================================
# STEP 11: AMENITIES ANALYSIS
# ==========================================

print("\n========== AMENITIES ANALYSIS ==========")


# 1. Split amenities into individual values

amenities_series = (
    properties["amenities"]
    .fillna("")
    .str.split("|", regex=False)
)


# 2. Convert lists into individual rows

all_amenities = amenities_series.explode()


# 3. Remove unnecessary spaces

all_amenities = all_amenities.str.strip()


# 4. Remove empty values

all_amenities = all_amenities[
    all_amenities != ""
]


# 5. Count each amenity

amenity_counts = all_amenities.value_counts()

print("\nAmenity frequency:")
print(amenity_counts)


# 6. Select the top 10 amenities

top_amenities = amenity_counts.head(10)

print("\nTop 10 amenities:")
print(top_amenities)


# 7. Visualise the most common amenities

plt.figure(figsize=(10, 6))

sns.barplot(
    x=top_amenities.values,
    y=top_amenities.index
)


# 8. Add chart labels

plt.title("Top 10 Most Common Property Amenities")

plt.xlabel("Number of Properties")

plt.ylabel("Amenity")


# 9. Save and display

plt.tight_layout()

plt.savefig(
    EDA_DIR / "top_amenities.png",
    dpi=150
)

plt.show()

plt.close()


print("\nAmenities analysis complete.")
