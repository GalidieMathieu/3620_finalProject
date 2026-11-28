"""Bounded GeoPackage preparation with source geometry/attributes and explicit QA flags."""

from collections import Counter
import json
from pathlib import Path
import sqlite3

import geopandas as gpd
from northstar_data.layout import resolve_existing_path
import numpy as np
import pandas as pd
import pyogrio
import shapely

from northstar_data.export_bridge.common import ExportError, sha256, write_json
from .audit import load
from .numerical import PRIMARY


def reference_geometry(root, geography):
    counties = gpd.read_file(
        resolve_existing_path(root / "data/raw/gis_counties.geojson")
    ).to_crs(26912)
    municipalities = gpd.read_file(
        resolve_existing_path(root / "data/raw/gis_municipal.geojson")
    ).to_crs(26912)
    approved = {
        item["municipal_fips"]
        for item in geography["municipal_display_allowlist"]
        if item.get("market_data_display_eligible") is True
    }
    by_fips = {str(row.FIPS_STR): row.geometry for _, row in counties.iterrows()}
    north = (
        municipalities.loc[municipalities.FIPS.isin(approved)]
        .geometry.union_all()
        .intersection(by_fips["49049"])
    )
    return by_fips, north


def geometry_flags(frame, county, north, fips):
    original = frame.geometry
    missing = original.isna() | original.is_empty
    valid = original.is_valid & ~missing
    projected = frame.to_crs(26912).geometry
    representatives = shapely.point_on_surface(projected)
    outside = (
        valid & ~shapely.covers(county, representatives)
        if county is not None
        else pd.Series(False, index=frame.index)
    )
    crosses = (
        valid
        & shapely.intersects(projected, county)
        & ~shapely.covered_by(projected, county)
        if county is not None
        else pd.Series(False, index=frame.index)
    )
    reference = county if fips in PRIMARY else north if fips == "49049" else None
    candidate = (
        valid & shapely.covers(reference, representatives)
        if reference is not None
        else pd.Series(False, index=frame.index)
    )
    return dict(
        missing=missing,
        valid=valid,
        outside=outside,
        crosses=crosses,
        display_candidate=candidate,
    )


def batches(source, fields=None):
    source = Path(source)
    if source.is_dir():
        files = sorted(source.glob("features_*.json"))
        if not files:
            raise ExportError("No publisher feature batches")
        for path in files:
            frame = pyogrio.read_dataframe(path, fid_as_index=True)
            native = load(path)["features"]
            if int(frame.geometry.notna().sum()) < sum(
                bool(item.get("geometry")) for item in native
            ):
                raise ExportError(
                    "Driver dropped source geometry; native curves cannot be silently converted"
                )
            yield frame
    else:
        path = (
            "/vsizip/" + source.resolve().as_posix()
            if source.suffix == ".zip"
            else source
        )
        info = pyogrio.read_info(path)
        if not info.get("crs"):
            raise ExportError("Spatial source CRS missing")
        for offset in range(0, info["features"], 20000):
            yield pyogrio.read_dataframe(
                path, skip_features=offset, max_features=20000, fid_as_index=True
            )


def sqlite_checks(path, id_field="ns_source_oid", business_field=None):
    with sqlite3.connect(
        f"file:{Path(path).resolve().as_posix()}?mode=ro", uri=True
    ) as db:
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise ExportError("Prepared GeoPackage integrity failure")
        ids = [str(row[0]) for row in db.execute(f'SELECT "{id_field}" FROM features')]
        records = db.execute(
            "SELECT COUNT(DISTINCT ns_record_id),COUNT(*) FROM features"
        ).fetchone()
        if len(ids) != len(set(ids)) or records[0] != records[1]:
            raise ExportError("Spatial source or record identifiers duplicated")
        duplicates = 0
        if business_field:
            if not business_field.replace("_", "").isalnum():
                raise ExportError("Unsafe schema field")
            duplicates = db.execute(
                f"""SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) n FROM features WHERE "{business_field}" IS NOT NULL AND TRIM("{business_field}")<>'' GROUP BY "{business_field}" HAVING COUNT(*)>1)"""
            ).fetchone()[0]
    return ids, int(duplicates)


