"""Install the sealed Northstar research tables, or serve its local UI queue."""

import argparse
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import shutil
import subprocess
import sys
from threading import Event, Lock, Thread
from time import sleep, time, time_ns
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile

ROOT = Path(__file__).resolve().parents[1]
STATE = ROOT / ".cache/data-install"
MANIFEST = "data/sql_ready/v1/manifest.json"
MANIFEST_SHA = "4156623320e6bc9351e38f1ebf7cbf124c62dca2922f696e1deda8d710347800"
INVENTORY = "data/installer_manifest.json"
GIB = 1024**3
CONTAINER = "northstar-canonical-install"
REQUIRED_EVIDENCE = (
    "data/relocation_index.json",
    "data/reports/database_foundation/attestations_v1_1/index.json",
    "docs/database/FULL_FILE_VALIDATION.json",
)


class InstallError(Exception):
    pass


@dataclass(frozen=True)
class ArchiveSource:
    file_id: str
    size: int
    sha256: str

    @property
    def download_url(self):
        return f"https://drive.usercontent.google.com/download?id={self.file_id}&export=download&confirm=t"

    @property
    def share_url(self):
        return f"https://drive.google.com/file/d/{self.file_id}/view"


def installer_settings():
    environment = ROOT / ".env"
    if not environment.is_file():
        raise InstallError("Missing .env. Rename or copy .env.example to .env.")
    keys = {"NORTHSTAR_DATA_INSTALL_OPERATOR", "NORTHSTAR_DATA_DRIVE_FILE_ID",
            "NORTHSTAR_DATA_ARCHIVE_BYTES", "NORTHSTAR_DATA_ARCHIVE_SHA256"}
    values = {}
    for line in environment.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition("=")
        if separator and key.strip() in keys:
            values[key.strip()] = value.strip().strip('"\'')
    return values


def archive_source(values):
    file_id = values.get("NORTHSTAR_DATA_DRIVE_FILE_ID", "")
    if not file_id:
        return None
    checksum = values.get("NORTHSTAR_DATA_ARCHIVE_SHA256", "").lower()
    size = int(values.get("NORTHSTAR_DATA_ARCHIVE_BYTES", "0"))
    if not re.fullmatch(r"[A-Za-z0-9_-]{10,100}", file_id) or not re.fullmatch(r"[a-f0-9]{64}", checksum) or size < 1:
        raise InstallError("Set the Drive file ID, archive size in bytes, and SHA-256 for the portable data.zip in .env.")
    return ArchiveSource(file_id, size, checksum)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def free_space():
    locations = [ROOT]
    if sys.platform == "win32" and os.environ.get("LOCALAPPDATA"):
        locations.append(Path(os.environ["LOCALAPPDATA"]))
    return min(shutil.disk_usage(path).free for path in locations)


def require_space(limit):
    if free_space() < limit:
        raise InstallError(f"Free at least {limit / GIB:.0f} GiB on the host drive before retrying.")


@contextmanager
def worker_lock():
    with (STATE / "worker.lock").open("a+b") as lock:
        if not lock.tell():
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        try:
            if sys.platform == "win32":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            raise InstallError("Another Northstar data installer is running.") from error
        yield


