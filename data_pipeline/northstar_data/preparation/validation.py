"""Read-only file contract, checksum, accounting and spatial-integrity verification."""

from collections import Counter
import csv
from datetime import date
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sqlite3

from jsonschema import Draft202012Validator, FormatChecker
import pyogrio

from northstar_data.export_bridge.common import ExportError, contained_path, sha256
from .audit import load, verify_promoted


def validate_numeric(path, columns, expected):
    seen = set()
    count = 0
    with Path(path).open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != columns:
            raise ExportError("Numerical export violates exact 19-column order")
        for row in reader:
            if None in row or any(value is None for value in row.values()):
                raise ExportError("Malformed observation column count")
            try:
                value = Decimal(row["value"])
            except InvalidOperation:
                raise ExportError("Invalid observation decimal")
            if not value.is_finite():
                raise ExportError("Nonfinite observation")
            date.fromisoformat(row["reference_date"])
            if bool(row["period_start"]) != bool(row["period_end"]):
                raise ExportError("Incomplete observation period bounds")
            if row["period_start"] and date.fromisoformat(
                row["period_start"]
            ) > date.fromisoformat(row["period_end"]):
                raise ExportError("Reversed observation period")
            key = row["series_key"], row["reference_date"]
            if key in seen:
                raise ExportError("Duplicate series/date in prepared file")
            seen.add(key)
            metadata = json.loads(row["observation_metadata_json"])
            if (
                not isinstance(metadata, dict)
                or metadata.get("property_specific_use_approved") is not False
            ):
                raise ExportError("Missing explicit property-use restriction")
            if (
                "source_value_text" in metadata
                and Decimal(metadata["source_value_text"]) != value
            ):
                raise ExportError("Source value changed during normalization")
            for name in [
                "source_code",
                "dataset_code",
                "series_key",
                "metric_code",
                "geography_namespace",
                "geography_code",
                "geography_name",
                "geography_level",
                "boundary_version",
                "unit",
                "frequency",
                "segment_code",
                "seasonal_adjustment",
                "methodology_code",
            ]:
                if not row[name]:
                    raise ExportError("Missing required observation field")
            count += 1
    if count != expected:
        raise ExportError("Numerical file row count disagrees with manifest")
    return count


def validate_workflow(root, manifest_path):
    root = Path(root).resolve()
    manifest = load(manifest_path)
    if (
        manifest.get("contract_version") != "northstar-file-workflow/v1"
        or manifest.get("phase") != "D2"
    ):
        raise ExportError("Unsupported file workflow manifest")
    seen = set()
    for artifact in manifest["files"]:
        relative = artifact["path"]
        if relative in seen:
            raise ExportError("Duplicate workflow artifact")
        seen.add(relative)
        path = contained_path(root, relative)
        if (
            not path.is_file()
            or path.stat().st_size != artifact["bytes"]
            or sha256(path) != artifact["sha256"]
        ):
            raise ExportError("Workflow checksum mismatch: " + relative)
    raw = contained_path(root, manifest["raw_snapshot"])
    provenance = verify_promoted(raw)
    if any(
        source["status"] not in {"VERIFIED", "EXISTING_VERIFIED"}
        for source in provenance["sources"]
    ):
        raise ExportError("Unverified source was promoted")
    columns = (
        (root / "contracts/v1/observations.columns.txt").read_text().strip().split(",")
    )
    numerical = 0
    for entry in manifest["numerical_datasets"]:
        numerical += validate_numeric(
            contained_path(root, entry["research_file"]),
            columns,
            entry["expected_observations"],
        )
        if entry.get("candidate_file"):
            validate_numeric(
                contained_path(root, entry["candidate_file"]),
                columns,
                entry["approved_scope_candidate_observations"],
            )
        if entry.get("publication_approved") is not False:
            raise ExportError("D2 cannot approve publication")
    candidates = load(contained_path(root, manifest["numerical_candidate_manifest"]))
    schema = load(root / "contracts/v1/manifest.schema.json")
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(candidates)
    for entry in candidates["datasets"]:
        if entry["status"] != "pending":
            raise ExportError(
                "D2 candidates must await independent audit and importer policy review"
            )
        for file_key, hash_key in [
            ("prepared_file", "prepared_sha256"),
            ("quality_report", "quality_sha256"),
            ("geography_mapping_file", "geography_mapping_sha256"),
        ]:
            if sha256(contained_path(root, entry[file_key])) != entry[hash_key]:
                raise ExportError("Candidate artifact hash mismatch")
        for item in entry["input_artifacts"]:
            if sha256(contained_path(root, item["relative_path"])) != item["sha256"]:
                raise ExportError("Candidate source hash mismatch")
    spatial_features = 0
    spatial_schema = load(root / "contracts/spatial/v1/dataset.schema.json")
    for entry in manifest["spatial_datasets"]:
        Draft202012Validator(spatial_schema).validate(entry)
        path = contained_path(root, entry["path"])
        info = pyogrio.read_info(path)
        if not info["crs"] or info["features"] != entry["counts"]["features"]:
            raise ExportError("Spatial feature count/CRS mismatch")
        with sqlite3.connect(
            f"file:{path.resolve().as_posix()}?mode=ro", uri=True
        ) as db:
            if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ExportError("Spatial SQLite integrity failure")
            result = db.execute(
                "SELECT COUNT(*),COUNT(DISTINCT ns_record_id),COUNT(DISTINCT ns_source_oid),SUM(CASE WHEN ns_property_eligible<>0 THEN 1 ELSE 0 END) FROM features"
            ).fetchone()
            if result[0] != result[1] or result[0] != result[2] or result[3]:
                raise ExportError("Spatial identity/eligibility invariant failed")
            if result[0] != entry["expected_source_ids"]:
                raise ExportError("Spatial source ID count mismatch")
        spatial_features += info["features"]
    matching = manifest["address_matching"]
    classes = Counter()
    address_ids = set()
    with contained_path(root, matching["path"]).open(
        newline="", encoding="utf-8"
    ) as stream:
        for row in csv.DictReader(stream):
            if (
                row["address_record_id"] in address_ids
                or row["property_specific_use_approved"] != "false"
            ):
                raise ExportError("Address relation identity/eligibility failure")
            address_ids.add(row["address_record_id"])
            classes[row["classification"]] += 1
    if (
        dict(classes) != matching["classifications"]
        or len(address_ids) != matching["rows"]
    ):
        raise ExportError("Address matching accounting differs")
    return dict(
        status="PASS",
        files_checked=len(seen),
        promoted_sources=len(provenance["sources"]),
        numerical_observations=numerical,
        spatial_datasets=len(manifest["spatial_datasets"]),
        spatial_features=spatial_features,
        address_relationships=len(address_ids),
        numerical_candidates=len(candidates["datasets"]),
        publication_performed=False,
    )