def prepare_spatial(
    root,
    raw,
    output,
    key,
    source,
    expected_ids,
    fips,
    kind,
    county,
    north,
    source_vintage,
    geometry_mode="PUBLISHER_ORIGINAL",
):
    target = output / "spatial" / f"{key}.gpkg"
    report_path = output / "quality" / f"{key}.json"
    if target.exists() and report_path.exists():
        cached = load(report_path)
        if sha256(target) == cached["sha256"] and cached["expected_source_ids"] == len(
            expected_ids
        ):
            return cached
        raise ExportError("Prepared spatial file differs from completed checkpoint")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_suffix(".writing.gpkg")
    if partial.exists():
        if not partial.resolve().is_relative_to(output.resolve()):
            raise ExportError("Partial file escapes this preparation output")
        partial.unlink()
    counts = Counter()
    nulls = Counter()
    types = Counter()
    vintages = Counter()
    source_fields = None
    observed = []
    crs = None
    for frame in batches(source):
        if not frame.crs:
            raise ExportError("Spatial input has no CRS")
        if "OBJECTID" in frame.columns:
            frame = frame.reset_index(drop=True)
        else:
            frame.index.name = "OBJECTID"
            frame = frame.reset_index()
        if any(str(field).startswith("ns_") for field in frame.columns):
            raise ExportError("Source fields collide with prepared contract namespace")
        if source_fields is None:
            source_fields = list(map(str, frame.columns))
            crs = str(frame.crs)
        if list(map(str, frame.columns)) != source_fields or str(frame.crs) != crs:
            raise ExportError("Spatial batch schema/CRS drift")
        required = {"OBJECTID"} | (
            {"PARCEL_ID", "PARCEL_ADD"}
            if kind in {"basic", "lir"}
            else (
                {"FullAdd", "CountyID", "ParcelID", "UTAddPtID"}
                if kind == "address"
                else {"TXAREA_CO", "TXAREA_ID", "TXAREA_SUB", "Rate"}
            )
        )
        if not required.issubset(frame.columns):
            raise ExportError("Missing spatial source contract fields")
        ids = frame.OBJECTID.astype(str)
        if ids.str.contains(r"\.0$").any():
            raise ExportError("Source object IDs unexpectedly became floats")
        observed.extend(ids.tolist())
        frame["ns_record_id"] = [key + ":" + value for value in ids]
        frame["ns_source_oid"] = ids
        frame["ns_source_id"] = key
        frame["ns_county_fips"] = fips
        if kind == "tax_area":
            ordinal_to_fips = {
                row["properties"]["COUNTYNBR"]: row["properties"]["FIPS_STR"]
                for row in load(root / "data/raw/gis_counties.geojson")["features"]
            }
            frame["ns_county_fips"] = frame.TXAREA_CO.map(ordinal_to_fips)
            if frame.ns_county_fips.isna().any():
                raise ExportError("Unknown tax county ordinal")
        if kind == "address" and set(frame.CountyID.astype(str)) != {fips}:
            raise ExportError("Address county filter mismatch")
        flags = geometry_flags(frame, county, north, fips)
        if kind == "tax_area":
            flags["display_candidate"] = pd.Series(False, index=frame.index)
        frame["ns_geometry_missing"] = flags["missing"]
        frame["ns_geometry_valid"] = flags["valid"]
        frame["ns_outside_source_county"] = flags["outside"]
        frame["ns_crosses_county_boundary"] = flags["crosses"]
        frame["ns_county_boundary_checked"] = county is not None
        frame["ns_display_candidate"] = flags["display_candidate"]
        frame["ns_property_eligible"] = False
        frame["ns_coverage_class"] = np.where(
            flags["display_candidate"],
            "primary_geographic_reference",
            "research_or_boundary_review",
        )
        frame["ns_source_vintage"] = source_vintage
        vintage_field = (
            "CURRENT_ASOF"
            if kind == "lir"
            else (
                "LoadDate"
                if kind == "address"
                else "ParcelYear" if "ParcelYear" in frame else None
            )
        )
        if vintage_field:
            values = frame[vintage_field].astype("string").fillna("unknown")
            frame["ns_source_vintage"] = values
            vintages.update(values)
        frame["ns_geometry_mode"] = geometry_mode
        for field in source_fields:
            if field == "geometry":
                continue
            values = frame[field]
            nulls[field] += int(
                (
                    values.isna()
                    | values.astype("string").str.strip().eq("").fillna(False)
                ).sum()
            )
        counts.update(
            features=len(frame),
            missing_geometry=int(flags["missing"].sum()),
            invalid_geometry=int((~flags["valid"] & ~flags["missing"]).sum()),
            outside_source_county=int(flags["outside"].sum()),
            cross_county_boundary=int(flags["crosses"].sum()),
            display_candidates=int(flags["display_candidate"].sum()),
        )
        types.update(frame.geom_type.fillna("NULL"))
        pyogrio.write_dataframe(
            frame,
            partial,
            layer="features",
            driver="GPKG",
            append=partial.exists(),
            layer_options={"FID": "ns_fid"},
            geometry_type="Unknown",
        )
    if set(observed) != set(map(str, expected_ids)) or len(observed) != len(
        expected_ids
    ):
        raise ExportError("Prepared geometry does not preserve every source feature ID")
    partial.replace(target)
    ids, duplicates = sqlite_checks(
        target,
        business_field=(
            "PARCEL_ID"
            if kind in {"basic", "lir"}
            else "UTAddPtID" if kind == "address" else None
        ),
    )
    if ids != observed:
        raise ExportError("Written feature IDs changed order or values")
    report = dict(
        contract_version="northstar-spatial-features/v1",
        source_id=key,
        kind=kind,
        path=target.relative_to(root).as_posix(),
        sha256=sha256(target),
        expected_source_ids=len(expected_ids),
        exact_source_id_reconciliation=True,
        crs=crs,
        counts=dict(counts),
        geometry_types=dict(types),
        missing_source_attributes=dict(nulls),
        source_fields=source_fields,
        duplicate_business_identifiers=duplicates,
        source_vintages=dict(vintages),
        geometry_mode=geometry_mode,
        source_geometry_repaired=False,
        publication_approved=False,
        property_specific_use_approved=False,
        status="prepared_for_independent_audit",
        qa_flags_do_not_certify_eligibility=True,
    )
    write_json(report_path, report)
    print("SPATIAL", key, counts["features"], "features", flush=True)
    return report