def download(source, report):
    archive = STATE / (source.sha256 + ".zip")
    if archive.is_file():
        if archive.stat().st_size != source.size or digest(archive) != source.sha256:
            raise InstallError("The cached archive does not match the configured size and SHA-256.")
        return archive
    partial = archive.with_suffix(".part")
    current = partial.stat().st_size if partial.exists() else 0
    if current > source.size:
        raise InstallError("The staged download has an unexpected size. Check the installer cache.")
    if current < source.size:
        headers = {"Range": f"bytes={current}-"} if current else {}
        last_report = 0.0
        with urlopen(Request(source.download_url, headers=headers), timeout=30) as response:
            if current and (response.status != 206 or response.headers.get("Content-Range") !=
                            f"bytes {current}-{source.size - 1}/{source.size}"):
                raise InstallError("Drive did not confirm the download resume position. The partial file was preserved.")
            if not current and response.headers.get("Content-Length") != str(source.size):
                raise InstallError("The Drive archive changed or is unavailable.")
            with partial.open("ab") as output:
                while block := response.read(1024**2):
                    if current + len(block) > source.size:
                        raise InstallError("Drive returned more data than expected.")
                    require_space(8 * GIB)
                    output.write(block)
                    current += len(block)
                    if time() - last_report >= 0.5:
                        report("download", f"Downloaded {current // 1024**2} of {source.size // 1024**2} MiB.", current * 60 // source.size)
                        last_report = time()
    if current != source.size:
        raise InstallError("The download stopped early. Retry to continue from the saved bytes.")
    report("download", "Checking the complete archive against its SHA-256.", 60)
    if digest(partial) != source.sha256:
        partial.rename(partial.with_name(partial.name + f".invalid-{time_ns()}"))
        raise InstallError("The download failed its SHA-256 check. Retry to download a fresh copy.")
    partial.replace(archive)
    return archive


def manifest_entries(raw):
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA:
        raise InstallError("The SQL-ready manifest does not match Northstar’s sealed import.")
    manifest = json.loads(raw)
    return [{"file": MANIFEST, "sha256": MANIFEST_SHA, "bytes": len(raw)}, *manifest["files"]]


def matches(path, entry):
    return path.is_file() and path.stat().st_size == entry["bytes"] and digest(path) == entry["sha256"]


def extract(archive, report, minimum_free=8 * GIB):
    staging = STATE / ("staging-" + archive.stem[:16])
    with ZipFile(archive) as zipped:
        manifest = zipped.getinfo(MANIFEST)
        if manifest.file_size > 1024**2:
            raise InstallError("The archive manifest is too large.")
        sealed_entries = manifest_entries(zipped.read(manifest))
        inventory = zipped.getinfo(INVENTORY)
        if inventory.file_size > 4 * 1024**2:
            raise InstallError("The portable archive inventory is too large.")
        package = json.loads(zipped.read(inventory))
        entries = package["files"]
        if package["version"] != 1 or not 1 <= len(entries) <= 3000:
            raise InstallError("Unknown portable archive format.")
        by_name = {entry["file"]: entry for entry in entries}
        if len(by_name) != len(entries) or any(
            any(by_name.get(entry["file"], {}).get(key) != entry[key] for key in ("sha256", "bytes"))
            for entry in sealed_entries
        ):
            raise InstallError("The portable inventory differs from the sealed tables.")
        if any(path not in by_name for path in REQUIRED_EVIDENCE if path.startswith("data/")):
            raise InstallError("The portable ZIP is missing its evidence index or attestations.")
        for entry in entries:
            relative = entry["file"]
            if not relative.startswith("data/") or any(part in ("", ".", "..") for part in relative.split("/")) or (
                "\\" in relative or ":" in relative or not isinstance(entry["bytes"], int) or entry["bytes"] < 0
                or not re.fullmatch(r"[a-f0-9]{64}", entry["sha256"])
            ):
                raise InstallError("An archive member has an unsafe path or invalid integrity information.")
            target = ROOT / entry["file"]
            if not target.resolve().is_relative_to(ROOT / "data"):
                raise InstallError("A data file points outside the data folder.")
        pending_bytes = sum(entry["bytes"] for entry in entries if not (ROOT / entry["file"]).exists() and
                            not (staging / entry["file"]).exists())
        require_space(minimum_free + pending_bytes)
        for index, entry in enumerate(entries, 1):
            target = ROOT / entry["file"]
            if target.exists():
                if not matches(target, entry):
                    raise InstallError(f"Existing file differs from the sealed export: {target.name}")
                continue
            staged = staging / entry["file"]
            if not matches(staged, entry):
                member = zipped.getinfo(entry["file"])
                if member.file_size != entry["bytes"]:
                    raise InstallError(f"Unexpected archive member size: {target.name}")
                staged.parent.mkdir(parents=True, exist_ok=True)
                require_space(minimum_free + member.file_size)
                with zipped.open(member) as source, staged.open("wb") as output:
                    shutil.copyfileobj(source, output, 1024**2)
                if not matches(staged, entry):
                    raise InstallError(f"Archive member failed verification: {target.name}")
            if index % 10 == 0 or index == len(entries):
                report("extract", f"Verified {index} of {len(entries)} data and evidence files.", 60 + index * 15 // len(entries))
        # Link only verified inputs and publish the manifest last. Existing originals are never overwritten.
        for entry in sorted(entries, key=lambda item: item["file"] == MANIFEST):
            target = ROOT / entry["file"]
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                os.link(staging / entry["file"], target)


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], cwd=ROOT, **kwargs)


