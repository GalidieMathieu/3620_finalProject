"""Database-domain validation only; prepared-bundle verification belongs to B2."""
from decimal import Decimal, InvalidOperation
import json

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator

sha256_validator = RegexValidator(r'\A[a-f0-9]{64}\Z', 'Use a lowercase SHA-256 digest.')


def validate_identifier(value):
    if not value.strip() or any(ord(char) < 32 for char in value):
        raise ValidationError('An identifier must be nonblank and contain no control characters.')


def validate_storage_path(value):
    # This is a private store key, not a supplied filesystem path. B2 must also
    # check real filesystem containment/symlinks when it copies verified bytes.
    if ('\\' in value or ':' in value or '\x00' in value
            or any(part in ('', '.', '..') for part in value.split('/'))):
        raise ValidationError('Use a canonical relative POSIX path within the artifact store.')


def validate_finite(value):
    try:
        finite = Decimal(str(value)).is_finite()
    except (InvalidOperation, ValueError):
        finite = False
    if not finite:
        raise ValidationError('An observation must be a finite decimal, never a missing-value sentinel.')


def validate_metadata(value):
    """Retain source-specific metadata as a bounded object, without credentials."""
    if not isinstance(value, dict):
        raise ValidationError('Metadata must be a JSON object.')
    try:
        encoded = json.dumps(value, allow_nan=False, ensure_ascii=False).encode('utf-8')
    except (ValueError, TypeError, RecursionError) as error:
        raise ValidationError('Metadata must contain finite, JSON-compatible values.') from error
    if len(encoded) > 16384:
        raise ValidationError('Metadata exceeds the 16 KiB limit; retain large reports as artifacts.')

    def inspect(item, depth=0):
        if depth > 8:
            raise ValidationError('Metadata nesting exceeds eight levels.')
        if isinstance(item, dict):
            for key, child in item.items():
                normalized = str(key).lower().replace('-', '_')
                if normalized in {'password', 'secret', 'token', 'api_key', 'authorization', 'credentials'}:
                    raise ValidationError('Credentials must not be stored in metadata.')
                inspect(child, depth + 1)
        elif isinstance(item, list):
            for child in item:
                inspect(child, depth + 1)

    inspect(value)
