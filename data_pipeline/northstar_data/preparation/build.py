"""Reproducible offline source promotion and preparation inside Northstar's data workflow."""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil

import pyogrio

from northstar_data.export_bridge.common import (
    ExportError,
    contained_path,
    json_text,
    sha256,
    write_json,
    write_rows,
)
from . import PREPARATION_VERSION
from .audit import load, promote, verify_d1, verify_existing, verify_promoted
from .numerical import (
    COUNTIES,
    NumericalWriter,
    hud_rows,
    insurance_rows,
    redfin_rows,
    tax_rows,
)
from .relations import address_matches, crosswalks, tax_candidates
from .spatial import prepare_spatial, reference_geometry
from .tax_names import nomenclature
from .tax_pdf import extract_rates, independent_totals
from .validation import validate_workflow


def code_inputs(root):
    files = list((root / "data_pipeline/northstar_data/preparation").glob("*.py"))
    files += [
        root / "data_pipeline/northstar_data/export_bridge/common.py",
        root / "data_pipeline/prepare_acquired.py",
    ]
    files += list((root / "contracts/spatial/v1").glob("*")) + list(
        (root / "contracts/v1").glob("*")
    )
    files += [root / "data_pipeline/requirements-spatial.lock"]
    return {
        path.relative_to(root).as_posix(): sha256(path)
        for path in sorted(files)
        if path.is_file()
    }


def source_artifacts(root, raw, provenance, source_ids):
    selected = set()
    for source_id in source_ids:
        selected.update(provenance["source_files"][source_id])
    records = {item["path"]: item for item in provenance["files"]}
    output = []
    for relative in sorted(selected):
        # Receipts and service metadata remain in the raw snapshot; source inputs
        # also retain their native provenance using the receipt when present.
        path = raw / relative
        receipt = (
            path.with_suffix(".receipt.json")
            if path.suffix == ".json"
            else path.with_name(path.name + ".receipt.json")
        )
        details = load(receipt) if receipt.exists() else {}
        output.append(
            dict(
                relative_path=path.relative_to(root).as_posix(),
                sha256=records[relative]["sha256"],
                role="source_input",
                source_url=details.get("source_url"),
                retrieved_at=details.get("retrieved_at"),
                notes="Byte-preserved verified D1 source; unknown original retrieval dates remain null. See source snapshot provenance.",
            )
        )
    return output