def run_import(report, count):
    if docker("container", "inspect", CONTAINER, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        raise InstallError("A previous import container is still running. Wait for it to finish, then retry.")
    command = ["docker", "compose", "--profile", "canonical-data", "run", "--rm", "-T",
               "--name", CONTAINER, "canonical-import"]
    process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf8", errors="replace")
    lines = Queue()

    def read_output():
        for line in process.stdout:
            lines.put(line.strip())
        lines.put(None)

    Thread(target=read_output, daemon=True).start()
    committed = 0
    completed = False
    try:
        while True:
            require_space(8 * GIB)
            try:
                line = lines.get(timeout=2)
            except Empty:
                continue
            if line is None:
                break
            print(line, flush=True)
            if line.startswith("Canonical import: public."):
                committed += 1
                report("import", f"Committed {committed} of {count} tables. Release verification follows.",
                       min(99, 75 + committed * 24 // count))
            elif line.startswith("Canonical COPY:"):
                report("import", line, min(99, 75 + committed * 24 // count))
            elif line.startswith('{"status":'):
                completed = json.loads(line).get("status") in ("IMPORTED", "NOOP")
        if process.wait() != 0 or not completed:
            raise InstallError("The canonical import stopped. Check the installer terminal for details and retry.")
    except (InstallError, KeyboardInterrupt):
        if process.poll() is None:
            docker("stop", "--time", "15", CONTAINER, check=False)
            process.wait(timeout=30)
        raise


def install(report, source=None):
    report("checking", "Checking the local files and free space.", 0)
    if not (ROOT / REQUIRED_EVIDENCE[-1]).is_file():
        raise InstallError("The Northstar checkout is missing its tracked database validation receipt.")
    local_manifest = ROOT / MANIFEST
    entries = manifest_entries(local_manifest.read_bytes()) if local_manifest.is_file() else []
    local_complete = bool(entries and all((ROOT / entry["file"]).is_file() for entry in entries)
                          and all((ROOT / path).is_file() for path in REQUIRED_EVIDENCE))
    if not local_complete and source is None:
        raise InstallError("Extract the complete portable data.zip into Northstar or configure its Drive download in .env.")
    minimum = max(40, int(os.environ.get("NORTHSTAR_MIN_FREE_GIB", "40"))) * GIB
    require_space(minimum)
    projects = docker("ps", "--format", '{{.Label "com.docker.compose.project"}}',
                      capture_output=True, text=True, timeout=15)
    if projects.returncode != 0:
        raise InstallError("Start Docker Desktop and the Northstar application before retrying.")
    if {"northstar-foundation-test", "northstar-smoke"}.intersection(projects.stdout.splitlines()):
        raise InstallError("Stop the separate database test stack before starting the import.")
    if not local_complete:
        partial = STATE / (source.sha256 + ".part")
        cached = STATE / (source.sha256 + ".zip")
        if not cached.is_file():
            require_space(minimum + source.size - (partial.stat().st_size if partial.exists() else 0))
        extract(download(source, report), report, minimum)
        entries = manifest_entries(local_manifest.read_bytes())
    if any(not (ROOT / entry["file"]).resolve().is_relative_to(ROOT / "data/sql_ready/v1") or
           not matches(ROOT / entry["file"], entry) for entry in entries):
        raise InstallError("Local table files do not match the sealed manifest.")
    require_space(minimum)
    report("import", "Verifying retained source evidence and importing tables.", 75)
    run_import(report, len(entries) - 1)
    report("complete", "Research tables installed in PostgreSQL.", 100)


def serve(operator, source):
    status = {"operator": operator, "phase": "idle", "message": "", "progress": None,
              "download_url": source.share_url if source else "", "download_bytes": source.size if source else 0}
    lock = Lock()
    stop = Event()

    def publish():
        tmp = STATE / "status.tmp"
        tmp.write_text(json.dumps({**status, "heartbeat": time()}), encoding="utf8")
        for attempt in range(4):
            try:
                tmp.replace(STATE / "status.json")
                return
            except PermissionError:
                if attempt == 3:
                    raise
                sleep(0.05)

    def report(phase, message, progress=None):
        with lock:
            status.update(phase=phase, message=message, progress=progress)
            publish()

    def heartbeat():
        while not stop.wait(2):
            with lock:
                publish()

    report("idle", "Ready for installation.")
    print(f"Waiting for an installation request from {operator}.", flush=True)
    Thread(target=heartbeat, daemon=True).start()
    request = STATE / "request"
    active = STATE / "request.active"
    try:
        while not stop.wait(1):
            if not active.exists() and request.exists():
                request.replace(active)
            if not active.exists():
                continue
            # Keep the active marker if the process is interrupted.
            try:
                install(report, source)
            except (OSError, ValueError, KeyError, BadZipFile, InstallError, subprocess.TimeoutExpired) as error:
                print(error, file=sys.stderr, flush=True)
                message = str(error) if isinstance(error, InstallError) else "Installation stopped. Check the installer terminal and retry."
                report("failed", message)
            active.unlink()
    finally:
        stop.set()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operator", help="Run the local worker for this exact Northstar username.")
    parser.add_argument("--serve", action="store_true", help="Use the operator and archive configured in .env.")
    args = parser.parse_args()
    STATE.mkdir(parents=True, exist_ok=True)
    try:
        values = installer_settings()
        operator = args.operator or (values.get("NORTHSTAR_DATA_INSTALL_OPERATOR") if args.serve else None)
        if args.serve and not operator:
            raise InstallError("Set NORTHSTAR_DATA_INSTALL_OPERATOR to your Northstar username in .env.")
        with worker_lock():
            if operator:
                serve(operator, archive_source(values))
            else:
                install(lambda _phase, message, _progress=0: print(message, flush=True))
    except (InstallError, OSError, ValueError, KeyError, BadZipFile, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")
    except KeyboardInterrupt:
        parser.exit(130, "Installation stopped. Retry to resume from verified data.\n")


if __name__ == "__main__":
    main()
