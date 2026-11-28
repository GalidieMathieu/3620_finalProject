"""Prepared confidence-labelled relationships, never automatic financial eligibility."""

from collections import Counter, defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pyogrio

from northstar_data.export_bridge.common import (
    ExportError,
    json_text,
    sha256,
    write_json,
    write_rows,
)
from .audit import load
from .numerical import COUNTIES, PRIMARY
from .tax_names import identifier_candidates


def match_classification(source_id, candidate_ids, identifier_counts):
    source_id = "" if source_id is None else str(source_id).strip()
    known = identifier_counts.get(source_id, 0) if source_id else 0
    exact = sum(value == source_id for value in candidate_ids) if source_id else 0
    if exact == 1 and known == 1:
        return "VERIFIED_IDENTIFIER_MATCH"
    if exact > 1 or (exact and known > 1):
        return "AMBIGUOUS_MATCH"
    if known or (source_id and candidate_ids):
        return "CONFLICTING_INFORMATION"
    if len(candidate_ids) == 1:
        return "UNIQUE_SPATIAL_CANDIDATE"
    if len(candidate_ids) > 1:
        return "AMBIGUOUS_MATCH"
    return "UNMATCHED"


def address_matches(root, output, spatial):
    by_key = {row["source_id"]: row for row in spatial}
    fields = [
        "address_record_id",
        "county_fips",
        "source_parcel_identifier",
        "spatial_candidate_record_ids_json",
        "classification",
        "property_specific_use_approved",
    ]
    path = output / "relations/address_parcel_matches.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    totals = Counter()
    county_reports = []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        for county, fips in COUNTIES.items():
            if fips not in PRIMARY | {"49049"}:
                continue
            key = "parcels_lir_" + county.lower().replace(" ", "_")
            parcels = pyogrio.read_dataframe(
                root / by_key[key]["path"],
                columns=["PARCEL_ID", "ns_record_id", "ns_geometry_valid"],
            ).to_crs(26912)
            parcels = parcels.loc[parcels.ns_geometry_valid].reset_index(drop=True)
            parcel_ids = parcels.PARCEL_ID.fillna("").astype(str).str.strip().to_numpy()
            ids = parcels.ns_record_id.to_numpy()
            counts = Counter(parcel_ids)
            tree = parcels.sindex
            address_path = root / by_key["address_" + fips]["path"]
            info = pyogrio.read_info(address_path)
            outcomes = Counter()
            for offset in range(0, info["features"], 20000):
                frame = pyogrio.read_dataframe(
                    address_path,
                    columns=["ParcelID", "ns_record_id", "ns_geometry_valid"],
                    skip_features=offset,
                    max_features=20000,
                ).to_crs(26912)
                pair = tree.query(frame.geometry, predicate="intersects")
                candidates = defaultdict(list)
                for ai, pi in zip(*pair):
                    candidates[int(ai)].append(int(pi))
                for position, (_, row) in enumerate(frame.iterrows()):
                    indexes = candidates.get(position, [])
                    source_id = None if pd.isna(row.ParcelID) else row.ParcelID
                    classification = (
                        match_classification(
                            source_id, [parcel_ids[i] for i in indexes], counts
                        )
                        if row.ns_geometry_valid
                        else "UNMATCHED"
                    )
                    outcomes[classification] += 1
                    writer.writerow(
                        dict(
                            address_record_id=row.ns_record_id,
                            county_fips=fips,
                            source_parcel_identifier=source_id or "",
                            spatial_candidate_record_ids_json=json_text(
                                sorted(ids[i] for i in indexes)
                            ),
                            classification=classification,
                            property_specific_use_approved="false",
                        )
                    )
            totals.update(outcomes)
            county_reports.append(
                dict(
                    county=county,
                    county_fips=fips,
                    features=info["features"],
                    classifications=dict(outcomes),
                )
            )
            print("RELATIONS address/parcel", county, dict(outcomes), flush=True)
    report = dict(
        contract_version="northstar-spatial-relations/v1",
        path=path.relative_to(root).as_posix(),
        sha256=sha256(path),
        rows=sum(totals.values()),
        classifications=dict(totals),
        counties=county_reports,
        property_specific_use_approved=False,
        definition="Literal county-qualified source ID plus intersecting geometry for identifier matches; spatial candidates are not ownership/mailing/residency proof.",
    )
    write_json(output / "quality/address_parcel_matches.json", report)
    return report


