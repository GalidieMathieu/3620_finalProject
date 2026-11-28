"""Verify the sealed D1 acquisition, selecting only individually verified source inputs."""

from collections import Counter
import json
from pathlib import Path
import shutil
from northstar_data.layout import resolve_existing_path

from northstar_data.export_bridge.common import (
    ExportError,
    contained_path,
    sha256,
    write_json,
)

VERIFIED = {"VERIFIED", "EXISTING_VERIFIED"}


def load(path):
    return json.loads(resolve_existing_path(path).read_text(encoding="utf-8-sig"))


def verify_d1(stage):
    stage = Path(stage).resolve()
    manifest_path = contained_path(stage, "manifest.json")
    manifest = load(manifest_path)
    if (
        manifest.get("contract_version") != "northstar-acquisition-audit/v1"
        or manifest.get("phase") != "D1"
    ):
        raise ExportError("Unsupported D1 acquisition manifest")
    index = {}
    for item in manifest["files"]:
        relative = item["path"]
        if relative in index:
            raise ExportError("Duplicate path in D1 index")
        path = contained_path(stage, relative)
        if (
            not path.is_file()
            or path.stat().st_size != item["bytes"]
            or sha256(path) != item["sha256"]
        ):
            raise ExportError("D1 file checksum/size mismatch: " + relative)
        index[relative] = item
    sums = {}
    for line in (
        contained_path(stage, "02_validation/checksums/SHA256SUMS.txt")
        .read_text()
        .splitlines()
    ):
        checksum, relative = line.split("  ", 1)
        contained_path(stage, relative)
        if relative in sums:
            raise ExportError("Duplicate checksum path")
        sums[relative] = checksum
    if set(sums) != set(index) | {"manifest.json"} or sums["manifest.json"] != sha256(
        manifest_path
    ):
        raise ExportError("D1 checksum index does not seal the complete manifest")
    if any(sums[key] != value["sha256"] for key, value in index.items()):
        raise ExportError("D1 manifest and checksum index disagree")
    sources = manifest["sources"]
    if len({s["source_id"] for s in sources}) != len(sources):
        raise ExportError("Duplicate D1 source identity")
    if (
        len(sources) != manifest["logical_source_count"]
        or dict(Counter(s["status"] for s in sources)) != manifest["status_counts"]
    ):
        raise ExportError("D1 source accounting mismatch")
    checks = load(contained_path(stage, "02_validation/final_checks.json"))
    if any(check.get("status") == "FAIL" for check in checks.values()):
        raise ExportError("D1 final checks contain failures")
    for source in sources:
        if source["status"] in VERIFIED and not source.get("external_to_staging"):
            qa = source.get("qa_report")
            if qa not in index:
                raise ExportError("Verified source has no sealed quality report")
            report = load(contained_path(stage, qa))
            if (
                report.get(
                    "status",
                    (
                        "VERIFIED"
                        if source["source_id"] == "tax_area_geometry_2025"
                        else None
                    ),
                )
                not in VERIFIED
            ):
                raise ExportError("Source status disagrees with its QA report")
    return manifest, index


def source_files(source, index, stage):
    """Explicit HUD selection avoids promoting unreviewed metro responses or SAFMR."""
    key = source["source_id"]
    if source["status"] not in VERIFIED or source.get("external_to_staging"):
        return []
    if key in {"hud_fmr_fy2027", "hud_income_limits_fy2026"}:
        report = load(contained_path(stage, source["qa_report"]))
        files = [item["path"] for item in report["files"]]
        state = (
            "hud_fmr_utah_latest.json"
            if key.startswith("hud_fmr")
            else "hud_income_limits_utah_latest.json"
        )
        files += [
            "01_downloads/rental_benchmarks/hud_api/" + state,
            "01_downloads/rental_benchmarks/hud_api/hud_county_reference.json",
        ]
    else:
        relative = source["source_path"]
        files = [
            name
            for name in index
            if name == relative or name.startswith(relative + "/")
        ]
    if not files:
        raise ExportError("Verified source has no indexed input files: " + key)
    for relative in list(files):
        path = Path(relative)
        receipt = (
            path.with_suffix(".receipt.json").as_posix()
            if path.suffix == ".json"
            else relative + ".receipt.json"
        )
        if receipt in index:
            files.append(receipt)
    # Native curves remain original; this is a separate publisher representation.
    if key in {"parcels_basic_utah", "parcels_lir_juab"}:
        report = load(contained_path(stage, source["qa_report"]))
        if (
            report.get("analysis_geometry_mode")
            != "PUBLISHER_LINEARIZED_FROM_NATIVE_CURVES"
        ):
            raise ExportError("Missing verified curve linearization provenance")
        prefix = "03_preview/coverage_tables/" + key + "_publisher_linearized_features/"
        extra = [name for name in index if name.startswith(prefix)]
        if (
            not extra
            or load(contained_path(stage, prefix + "request_definition.json"))[
                "return_true_curves"
            ]
            is not False
        ):
            raise ExportError(
                "Missing separately requested linearized publisher inputs"
            )
        files += extra
    for name in files:
        if name not in index or name.endswith(".part"):
            raise ExportError("Unverified/incomplete promotion input")
    return sorted(set(files))


