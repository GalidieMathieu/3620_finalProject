import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from zipfile import ZipFile

from scripts import install_market_data as installer


class InstallerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.state = self.root / ".cache"
        self.state.mkdir()
        for name, value in (("ROOT", self.root), ("STATE", self.state)):
            patcher = patch.object(installer, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = patch.object(installer, "require_space")
        patcher.start()
        self.addCleanup(patcher.stop)

    def fixture(self, supplied=b"sealed table"):
        table = "data/sql_ready/v1/public/example.csv.gz"
        expected = b"sealed table"
        manifest = json.dumps({"files": [{
            "file": table, "bytes": len(expected), "sha256": hashlib.sha256(expected).hexdigest(),
        }]}).encode()
        archive = self.state / "fixture.zip"
        evidence = {path: b"{}" for path in installer.REQUIRED_EVIDENCE if path.startswith("data/")}
        expected_files = {installer.MANIFEST: manifest, table: expected, **evidence}
        with ZipFile(archive, "w") as zipped:
            zipped.writestr(installer.MANIFEST, manifest)
            zipped.writestr(table, supplied)
            for path, content in evidence.items():
                zipped.writestr(path, content)
            zipped.writestr(installer.INVENTORY, json.dumps({"version": 1, "files": [
                {"file": path, "bytes": len(content), "sha256": hashlib.sha256(content).hexdigest()}
                for path, content in expected_files.items()
            ]}))
            zipped.writestr("../ignored.txt", "Unrelated archive member")
        return archive, table, hashlib.sha256(manifest).hexdigest()

    def test_verified_files_are_reused_and_existing_mismatch_is_preserved(self):
        archive, table, checksum = self.fixture()
        with patch.object(installer, "MANIFEST_SHA", checksum):
            installer.extract(archive, Mock())
            installer.extract(archive, Mock())
            self.assertFalse((self.root / "ignored.txt").exists())
            target = self.root / table
            target.unlink()
            target.write_bytes(b"existing original")
            with self.assertRaisesRegex(installer.InstallError, "Existing file differs"):
                installer.extract(archive, Mock())
            self.assertEqual(target.read_bytes(), b"existing original")

    def test_invalid_archive_member_cannot_publish_manifest(self):
        archive, table, checksum = self.fixture(b"broken table")
        with patch.object(installer, "MANIFEST_SHA", checksum):
            with self.assertRaises(installer.InstallError):
                installer.extract(archive, Mock())
        self.assertFalse((self.root / installer.MANIFEST).exists())
        self.assertFalse((self.root / table).exists())

    def test_download_resumes_only_at_correct_range(self):
        source = installer.ArchiveSource("fixture-drive-id", 9, hashlib.sha256(b"firstlast").hexdigest())
        partial = self.state / (source.sha256 + ".part")
        partial.write_bytes(b"first")
        response = io.BytesIO(b"last")
        response.status = 206
        response.headers = {"Content-Range": "bytes 5-8/9"}
        with patch.object(installer, "urlopen", return_value=response) as fetch:
            archive = installer.download(source, Mock())
        self.assertEqual(fetch.call_args.args[0].get_header("Range"), "bytes=5-")
        self.assertEqual(archive.read_bytes(), b"firstlast")

    def test_missing_evidence_stops_before_download_or_database_access(self):
        receipt = self.root / installer.REQUIRED_EVIDENCE[-1]
        receipt.parent.mkdir(parents=True)
        receipt.write_text("{}")
        with patch.object(installer, "download") as download, patch.object(installer, "docker") as docker:
            with self.assertRaisesRegex(installer.InstallError, "complete portable data.zip"):
                installer.install(Mock())
        download.assert_not_called()
        docker.assert_not_called()

    def test_complete_archive_installs_into_an_empty_data_folder(self):
        receipt = self.root / installer.REQUIRED_EVIDENCE[-1]
        receipt.parent.mkdir(parents=True)
        receipt.write_text("{}")
        archive, table, checksum = self.fixture()
        source = installer.ArchiveSource("fixture-drive-id", archive.stat().st_size, installer.digest(archive))
        report = Mock()
        with patch.object(installer, "MANIFEST_SHA", checksum), patch.object(installer, "download", return_value=archive) as download, \
             patch.object(installer, "docker", return_value=Mock(returncode=0, stdout="")), patch.object(installer, "run_import") as load:
            installer.install(report, source)
            installer.install(report, source)
        download.assert_called_once_with(source, report)
        self.assertEqual(load.call_count, 2)
        self.assertEqual((self.root / table).read_bytes(), b"sealed table")
        self.assertEqual(report.call_args.args, ("complete", "Research tables installed in PostgreSQL.", 100))