def crosswalks(root, raw, output):
    folder = raw / "01_downloads/rental_benchmarks/hud_api"
    reports = []
    pairs = []
    for name, direction in [
        ("hud_zip_county_utah_latest", "zip_to_county"),
        ("hud_county_zip_utah_latest", "county_to_zip"),
    ]:
        document = json.loads(
            (folder / (name + ".json")).read_text(), parse_float=Decimal
        )["data"]
        totals = defaultdict(Decimal)
        keys = set()
        rows = []
        for row in document["results"]:
            origin = str(row["zip"] if direction == "zip_to_county" else row["county"])
            target = str(row["geoid"])
            if any(
                len(value) != 5 or not value.isdigit() for value in [origin, target]
            ):
                raise ExportError("Invalid HUD crosswalk geography identifier")
            pair = (
                (origin, target) if direction == "zip_to_county" else (target, origin)
            )
            if pair in keys:
                raise ExportError("Duplicate HUD ZIP/county pair")
            keys.add(pair)
            ratios = {}
            for field in ["res_ratio", "bus_ratio", "oth_ratio", "tot_ratio"]:
                value = Decimal(str(row[field]))
                if not value.is_finite() or not 0 <= value <= 1:
                    raise ExportError("Invalid HUD directional ratio")
                ratios[field] = str(value)
            totals[origin] += Decimal(ratios["tot_ratio"])
            rows.append(
                dict(
                    year=document["year"],
                    quarter=document["quarter"],
                    direction=direction,
                    postal_zip=pair[0],
                    county_fips=pair[1],
                    **ratios,
                    ratio_origin_geography=origin,
                    property_specific_use_approved="false",
                )
            )
        if any(abs(total - 1) > Decimal("0.000001") for total in totals.values()):
            raise ExportError("HUD crosswalk directional total is not one")
        path = output / "relations" / f"{direction}.csv"
        write_rows(path, list(rows[0]), rows)
        reports.append(
            dict(
                path=path.relative_to(root).as_posix(),
                sha256=sha256(path),
                rows=len(rows),
                year=document["year"],
                quarter=document["quarter"],
                direction=direction,
                totals_reconciled=True,
            )
        )
        pairs.append(keys)
    if pairs[0] != pairs[1]:
        raise ExportError("Forward/reverse HUD geography pairs disagree")
    write_json(
        output / "quality/hud_crosswalks.json",
        dict(
            contract_version="northstar-spatial-relations/v1",
            directions=reports,
            reciprocal_pairs_equal=True,
            postal_zip_is_not_zcta=True,
        ),
    )
    return reports


def tax_candidates(root, output, spatial, rates):
    known = {
        (row["county_number"], row["tax_area_id"], row["tax_area_extension"])
        for row in rates
    }
    counties = load(root / "data/raw/gis_counties.geojson")["features"]
    ordinal = {
        row["properties"]["FIPS_STR"]: row["properties"]["COUNTYNBR"]
        for row in counties
    }
    rows = []
    for report in spatial:
        if report["kind"] != "lir":
            continue
        path = root / report["path"]
        import sqlite3

        with sqlite3.connect(
            f"file:{path.resolve().as_posix()}?mode=ro", uri=True
        ) as db:
            for district, fips, vintage, count in db.execute(
                "SELECT TAX_DISTRICT,ns_county_fips,ns_source_vintage,COUNT(*) FROM features GROUP BY TAX_DISTRICT,ns_county_fips,ns_source_vintage"
            ):
                classification, candidates = identifier_candidates(
                    district if district is not None else "", ordinal[fips], known
                )
                rows.append(
                    dict(
                        source_id=report["source_id"],
                        county_fips=fips,
                        county_ordinal=ordinal[fips],
                        tax_district_source="" if district is None else str(district),
                        source_asof_vintage=vintage,
                        rate_year=2025,
                        assessment_year_verified="false",
                        classification=classification,
                        candidate_tax_area_keys_json=json_text(candidates),
                        parcel_features=count,
                        property_specific_use_approved="false",
                    )
                )
    path = output / "relations/parcel_tax_candidates.csv"
    write_rows(path, list(rows[0]), rows)
    report = dict(
        contract_version="northstar-spatial-relations/v1",
        path=path.relative_to(root).as_posix(),
        sha256=sha256(path),
        rows=len(rows),
        represented_parcel_features=sum(row["parcel_features"] for row in rows),
        classifications=dict(Counter(row["classification"] for row in rows)),
        property_specific_use_approved=False,
        reason="Even literal identifiers require tax-year, exemption, taxable-value and spatial review. Normalization only produces candidates.",
    )
    write_json(output / "quality/parcel_tax_candidates.json", report)
    return report