def verify_existing(root, manifest):
    for source in manifest["sources"]:
        if source.get("external_to_staging"):
            path = contained_path(root, source["source_path"])
            if not path.is_file() or sha256(path) != source["sha256"]:
                raise ExportError(
                    "Existing original differs from D1: " + source["source_id"]
                )
    archive = manifest["original_archive"]
    if sha256(contained_path(root, archive["path"])) != archive["sha256"]:
        raise ExportError("Supplied original archive differs from D1")


def promote(stage, destination, manifest, index):
    """Atomic copies with collision checks, keeping every source byte and original path."""
    destination = Path(destination)
    selected = {}
    source_map = {}
    for source in manifest["sources"]:
        files = source_files(source, index, stage)
        if files:
            source_map[source["source_id"]] = files
            for name in files:
                selected[name] = index[name]
    support_prefixes = (
        "00_inventory/service_metadata/",
        "00_inventory/evidence/",
        "01_downloads/source_documentation/",
    )
    for name in index:
        if name.startswith(support_prefixes):
            selected[name] = index[name]
        if (
            name.startswith(
                (
                    "02_validation/dataset_reports/",
                    "02_validation/cross_source_checks/",
                    "02_validation/geographic_reports/",
                )
            )
            or name == "02_validation/final_checks.json"
        ):
            selected[name] = index[name]
    required = sum(
        record["bytes"]
        for name, record in selected.items()
        if not (destination / name).exists()
    )
    if shutil.disk_usage(destination.parent).free < required + 3 * 1024**3:
        raise ExportError("Insufficient disk space for promotion plus 3 GiB reserve")
    for i, (name, record) in enumerate(sorted(selected.items())):
        source = contained_path(stage, name)
        target = contained_path(destination, name)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if sha256(target) != record["sha256"]:
                raise ExportError(
                    "Refusing to replace a different permanent source: " + name
                )
        else:
            temporary = target.with_name(target.name + ".copying")
            shutil.copyfile(source, temporary)
            if sha256(temporary) != record["sha256"]:
                raise ExportError("Promotion copy checksum mismatch")
            temporary.replace(target)
        if i % 200 == 0:
            print(f"PROMOTION {i+1}/{len(selected)} files", flush=True)
    provenance = dict(
        contract_version="northstar-source-snapshot/v1",
        d1_manifest_sha256=sha256(Path(stage) / "manifest.json"),
        sources=[s for s in manifest["sources"] if s["source_id"] in source_map],
        source_files=source_map,
        files=list(selected.values()),
        original_paths_preserved=True,
        promoted_as_original_publication=False,
    )
    audit_path = destination / "d1_manifest.json"
    if audit_path.exists() and sha256(audit_path) != provenance["d1_manifest_sha256"]:
        raise ExportError("Permanent D1 manifest copy changed")
    if not audit_path.exists():
        shutil.copyfile(Path(stage) / "manifest.json", audit_path)
    provenance["files"].append(
        dict(
            path="d1_manifest.json",
            sha256=provenance["d1_manifest_sha256"],
            bytes=audit_path.stat().st_size,
        )
    )
    provenance_path = destination / 'provenance.json'
    if provenance_path.exists() and load(provenance_path) != provenance:
        raise ExportError('Refusing to change an existing source provenance snapshot')
    if not provenance_path.exists():
        write_json(provenance_path, provenance)
    return provenance


def verify_promoted(destination):
    provenance = load(Path(destination) / "provenance.json")
    if provenance.get("contract_version") != "northstar-source-snapshot/v1":
        raise ExportError("Unsupported permanent source snapshot")
    for item in provenance["files"]:
        path = contained_path(destination, item["path"])
        if (
            not path.is_file()
            or path.stat().st_size != item["bytes"]
            or sha256(path) != item["sha256"]
        ):
            raise ExportError("Promoted source checksum mismatch: " + item["path"])
    return provenance
