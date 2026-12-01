"""Fill missing LocalStay property image URLs without overwriting existing URLs.

Run this file from the LocalStay project root (or place it in that root).
It uses only Python's standard library and creates a SQLite backup before writing.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DB_PATH = PROJECT_DIR / "data" / "localstay.db"

# These are illustrative listing images from Unsplash, not verified photos of
# the fictional LocalStay properties. Existing non-empty image_url values are
# deliberately left untouched.
IMAGE_URLS: dict[str, str] = {
    "pine-whisper": "https://images.unsplash.com/photo-1741198793003-87a640fe0e76?auto=format&fit=crop&w=800&q=80",
    "riverside-haven": "https://images.unsplash.com/photo-1645873324895-09879e84bfd6?auto=format&fit=crop&w=800&q=80",
    "desert-bloom": "https://images.unsplash.com/photo-1704637342773-f546ccb00cb7?auto=format&fit=crop&w=800&q=80",
    "backwater-nest": "https://images.unsplash.com/photo-1792767556926-d2c4233a8ca0?auto=format&fit=crop&w=800&q=80",
    "coffee-grove": "https://images.unsplash.com/photo-1792165522477-363ca4993727?auto=format&fit=crop&w=800&q=80",
    "misty-pines": "https://images.unsplash.com/photo-1751876269462-a24fed158039?auto=format&fit=crop&w=800&q=80",
    "tea-garden": "https://images.unsplash.com/photo-1677858741808-c843c4fcb81f?auto=format&fit=crop&w=800&q=80",
    "blue-door": "https://images.unsplash.com/photo-1724915781498-81b4923d9d8c?auto=format&fit=crop&w=800&q=80",
    "himalayan-nook": "https://images.unsplash.com/photo-1648126070294-74ef2a53475b?auto=format&fit=crop&w=800&q=80",
    "lake-mist": "https://images.unsplash.com/photo-1745732764439-9eb58c54608a?auto=format&fit=crop&w=800&q=80",
    "green-canopy": "https://images.unsplash.com/photo-1679934409073-838c884261fb?auto=format&fit=crop&w=800&q=80",
    "cloud-nine": "https://images.unsplash.com/photo-1696027356970-b1527cc0d33c?auto=format&fit=crop&w=800&q=80",
    "heritage-haveli": "https://images.unsplash.com/photo-1777707461809-e1d71faedbe7?auto=format&fit=crop&w=800&q=80",
    "city-nest": "https://images.unsplash.com/photo-1560185009-5bf9f2849488?auto=format&fit=crop&w=800&q=80",
    "sunset-bay": "https://images.unsplash.com/photo-1715764290573-2abd4f43b94b?auto=format&fit=crop&w=800&q=80",
    "riverstone": "https://images.unsplash.com/photo-1660101411814-10b3ba5f574e?auto=format&fit=crop&w=800&q=80",
}


def main() -> int:
    if not DB_PATH.is_file():
        print(f"ERROR: Database not found: {DB_PATH}")
        print("Place this script in the LocalStay project root and run it there.")
        return 1

    connection = sqlite3.connect(DB_PATH, timeout=15)
    connection.row_factory = sqlite3.Row

    try:
        table_names = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
        if "properties" not in table_names:
            print("ERROR: SQLite table 'properties' was not found. No changes made.")
            return 1

        columns = {
            row[1] for row in connection.execute("PRAGMA table_info(properties)")
        }
        if not {"slug", "name", "image_url"}.issubset(columns):
            print("ERROR: properties table must contain slug, name and image_url.")
            print(f"Columns found: {sorted(columns)}")
            return 1

        rows = connection.execute(
            "SELECT slug, name, image_url FROM properties"
        ).fetchall()
        by_slug = {row["slug"]: row for row in rows}

        missing_slugs = sorted(set(IMAGE_URLS) - set(by_slug))
        if missing_slugs:
            print("ERROR: These expected property slugs were not found:")
            for slug in missing_slugs:
                print(f"  - {slug}")
            print("No database changes made.")
            return 1

        to_update = [
            (slug, IMAGE_URLS[slug], by_slug[slug]["name"])
            for slug in IMAGE_URLS
            if not (by_slug[slug]["image_url"] or "").strip()
        ]
        already_set = [
            slug for slug in IMAGE_URLS
            if (by_slug[slug]["image_url"] or "").strip()
        ]

        total_with_image_before = sum(
            1 for row in rows if (row["image_url"] or "").strip()
        )

        print(f"Database: {DB_PATH}")
        print(f"Property rows in database: {len(rows)}")
        print(f"Target properties: {len(IMAGE_URLS)}")
        print(f"Missing target image URLs to fill: {len(to_update)}")
        print(f"Target URLs already populated (will preserve): {len(already_set)}")
        print(f"Rows with image URLs before update: {total_with_image_before}")

        if not to_update:
            print("Nothing to update. Existing image URLs were left unchanged.")
            return 0

        print("\nThe following blank image_url fields will be filled:")
        for slug, _url, name in to_update:
            print(f"  - {name} ({slug})")

        confirmation = input("\nType UPDATE to back up the database and apply these changes: ")
        if confirmation.strip() != "UPDATE":
            print("Cancelled. No changes made.")
            return 0

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = DB_PATH.parent / f"localstay_before_images_{timestamp}.db"
        backup_connection = sqlite3.connect(backup_path)
        try:
            connection.backup(backup_connection)
        finally:
            backup_connection.close()
        print(f"Backup created: {backup_path}")

        try:
            connection.execute("BEGIN IMMEDIATE")
            updated = 0
            for slug, image_url, _name in to_update:
                cursor = connection.execute(
                    """
                    UPDATE properties
                    SET image_url = ?
                    WHERE slug = ?
                      AND (image_url IS NULL OR TRIM(image_url) = '')
                    """,
                    (image_url, slug),
                )
                if cursor.rowcount != 1:
                    raise RuntimeError(
                        f"Expected to update exactly one blank row for {slug}; "
                        f"updated {cursor.rowcount}. Transaction cancelled."
                    )
                updated += 1
            connection.commit()
        except Exception:
            connection.rollback()
            raise

        final_rows = connection.execute(
            "SELECT slug, image_url FROM properties"
        ).fetchall()
        total_with_image_after = sum(
            1 for row in final_rows if (row["image_url"] or "").strip()
        )

        print("\nUPDATE COMPLETE")
        print(f"Rows updated: {updated}")
        print(f"Rows with image URLs after update: {total_with_image_after}")
        print("The four existing image URLs and all other property fields were preserved.")
        print("Backup retained; do not delete it until the website image test passes.")
        return 0

    except sqlite3.Error as exc:
        print(f"SQLite error: {exc}")
        print("If the transaction had started, it was rolled back.")
        return 1
    except Exception as exc:
        print(f"ERROR: {exc}")
        print("If the transaction had started, it was rolled back.")
        return 1
    finally:
        connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