def build(root, stage=None, snapshot=None, validate_only=False):
    root = Path(root).resolve()
    if not validate_only and (root / 'data/relocation_index.json').is_file():
        raise ExportError(
            'D2 generation is retired for the consolidated repository. Use consolidate.py for the canonical table-file handoff; --validate-only still verifies sealed historical evidence.'
        )
    pointer = root / "data/reports/acquired/manifest.json"
    if validate_only:
        if not pointer.exists():
            raise ExportError("No completed D2 file workflow")
        return validate_workflow(root, pointer)
    if snapshot:
        raw = Path(snapshot).resolve()
        if not raw.is_relative_to((root / "data/raw/acquired").resolve()):
            raise ExportError(
                "Source snapshot must be inside permanent acquired storage"
            )
        provenance = verify_promoted(raw)
        d1 = load(raw / "d1_manifest.json")
    else:
        stage = Path(stage or root / "_data_acquisition_staging").resolve()
        d1, index = verify_d1(stage)
        verify_existing(root, d1)
        snapshot_id = "d1-" + sha256(stage / "manifest.json")[:24]
        raw = root / "data/raw/acquired" / snapshot_id
        raw.parent.mkdir(parents=True, exist_ok=True)
        provenance = promote(stage, raw, d1, index)
        print(
            "D1 verified; promoted",
            len(provenance["sources"]),
            "verified source units",
            flush=True,
        )
    import_manifest = load(root / "market_import_drop/manifest.json")
    mapping = next(
        entry["geography_mapping_file"]
        for entry in import_manifest["datasets"]
        if entry.get("geography_mapping_file")
    )
    geography_path = contained_path(root / "market_import_drop", mapping)
    reference_inputs = {
        path.relative_to(root).as_posix(): sha256(path)
        for path in [
            geography_path,
            root / "data/raw/gis_counties.geojson",
            root / "data/raw/gis_municipal.geojson",
        ]
    }
    versions = {
        name: importlib.metadata.version(name)
        for name in [
            "pandas",
            "numpy",
            "geopandas",
            "pyogrio",
            "shapely",
            "pyproj",
            "pdfplumber",
            "pypdf",
            "pypdfium2",
            "jsonschema",
        ]
    }
    signature = dict(
        preparation_version=PREPARATION_VERSION,
        source_snapshot_sha256=sha256(raw / "provenance.json"),
        code=code_inputs(root),
        reference_inputs=reference_inputs,
        dependency_versions=versions,
    )
    release = "d2-" + hashlib.sha256(json_text(signature).encode()).hexdigest()[:24]
    output = root / "data/prepared/acquired" / release
    reports = root / "data/reports/acquired" / release
    completed = reports / "manifest.json"
    if completed.exists():
        verified = validate_workflow(root, completed)
        if pointer.exists() and load(pointer).get("release_id") != release:
            write_json(pointer, load(completed))
        return dict(
            status="NOOP",
            release_id=release,
            **{key: value for key, value in verified.items() if key != "status"},
        )
    output.mkdir(parents=True, exist_ok=True)
    reports.mkdir(parents=True, exist_ok=True)
    write_json(reports / "build_inputs.json", signature)
    write_json(output / "metadata/geography.json", load(geography_path))
    write_json(output / "metadata/source_snapshot.json", provenance)
    # Preserve the full D1 source disposition, including excluded incomplete data.
    exclusions = [
        dict(
            source_id=s["source_id"],
            status=s["status"],
            reason=s.get(
                "reason",
                "D1 source is incomplete for geographic/financial use; not promoted.",
            ),
            publication_approved=False,
        )
        for s in d1["sources"]
        if s["status"] not in {"VERIFIED", "EXISTING_VERIFIED"}
    ]
    exclusions += [
        dict(
            source_id="fhfa_state",
            status="EXISTING_IMPORTER_BLOCKED",
            reason="Existing statewide benchmark scope remains unsupported; D2 does not change its publication.",
        ),
        dict(
            source_id="legacy_morgan_tax_excerpt",
            status="INCOMPLETE",
            reason="Four-row legacy excerpt preserved, not promoted as complete. New official full PDF is a separate source.",
        ),
        dict(
            source_id="property_specific_tax_estimates",
            status="BLOCKED",
            reason="Assessment year, taxable values, exemptions and reviewed geographic tax relationships remain unresolved.",
        ),
        dict(
            source_id="latest_safmr",
            status="BLOCKED",
            reason="FY2027 transport blocked; FY2026 missing ZCTA relationship keys.",
        ),
        dict(
            source_id="ownership_cost_personal_quotes",
            status="REQUIRES_USER_INPUT",
            reason="HOA, utilities/usage, maintenance, closing/mortgage fees and actual insurance quotes are not manufactured from aggregate data.",
        ),
    ]
    write_json(reports / "dataset_disposition.json", exclusions)
    columns = (
        (root / "contracts/v1/observations.columns.txt").read_text().strip().split(",")
    )
    writer = NumericalWriter(root, output, columns)
    source_by_id = {s["source_id"]: s for s in provenance["sources"]}
    redfin_specs = [
        ("redfin_county_monthly", "county"),
        ("redfin_metro_monthly", "metro"),
        ("redfin_price_drops_county_monthly", "county"),
    ]
    for key, level in redfin_specs:
        counters = dict(
            metrics={},
            source_rows=0,
            missing=Counter(),
            excluded=Counter(),
            quarantine=[],
        )
        # Counters are populated as the numerical writer consumes the generator.
        entry = writer.write(
            key,
            redfin_rows(raw / source_by_id[key]["source_path"], key, level, counters),
            [key],
            counters["missing"],
            counters["excluded"],
        )
        expected = load(raw / source_by_id[key]["qa_report"])["scoped_rows"]
        if counters["source_rows"] != expected:
            raise ExportError("Redfin scoped source row count differs from verified D1")
        entry["source_rows"] = counters["source_rows"]
        entry["native_metrics"] = counters["metrics"]
        quarantine = output / "quarantine" / f"{key}.json"
        write_json(quarantine, counters["quarantine"])
    for family, key in [("fmr", "hud_fmr_fy2027"), ("il", "hud_income_limits_fy2026")]:
        writer.write(key, hud_rows(raw, family), [key])
    county_file = root / "data/raw/gis_counties.geojson"
    rates, components, pages, issues = extract_rates(
        raw / "01_downloads/property_taxes/taxarearates2025.pdf", county_file
    )
    independent, independent_issues = independent_totals(
        raw / "01_downloads/property_taxes/taxarearates2025.pdf", county_file
    )
    expected = {
        (row["county_number"], row["tax_area_id"], row["tax_area_extension"]): [
            row["proposed_rate"],
            row["certified_rate"],
            row["adopted_rate"],
        ]
        for row in rates
    }
    if issues or independent_issues or expected != independent:
        raise ExportError("Tax PDF extraction/independent totals failed")
    if len(rates) != 1726 or len(components) != 15104 or len(pages) != 505:
        raise ExportError("Tax PDF completeness differs from D1")
    write_json(
        reports / "tax_pdf_reconciliation.json",
        dict(
            status="PASS",
            tax_areas=len(rates),
            components=len(components),
            pages=len(pages),
            independent_totals_equal=True,
            component_sums_equal=True,
        ),
    )
    for key, rows, component_flag in [
        ("utah_tax_area_rates_2025", rates, False),
        ("utah_tax_components_2025", components, True),
    ]:
        missing = Counter(
            {
                field: sum(row[field] is None for row in rows)
                for field in ["certified_rate", "proposed_rate", "adopted_rate"]
            }
        )
        writer.write(key, tax_rows(rows, component_flag), ["tax_rates_2025"], missing)
    nom, nom_pages = nomenclature(
        raw / "01_downloads/tax_areas/2025nomenclature.pdf", county_file
    )
    if len(nom) != 1704 or len(nom_pages) != 124:
        raise ExportError("Nomenclature completeness differs from D1")
    write_rows(output / "relations/tax_nomenclature.csv", list(nom[0]), nom)
    write_rows(
        output / "relations/tax_rate_components_source_cells.csv",
        list(components[0]),
        components,
    )
    counters = dict(cells=0, missing=Counter())
    writer.write(
        "insurance_hypothetical_2025",
        insurance_rows(
            raw / "01_downloads/insurance_benchmarks/2025_comparison_tables.html",
            counters,
        ),
        ["insurance_2025_hypothetical_comparisons"],
        counters["missing"],
        candidate=False,
    )
    if counters["cells"] != 320:
        raise ExportError("Insurance source cell count differs from D1")
    crosswalk = crosswalks(root, raw, output)
    county_shapes, north = reference_geometry(root, load(geography_path))
    spatial = []
    for source in provenance["sources"]:
        key = source["source_id"]
        if not key.startswith("parcels_"):
            continue
        qa = load(raw / source["qa_report"])
        acq = load(raw / "02_validation/dataset_reports" / f"{key}_acquisition.json")
        source_path = raw / source["source_path"]
        mode = qa.get("analysis_geometry_mode", "PUBLISHER_ORIGINAL")
        if mode == "PUBLISHER_LINEARIZED_FROM_NATIVE_CURVES":
            source_path = (
                raw
                / "03_preview/coverage_tables"
                / f"{key}_publisher_linearized_features"
            )
        ids = load(raw / "00_inventory/service_metadata" / f"{key}_ids_before.json")[
            "objectIds"
        ]
        record = prepare_spatial(
            root,
            raw,
            output,
            key,
            source_path,
            ids,
            qa["county_fips"],
            qa["kind"],
            county_shapes[qa["county_fips"]],
            north,
            json_text(qa["declared_source_vintages"]),
            mode,
        )
        if (
            record["counts"]["missing_geometry"]
            != qa["geometry_checks"]["null_geometry"]
            or record["counts"]["invalid_geometry"]
            != qa["geometry_checks"]["invalid_geometry"]
        ):
            raise ExportError(
                "Prepared parcel geometry QA differs from corrected D1 analysis"
            )
        spatial.append(record)
    for county, fips in COUNTIES.items():
        if fips not in {"49057", "49011", "49035", "49029", "49049"}:
            continue
        directory = raw / "01_downloads/address_points" / fips
        before = load(directory / "authoritative_ids_before.json")["objectIds"]
        after = load(directory / "authoritative_ids_after.json")["objectIds"]
        if sorted(before) != sorted(after):
            raise ExportError("Address source IDs changed during D1")
        spatial.append(
            prepare_spatial(
                root,
                raw,
                output,
                "address_" + fips,
                directory,
                before,
                fips,
                "address",
                county_shapes[fips],
                north,
                "source_LoadDate",
            )
        )
    tax_zip = raw / "01_downloads/tax_areas/tax-area-data.zip"
    info = pyogrio.read_info("/vsizip/" + tax_zip.resolve().as_posix())
    # Preserve the publisher OBJECTID, distinct from shapefile storage FIDs.
    tax_object_ids = pyogrio.read_dataframe(
        '/vsizip/' + tax_zip.resolve().as_posix(),
        columns=['OBJECTID'],
        read_geometry=False,
    )['OBJECTID'].tolist()
    spatial.append(
        prepare_spatial(
            root,
            raw,
            output,
            "utah_tax_areas_2025",
            tax_zip,
            tax_object_ids,
            None,
            "tax_area",
            None,
            north,
            "2025-02-24",
        )
    )
    matching = address_matches(root, output, spatial)
    d1_matches = load(
        raw / "02_validation/cross_source_checks/address_parcel_matching.json"
    )
    if matching["classifications"] != d1_matches["parcel_matching"]:
        raise ExportError("Recomputed address match classifications differ from D1")
    tax_relations = tax_candidates(root, output, spatial, rates)
    candidates = []
    for entry in writer.entries:
        if not entry.get("candidate_file"):
            continue
        key = entry["dataset_code"]
        source_code = (
            "redfin"
            if key.startswith("redfin")
            else "hud" if key.startswith("hud") else "utah_tax_commission"
        )
        inputs = source_artifacts(root, raw, provenance, entry["input_sources"])
        dates = [item["retrieved_at"] for item in inputs if item["retrieved_at"]]
        candidates.append(
            dict(
                source_code=source_code,
                dataset_code=key,
                scope_id=(
                    "northstar_research_metros_v1"
                    if "metro" in key
                    else "northstar_local_v2"
                ),
                status="pending",
                snapshot_type="complete",
                preparation_version=PREPARATION_VERSION,
                contract_schema="market-observations/v1",
                prepared_file=entry["candidate_file"],
                prepared_sha256=entry["candidate_sha256"],
                quality_report=entry["quality_report"],
                quality_sha256=entry["quality_sha256"],
                expected_observations=entry["approved_scope_candidate_observations"],
                retrieved_at=max(dates) if dates else None,
                source_published_at=None,
                input_artifacts=inputs,
                geography_mapping_file=(output / "metadata/geography.json")
                .relative_to(root)
                .as_posix(),
                geography_mapping_sha256=sha256(output / "metadata/geography.json"),
                notes="FILE-ONLY pending independent audit and future backend policies. Resolve paths from repository root. Local subset excludes full Utah County and extended research counties. Metro context does not approve customer coverage.",
            )
        )
    candidate_path = output / "numerical/candidate_manifest.json"
    generated = datetime.now(timezone.utc).isoformat()
    write_json(
        candidate_path,
        dict(
            contract_version="northstar-prepared-data/v1",
            generated_at=generated,
            datasets=candidates,
        ),
    )
    sources_report = dict(
        promoted_sources=len(provenance["sources"]),
        raw_files=len(provenance["files"]),
        raw_bytes=sum(item["bytes"] for item in provenance["files"]),
        source_dates="Retained in original receipts, service metadata, source fields and D1 manifest; null means unknown, never preparation time.",
        customer_scope_expanded=False,
        new_database_records=0,
        publication_approved=False,
    )
    write_json(reports / "source_promotion.json", sources_report)
    manifest = dict(
        contract_version="northstar-file-workflow/v1",
        phase="D2",
        release_id=release,
        generated_at=generated,
        preparation_version=PREPARATION_VERSION,
        raw_snapshot=raw.relative_to(root).as_posix(),
        build_inputs=signature,
        numerical_datasets=writer.entries,
        spatial_datasets=spatial,
        numerical_candidate_manifest=candidate_path.relative_to(root).as_posix(),
        address_matching=matching,
        parcel_tax_relationships=tax_relations,
        hud_crosswalks=crosswalk,
        disposition_report=(reports / "dataset_disposition.json")
        .relative_to(root)
        .as_posix(),
        publication_approved=False,
        files=[],
    )
    for directory in [raw, output, reports]:
        for path in sorted(directory.rglob("*")):
            if (
                not path.is_file()
                or path == completed
                or path.suffix == ".copying"
                or path.name.endswith(".writing.gpkg")
            ):
                continue
            manifest["files"].append(
                dict(
                    path=path.relative_to(root).as_posix(),
                    sha256=sha256(path),
                    bytes=path.stat().st_size,
                )
            )
    # A failed run never updates the current completed workflow pointer.
    write_json(completed, manifest)
    result = validate_workflow(root, completed)
    write_json(pointer, manifest)
    print("D2 FILE WORKFLOW", release, result, flush=True)
    return dict(release_id=release, **result)
