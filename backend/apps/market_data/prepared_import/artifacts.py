"""Bounded no-follow reads and immutable, private content-addressed snapshots."""

from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import stat
import tempfile

from django.conf import settings

from .errors import ImportRejected


def strict_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ImportRejected('JSON_DUPLICATE_KEY', 'JSON object repeats a key')
            result[key] = value
        return result

    try:
        return json.loads(
            data,
            object_pairs_hook=pairs,
            parse_constant=lambda _: (_ for _ in ()).throw(ValueError()),
        )
    except (ValueError, UnicodeError, RecursionError) as error:
        raise ImportRejected('JSON_INVALID', 'Malformed or nonfinite JSON') from error


def safe_path(root, relative):
    if (
        not isinstance(relative, str)
        or not relative
        or '\\' in relative
        or ':' in relative
        or '\x00' in relative
    ):
        raise ImportRejected(
            'UNSAFE_PATH', 'Only canonical relative paths are accepted'
        )
    if any(part in ('', '.', '..') for part in relative.split('/')):
        raise ImportRejected('UNSAFE_PATH', 'Traversal or noncanonical path rejected')
    root = Path(root).resolve()
    path = root / relative
    for component in [path, *path.parents]:
        if component == root:
            break
        if component.is_symlink() or (
            hasattr(component, 'is_junction') and component.is_junction()
        ):
            raise ImportRejected('SYMLINK', 'Linked input paths are not accepted')
    if not path.resolve().is_relative_to(root):
        raise ImportRejected('UNSAFE_PATH', 'Path escapes the input root')
    return path


@contextmanager
def safe_open(root, relative, limit):
    path = safe_path(root, relative)
    descriptors = []
    stream = None
    try:
        if os.open in os.supports_dir_fd and hasattr(os, 'O_NOFOLLOW'):
            current = os.open(
                Path(root).resolve(), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            )
            descriptors.append(current)
            parts = relative.split('/')
            for part in parts[:-1]:
                current = os.open(
                    part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=current
                )
                descriptors.append(current)
            fd = os.open(
                parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=current
            )
            stream = os.fdopen(fd, 'rb')
        else:
            stream = path.open('rb')
            safe_path(root, relative)
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
            raise ImportRejected('FILE_LIMIT', 'Input is not a bounded regular file')
        yield stream
    except (FileNotFoundError, NotADirectoryError) as error:
        raise ImportRejected(
            'FILE_MISSING', 'A declared input file is missing'
        ) from error
    except OSError as error:
        raise ImportRejected(
            'FILE_ACCESS', 'Input file could not be safely opened'
        ) from error
    finally:
        if stream is not None:
            stream.close()
        for descriptor in reversed(descriptors):
            os.close(descriptor)


@dataclass(frozen=True)
class VerifiedFile:
    path: Path
    digest: str
    size: int
    relative: str
    kind: str


class ArtifactStore:
    def __init__(self, input_root):
        self.input_root = Path(input_root).resolve()
        self.root = Path(settings.MARKET_ARTIFACT_ROOT).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.cache = {}
        self.checked_store = set()
        self.private_tokens = [
            value.encode()
            for key, value in os.environ.items()
            if any(
                name in key.upper()
                for name in ('PASSWORD', 'SECRET', 'API_KEY', 'TOKEN')
            )
            and len(value) >= 16
        ]

    def _hash_stream(self, stream, limit, target=None):
        digest, size, tail = hashlib.sha256(), 0, b''
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            size += len(block)
            if size > limit:
                raise ImportRejected(
                    'FILE_LIMIT', 'Input exceeded its configured byte limit'
                )
            content = tail + block
            if (
                any(token in content for token in self.private_tokens)
                or b'-----BEGIN PRIVATE KEY-----' in content
            ):
                raise ImportRejected(
                    'CREDENTIAL_CONTENT',
                    'Private credential content is not a market artifact',
                )
            tail = content[-4096:]
            digest.update(block)
            if target is not None:
                target.write(block)
        return digest.hexdigest(), size

    def _install(self, stream, relative, expected, kind, limit):
        if expected is not None:
            destination = safe_path(self.root, f'sha256/{expected[:2]}/{expected}')
            if destination.exists():
                actual, size = self._hash_stream(stream, limit)
                if actual != expected:
                    raise ImportRejected(
                        'HASH_MISMATCH',
                        'Declared SHA-256 does not match the input bytes',
                    )
                if expected not in self.checked_store:
                    with destination.open('rb') as existing:
                        if (
                            hashlib.file_digest(existing, 'sha256').hexdigest()
                            != expected
                        ):
                            raise ImportRejected(
                                'STORE_CORRUPT',
                                'A retained immutable artifact is corrupt',
                            )
                    self.checked_store.add(expected)
                return VerifiedFile(destination, actual, size, relative, kind)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                dir=self.root, prefix='.verify-', delete=False
            ) as target:
                temporary = Path(target.name)
                actual, size = self._hash_stream(stream, limit, target)
                target.flush()
                os.fsync(target.fileno())
            if expected is not None and actual != expected:
                raise ImportRejected(
                    'HASH_MISMATCH', 'Declared SHA-256 does not match the input bytes'
                )
            storage = f'sha256/{actual[:2]}/{actual}'
            destination = safe_path(self.root, storage)
            destination.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.link(temporary, destination)
                destination.chmod(0o440)
            except FileExistsError:
                with destination.open('rb') as existing:
                    if hashlib.file_digest(existing, 'sha256').hexdigest() != actual:
                        raise ImportRejected(
                            'STORE_CORRUPT', 'A retained immutable artifact is corrupt'
                        )
            self.checked_store.add(actual)
            return VerifiedFile(destination, actual, size, relative, kind)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def verify(self, relative, expected, kind, limit=None):
        if not isinstance(expected, str) or not re.fullmatch('[a-f0-9]{64}', expected):
            raise ImportRejected('HASH_INVALID', 'Expected a lowercase SHA-256 digest')
        key = (relative, expected, kind)
        if key not in self.cache:
            maximum = limit or settings.MARKET_MAX_ARTIFACT_BYTES
            with safe_open(self.input_root, relative, maximum) as stream:
                self.cache[key] = self._install(
                    stream, relative, expected, kind, maximum
                )
        return self.cache[key]

    def bytes(self, data, name, kind):
        return self._install(
            io.BytesIO(data), name, None, kind, settings.MARKET_MAX_JSON_BYTES
        )

    def json(self, relative, expected, kind):
        verified = self.verify(relative, expected, kind, settings.MARKET_MAX_JSON_BYTES)
        return verified, strict_json(verified.path.read_bytes())
