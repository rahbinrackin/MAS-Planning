#!/usr/bin/env python3
"""Build a simplified outreach list from a PLUTO CSV export."""

import argparse
import os
import re
import sys

import pandas as pd

# User configuration
OWNER_NAME_COLUMN = "ownername"
ADDRESS_COLUMN = "address"
BOROUGH_COLUMN = "borough"
ZIPCODE_COLUMN = "zipcode"
STATE = "NY"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create a simplified outreach CSV from a PLUTO export."
    )
    parser.add_argument("input_csv", help="Path to the PLUTO CSV file")
    parser.add_argument("output_csv", help="Path to write the outreach CSV")
    return parser.parse_args()


def normalize_owner_name(raw_name: str) -> str:
    if not isinstance(raw_name, str):
        return ""

    name = raw_name.strip()
    if not name:
        return ""

    if name.count(",") != 1:
        return name

    match = re.match(r"^\s*([^,]+),\s*([^,]+)\s*$", name)
    if not match:
        return name

    last = match.group(1).strip()
    first = match.group(2).strip()
    if not last or not first:
        return name

    return f"{first} {last}"


def format_borough(raw_borough) -> str:
    borough_map = {
        "MN": "MANHATTAN",
        "BX": "BRONX",
        "BK": "BROOKLYN",
        "QN": "QUEENS",
        "SI": "STATEN ISLAND",
        "1": "MANHATTAN",
        "2": "BRONX",
        "3": "BROOKLYN",
        "4": "QUEENS",
        "5": "STATEN ISLAND",
        1: "MANHATTAN",
        2: "BRONX",
        3: "BROOKLYN",
        4: "QUEENS",
        5: "STATEN ISLAND",
    }
    if raw_borough is None or (isinstance(raw_borough, float) and pd.isna(raw_borough)):
        return ""
    borough_key = str(raw_borough).strip().upper()
    return borough_map.get(borough_key, borough_key)


def format_address(raw_address: str, borough, zipcode) -> str:
    address = raw_address.strip() if isinstance(raw_address, str) else ""
    borough_clean = format_borough(borough)
    if zipcode is None or (isinstance(zipcode, float) and pd.isna(zipcode)):
        zip_clean = ""
    elif isinstance(zipcode, float) and zipcode.is_integer():
        zip_clean = str(int(zipcode))
    else:
        zip_clean = str(zipcode).strip()
    if not address and not borough_clean and not zip_clean:
        return ""
    parts = [part for part in [address, borough_clean] if part]
    city_part = ", ".join(parts)
    if city_part and zip_clean:
        return f"{city_part}, {STATE} {zip_clean}".strip().upper()
    if city_part:
        return f"{city_part}, {STATE}".strip().upper()
    if zip_clean:
        return f"{STATE} {zip_clean}".strip().upper()
    return address.upper()


def main() -> int:
    args = parse_args()

    if not os.path.isfile(args.input_csv):
        print(f"Error: input file not found: {args.input_csv}")
        return 1

    try:
        df = pd.read_csv(args.input_csv)
    except Exception as exc:
        print(f"Error: failed to read CSV: {exc}")
        return 1

    if OWNER_NAME_COLUMN not in df.columns:
        print(f"Error: owner column not found: {OWNER_NAME_COLUMN}")
        return 1

    if ADDRESS_COLUMN not in df.columns:
        print(f"Error: address column not found: {ADDRESS_COLUMN}")
        return 1

    borough_series = df[BOROUGH_COLUMN] if BOROUGH_COLUMN in df.columns else ""
    zipcode_series = df[ZIPCODE_COLUMN] if ZIPCODE_COLUMN in df.columns else ""
    names = df[OWNER_NAME_COLUMN].apply(normalize_owner_name)
    addresses = [
        format_address(addr, borough, zip_code)
        for addr, borough, zip_code in zip(
            df[ADDRESS_COLUMN], borough_series, zipcode_series
        )
    ]

    output_df = pd.DataFrame(
        {
            "No": range(1, len(df) + 1),
            "Name": names,
            "Address": addresses,
        }
    )

    output_path = args.output_csv
    output_dir = os.path.dirname(output_path) or "."
    if not os.path.isdir(output_dir):
        print(f"Error: output directory does not exist: {output_dir}")
        return 1

    try:
        output_df.to_csv(output_path, index=False)
    except Exception as exc:
        print(f"Error: failed to write CSV: {exc}")
        return 1

    print(f"Wrote {len(output_df)} rows to {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
