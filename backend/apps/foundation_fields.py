"""Typed foundation fields; native spatial evidence never transforms implicitly."""
from decimal import Decimal
import json
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError
from django.contrib.gis.db.models import GeometryField
from django.db import models


def finite_decimal(value):
    if value is not None and not Decimal(value).is_finite():
        raise ValidationError('A finite decimal is required.')


def json_object(value):
    bounded_json_object(value, 1024 * 1024)


def bounded_json_object(value, limit):
    try:
        if not isinstance(value, dict):
            raise ValueError()
        text = json.dumps(value, allow_nan=False, ensure_ascii=False)
        if len(text.encode('utf-8')) > limit:
            raise ValueError()
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValidationError('A finite JSON object within the declared byte limit is required.') from exc


class FixedCharField(models.CharField):
    def db_type(self, connection):
        return 'char(%s)' % self.max_length


class NativeGeometryField(GeometryField):
    """Unconstrained SRID storage, with a separate native_srid SQL guard."""
    def __init__(self, *args, **kwargs):
        kwargs['srid'] = -1
        super().__init__(*args, **kwargs)

    def db_type(self, connection):
        return 'geometry'

    def get_srid(self, obj):
        if obj.srid is None or obj.srid < 1:
            raise ValidationError('Native geometry must declare its actual source SRID.')
        return obj.srid

    def get_placeholder(self, value, compiler, connection):
        return '%s'


class AnalysisGeometryField(GeometryField):
    def get_prep_value(self, value):
        obj = super().get_prep_value(value)
        if obj is not None and obj.srid != self.srid:
            raise ValidationError('Analysis geometry requires an explicit, documented transformation.')
        return obj


class FoundationModel(models.Model):
    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if hasattr(self, 'bedroom_definition'):
            kind, low, high = self.bedroom_definition, self.bedrooms_min, self.bedrooms_max
            valid = ((kind in ('unsegmented','unreported') and low is None and high is None)
                     or (kind=='exact' and low is not None and high is not None and low>=0 and low==high)
                     or (kind=='range' and low is not None and high is not None and 0<=low<=high)
                     or (kind=='open_ended' and low is not None and low>=0 and high is None))
            if not valid:
                raise ValidationError({'bedroom_definition':'Bedroom bounds must match the declared definition.'})
        if hasattr(self, 'timezone'):
            try:
                ZoneInfo(self.timezone)
            except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
                raise ValidationError({'timezone':'A valid IANA timezone is required.'}) from exc
