"""Validated foundation models; generated from the v1 catalog plus v1.1 amendment."""
from decimal import Decimal
from django.db import models
from django.db.models import F, Q
from functools import partial
from django.contrib.postgres.indexes import GistIndex
from django.db.models.functions import Now
from django.utils import timezone as django_timezone
from apps.foundation_fields import (FoundationModel, FixedCharField, NativeGeometryField, AnalysisGeometryField, finite_decimal, bounded_json_object)


class AcquisitionEvent(FoundationModel):
    'Receipt-level acquisition lineage, separate from byte-deduplicated DataArtifact and importer attempts.'
    id = models.BigAutoField(primary_key=True)
    dataset = models.ForeignKey('market_data.MarketDataset', on_delete=models.PROTECT, related_name='+', db_column='dataset_id', db_index=False)
    artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='artifact_id')
    receipt_artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='receipt_artifact_id', null=True, blank=True)
    event_fingerprint = FixedCharField(max_length=64)
    acquired_at = models.DateTimeField(null=True, blank=True)
    recorded_at = models.DateTimeField(db_default=Now(), default=django_timezone.now)
    locally_documented_url = models.CharField(max_length=2048, null=True, blank=True)
    origin = models.CharField(max_length=40)
    source_version_label = models.CharField(max_length=255, null=True, blank=True)
    receipt_metadata = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=16384)], blank=True, db_default={})

    class Meta:
        db_table = 'market_data_acquisition_event'
        constraints = [
            models.UniqueConstraint(fields=['dataset', 'event_fingerprint'], name='ns_ee143acc81129ac2ad9'),
            models.CheckConstraint(condition=Q(event_fingerprint__regex=r'^[a-f0-9]{64}$'), name='ns_5cd11b3196202a5b4b4'),
        ]
        indexes = [
        ]


class SpatialLayer(FoundationModel):
    'One immutable source layer per selected dataset release, not a unique-property population.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='artifact_id')
    source_id = models.CharField(max_length=160)
    layer_name = models.CharField(max_length=100)
    layer_kind = models.CharField(max_length=30, choices=(('parcel_basic', 'parcel_basic'), ('parcel_lir', 'parcel_lir'), ('address', 'address'), ('tax_area', 'tax_area'), ('boundary', 'boundary')))
    native_srid = models.IntegerField(choices=((3857, 3857), (26912, 26912), (4326, 4326)))
    geometry_mode = models.CharField(max_length=80)
    source_vintage_label = models.CharField(max_length=255, null=True, blank=True)
    feature_count = models.BigIntegerField()
    source_identifier_kind = models.CharField(max_length=40)
    descriptor = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=131072)], blank=True, db_default={})

    class Meta:
        db_table = 'market_data_spatial_layer'
        constraints = [
            models.UniqueConstraint(fields=['release', 'source_id', 'layer_name'], name='ns_dd38070b8c131d281b0'),
            models.UniqueConstraint(fields=['id', 'native_srid'], name='ns_4c69fe46de57def05cd'),
            models.CheckConstraint(condition=Q(layer_kind__in=('parcel_basic', 'parcel_lir', 'address', 'tax_area', 'boundary')), name='ns_8bfaaba58e177bf0438'),
            models.CheckConstraint(condition=Q(native_srid__in=(3857, 26912, 4326)), name='ns_f79dc3a81809a1752ff'),
            models.CheckConstraint(condition=Q(feature_count__isnull=True) | Q(feature_count__gte=0), name='ns_c5396edf25c9f19ded5'),
        ]
        indexes = [
        ]


class SpatialFeature(FoundationModel):
    'Source-snapshot feature with native geometry and attributes; not a stable economic property.'
    id = models.BigAutoField(primary_key=True)
    layer = models.ForeignKey('market_data.SpatialLayer', on_delete=models.PROTECT, related_name='+', db_column='layer_id', db_index=False)
    source_record_id = models.CharField(max_length=255)
    source_oid = models.CharField(max_length=160)
    native_srid = models.IntegerField()
    native_geom = NativeGeometryField(spatial_index=True, null=True, blank=True)
    analysis_geom = AnalysisGeometryField(srid=26912, spatial_index=False, null=True, blank=True)
    county_fips = models.CharField(max_length=5, null=True, blank=True)
    source_vintage = models.CharField(max_length=255, null=True, blank=True)
    geometry_missing = models.BooleanField()
    geometry_valid = models.BooleanField()
    county_boundary_checked = models.BooleanField(db_default=False, default=False)
    outside_source_county = models.BooleanField(null=True, blank=True)
    crosses_county_boundary = models.BooleanField(null=True, blank=True)
    display_candidate = models.BooleanField(db_default=False, default=False)
    property_eligible = models.BooleanField(db_default=False, default=False)
    native_attributes = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=131072)], blank=True, db_default={})
    quality_details = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=32768)], blank=True, db_default={})

    class Meta:
        db_table = 'market_data_spatial_feature'
        constraints = [
            models.UniqueConstraint(fields=['layer', 'source_record_id'], name='ns_86c0fec3c9140433125'),
        ]
        indexes = [
            models.Index(fields=['layer', 'source_oid'], name='ns_a9126138e4db3c57c2c'),
            models.Index(fields=['county_fips'], name='ns_90a2a570a3c01ad9a88'),
            GistIndex(fields=['analysis_geom'], condition=Q(analysis_geom__isnull=False), name='ns_analysis_geom_gist'),
        ]


class GeographyFeature(FoundationModel):
    'Versioned many-to-many link from source geography to documented boundary feature components.'
    id = models.BigAutoField(primary_key=True)
    geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='geography_id', db_index=False)
    feature = models.ForeignKey('market_data.SpatialFeature', on_delete=models.PROTECT, related_name='+', db_column='feature_id')
    mapping_method = models.CharField(max_length=60)
    review_state = models.CharField(max_length=20, db_default='candidate', default='candidate', choices=(('candidate', 'candidate'), ('reviewed', 'reviewed'), ('rejected', 'rejected')))
    evidence_artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='evidence_artifact_id')

    class Meta:
        db_table = 'market_data_geography_feature'
        constraints = [
            models.UniqueConstraint(fields=['geography', 'feature'], name='ns_12e467b4a60f43af7cc'),
            models.CheckConstraint(condition=Q(review_state__in=('candidate', 'reviewed', 'rejected')), name='ns_04f91f7931a6cdf8c8c'),
        ]
        indexes = [
        ]


class GeographyRelation(FoundationModel):
    'Explicit reviewed or candidate cross-namespace/overlapping geography mappings; no universal parent_id.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    from_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='from_geography_id')
    to_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='to_geography_id')
    relation_kind = models.CharField(max_length=40)
    method_code = models.CharField(max_length=80)
    review_state = models.CharField(max_length=20, db_default='candidate', default='candidate')
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    evidence_artifact = models.ForeignKey('market_data.DataArtifact', on_delete=models.PROTECT, related_name='+', db_column='evidence_artifact_id')
    limitations = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=16384)], blank=True, db_default={})

    class Meta:
        db_table = 'market_data_geography_relation'
        constraints = [
            models.UniqueConstraint(fields=['release', 'from_geography', 'to_geography', 'relation_kind', 'method_code'], name='ns_9aaa9f52fccb48d2fb4'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_3b919d30b795a86f748'),
        ]
        indexes = [
        ]


class CoveragePolicy(FoundationModel):
    'Versioned customer-display/coverage policy with immutable evidence.'
    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=100)
    version = models.CharField(max_length=100)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id')
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    description = models.TextField()

    class Meta:
        db_table = 'market_data_coverage_policy'
        constraints = [
            models.UniqueConstraint(fields=['code', 'version'], name='ns_c8236eb27459d36b313'),
            models.CheckConstraint(condition=Q(effective_to__isnull=True) | Q(effective_from__isnull=True) | Q(effective_to__gte=F('effective_from')), name='ns_5b77923ea2ccf302b86'),
        ]
        indexes = [
        ]


class CoverageRule(FoundationModel):
    'Distinct display approval, boundary review and exact property-eligibility status per policy/geography.'
    id = models.BigAutoField(primary_key=True)
    policy = models.ForeignKey('market_data.CoveragePolicy', on_delete=models.PROTECT, related_name='+', db_column='policy_id', db_index=False)
    geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='geography_id')
    display_allowed = models.BooleanField(db_default=False, default=False)
    requires_boundary_review = models.BooleanField(db_default=True, default=True)
    property_eligibility_state = models.CharField(max_length=20, db_default='not_assessed', default='not_assessed', choices=(('not_assessed', 'not_assessed'), ('review_required', 'review_required'), ('excluded', 'excluded')))
    source_flags = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=16384)], blank=True, db_default={})

    class Meta:
        db_table = 'market_data_coverage_rule'
        constraints = [
            models.UniqueConstraint(fields=['policy', 'geography'], name='ns_56f946495aff84cf554'),
            models.CheckConstraint(condition=Q(property_eligibility_state__in=('not_assessed', 'review_required', 'excluded')), name='ns_47bbe45079601a6d204'),
        ]
        indexes = [
        ]


class AddressParcelMatch(FoundationModel):
    'One recorded confidence outcome per address and relation release.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    address_feature = models.ForeignKey('market_data.SpatialFeature', on_delete=models.PROTECT, related_name='+', db_column='address_feature_id')
    literal_source_parcel_identifier = models.CharField(max_length=255, null=True, blank=True)
    classification = models.CharField(max_length=50, choices=(('VERIFIED_IDENTIFIER_MATCH', 'VERIFIED_IDENTIFIER_MATCH'), ('UNIQUE_SPATIAL_CANDIDATE', 'UNIQUE_SPATIAL_CANDIDATE'), ('AMBIGUOUS_MATCH', 'AMBIGUOUS_MATCH'), ('CONFLICTING_INFORMATION', 'CONFLICTING_INFORMATION'), ('UNMATCHED', 'UNMATCHED')))
    property_specific_use_approved = models.BooleanField(db_default=False, default=False)

    class Meta:
        db_table = 'market_data_address_parcel_match'
        constraints = [
            models.UniqueConstraint(fields=['release', 'address_feature'], name='ns_c42244eb404ecb639c1'),
            models.CheckConstraint(condition=Q(classification__in=('VERIFIED_IDENTIFIER_MATCH', 'UNIQUE_SPATIAL_CANDIDATE', 'AMBIGUOUS_MATCH', 'CONFLICTING_INFORMATION', 'UNMATCHED')), name='ns_8497f39db0f98561568'),
        ]
        indexes = [
        ]


class AddressParcelCandidate(FoundationModel):
    'Exploded JSON-array candidate edges; preserve all alternatives without selecting ownership.'
    id = models.BigAutoField(primary_key=True)
    match = models.ForeignKey('market_data.AddressParcelMatch', on_delete=models.PROTECT, related_name='+', db_column='match_id', db_index=False)
    parcel_feature = models.ForeignKey('market_data.SpatialFeature', on_delete=models.PROTECT, related_name='+', db_column='parcel_feature_id')
    position = models.IntegerField()

    class Meta:
        db_table = 'market_data_address_parcel_candidate'
        constraints = [
            models.UniqueConstraint(fields=['match', 'parcel_feature'], name='ns_13064b6b247dcdc8dbc'),
            models.UniqueConstraint(fields=['match', 'position'], name='ns_0f121fc9a108d687c01'),
            models.CheckConstraint(condition=Q(position__isnull=True) | Q(position__gte=0), name='ns_225c4a7b7d523687f5c'),
        ]
        indexes = [
        ]


class ParcelTaxGroup(FoundationModel):
    'Grouped district/vintage review result with represented parcel count, not per-property tax bill.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    parcel_layer = models.ForeignKey('market_data.SpatialLayer', on_delete=models.PROTECT, related_name='+', db_column='parcel_layer_id')
    county_fips = models.CharField(max_length=5)
    county_ordinal = models.CharField(max_length=2)
    tax_district_source = models.CharField(max_length=255, null=True, blank=True)
    source_asof_vintage = models.CharField(max_length=255, null=True, blank=True)
    rate_year = models.SmallIntegerField()
    classification = models.CharField(max_length=50)
    represented_feature_count = models.BigIntegerField()
    assessment_year_verified = models.BooleanField(db_default=False, default=False)
    property_specific_use_approved = models.BooleanField(db_default=False, default=False)

    class Meta:
        db_table = 'market_data_parcel_tax_group'
        constraints = [
            models.UniqueConstraint(fields=['release', 'parcel_layer', 'tax_district_source', 'source_asof_vintage', 'rate_year'], name='ns_3c732046b6541b2d047', nulls_distinct=False),
            models.CheckConstraint(condition=Q(represented_feature_count__isnull=True) | Q(represented_feature_count__gte=0), name='ns_6f48266134246b0d0bd'),
        ]
        indexes = [
        ]


class ParcelTaxCandidateKey(FoundationModel):
    'Exploded native tax-key candidates linked only by verified tax-year/county/area/extension identity.'
    id = models.BigAutoField(primary_key=True)
    group = models.ForeignKey('market_data.ParcelTaxGroup', on_delete=models.PROTECT, related_name='+', db_column='group_id', db_index=False)
    tax_area_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='tax_area_geography_id')
    position = models.IntegerField()

    class Meta:
        db_table = 'market_data_parcel_tax_candidate_key'
        constraints = [
            models.UniqueConstraint(fields=['group', 'tax_area_geography'], name='ns_1d61fb9c08c1cd5fdf9'),
            models.UniqueConstraint(fields=['group', 'position'], name='ns_184d1b9f83458cbf60c'),
            models.CheckConstraint(condition=Q(position__isnull=True) | Q(position__gte=0), name='ns_62a6671465226101bee'),
        ]
        indexes = [
        ]


class ZipCountyCrosswalk(FoundationModel):
    'Direction-specific postal ZIP/county allocation ratios with native source period.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    postal_zip_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='postal_zip_geography_id')
    county_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='county_geography_id')
    direction = models.CharField(max_length=20, choices=(('zip_to_county', 'zip_to_county'), ('county_to_zip', 'county_to_zip')))
    source_year = models.SmallIntegerField()
    source_quarter = models.SmallIntegerField()
    ratio_origin_code = models.CharField(max_length=5)
    res_ratio = models.DecimalField(max_digits=38, decimal_places=30, validators=[finite_decimal])
    bus_ratio = models.DecimalField(max_digits=38, decimal_places=30, validators=[finite_decimal])
    oth_ratio = models.DecimalField(max_digits=38, decimal_places=30, validators=[finite_decimal])
    tot_ratio = models.DecimalField(max_digits=38, decimal_places=30, validators=[finite_decimal])
    property_specific_use_approved = models.BooleanField(db_default=False, default=False)

    class Meta:
        db_table = 'market_data_zip_county_crosswalk'
        constraints = [
            models.UniqueConstraint(fields=['release', 'direction', 'postal_zip_geography', 'county_geography', 'source_year', 'source_quarter'], name='ns_a6bf34fec1c50f62226'),
            models.CheckConstraint(condition=Q(direction__in=('zip_to_county', 'county_to_zip')), name='ns_080e4c1f0febd83c966'),
            models.CheckConstraint(condition=Q(res_ratio__isnull=True) | (Q(res_ratio__gte=Decimal('-99999999.999999999999999999999999999999')) & Q(res_ratio__lte=Decimal('99999999.999999999999999999999999999999'))), name='ns_40ecdc6572e1df15a71'),
            models.CheckConstraint(condition=Q(bus_ratio__isnull=True) | (Q(bus_ratio__gte=Decimal('-99999999.999999999999999999999999999999')) & Q(bus_ratio__lte=Decimal('99999999.999999999999999999999999999999'))), name='ns_f49a437d842e16b6ab7'),
            models.CheckConstraint(condition=Q(oth_ratio__isnull=True) | (Q(oth_ratio__gte=Decimal('-99999999.999999999999999999999999999999')) & Q(oth_ratio__lte=Decimal('99999999.999999999999999999999999999999'))), name='ns_116c72ffafc622ee330'),
            models.CheckConstraint(condition=Q(tot_ratio__isnull=True) | (Q(tot_ratio__gte=Decimal('-99999999.999999999999999999999999999999')) & Q(tot_ratio__lte=Decimal('99999999.999999999999999999999999999999'))), name='ns_800a297896ae143d92b'),
        ]
        indexes = [
        ]


class TaxNomenclature(FoundationModel):
    'Retained duplicate-native-key descriptions/page evidence without certifying applicability.'
    id = models.BigAutoField(primary_key=True)
    release = models.ForeignKey('market_data.DatasetRelease', on_delete=models.PROTECT, related_name='+', db_column='release_id', db_index=False)
    tax_area_geography = models.ForeignKey('market_data.Geography', on_delete=models.PROTECT, related_name='+', db_column='tax_area_geography_id')
    source_row_number = models.IntegerField()
    tax_year = models.SmallIntegerField()
    nomenclature = models.TextField()
    source_page = models.SmallIntegerField()

    class Meta:
        db_table = 'market_data_tax_nomenclature'
        constraints = [
            models.UniqueConstraint(fields=['release', 'source_row_number'], name='ns_bb3186c11fc40473266'),
        ]
        indexes = [
        ]


class HousingSegment(FoundationModel):
    'Typed query projection of a source series segment; cannot create segmentation absent from source.'
    series = models.OneToOneField('market_data.MarketSeries', on_delete=models.PROTECT, related_name='+', db_column='series_id', db_index=False, primary_key=True)
    property_type_code = models.CharField(max_length=60)
    bedroom_definition = models.CharField(max_length=20, choices=(('unsegmented', 'unsegmented'), ('exact', 'exact'), ('range', 'range'), ('open_ended', 'open_ended'), ('unreported', 'unreported')))
    bedrooms_min = models.SmallIntegerField(null=True, blank=True)
    bedrooms_max = models.SmallIntegerField(null=True, blank=True)
    rent_measurement = models.CharField(max_length=30, choices=(('not_applicable', 'not_applicable'), ('asking', 'asking'), ('executed', 'executed'), ('gross_survey', 'gross_survey'), ('gross_policy', 'gross_policy'), ('typical_market', 'typical_market'), ('index', 'index'), ('unknown', 'unknown')))
    utilities_included = models.BooleanField(null=True, blank=True)
    publisher_segment_label = models.TextField()
    projection_version = models.CharField(max_length=80)

    class Meta:
        db_table = 'market_data_housing_segment'
        constraints = [
            models.CheckConstraint(condition=Q(bedroom_definition__in=('unsegmented', 'exact', 'range', 'open_ended', 'unreported')), name='ns_665896ed659579855c2'),
            models.CheckConstraint(condition=Q(rent_measurement__in=('not_applicable', 'asking', 'executed', 'gross_survey', 'gross_policy', 'typical_market', 'index', 'unknown')), name='ns_7f2f68cb13d1eb8b290'),
        ]
        indexes = [
        ]


class Instrument(FoundationModel):
    'Source-identified investment/cash/security reference; no fabricated prices or recommendations.'
    id = models.BigAutoField(primary_key=True)
    namespace = models.CharField(max_length=100)
    external_code = models.CharField(max_length=160)
    name = models.CharField(max_length=255)
    asset_class = models.CharField(max_length=40, choices=(('cash', 'cash'), ('deposit', 'deposit'), ('bond', 'bond'), ('equity_fund', 'equity_fund'), ('equity', 'equity'), ('REIT', 'REIT'), ('commodity', 'commodity'), ('crypto', 'crypto'), ('derivative', 'derivative'), ('private_product', 'private_product'), ('listed_real_estate', 'listed_real_estate'), ('equity_us', 'equity_us'), ('equity_developed_ex_us', 'equity_developed_ex_us')))
    quote_currency = FixedCharField(max_length=3)
    source_dataset = models.ForeignKey('market_data.MarketDataset', on_delete=models.PROTECT, related_name='+', db_column='source_dataset_id', null=True, blank=True)
    definition = models.JSONField(default=dict, validators=[partial(bounded_json_object, limit=32768)], blank=True, db_default={})
    identity_kind = models.CharField(max_length=40, db_default='unspecified', default='unspecified', choices=(('tradable_instrument_reference', 'tradable_instrument_reference'), ('market_index', 'market_index'), ('research_universe', 'research_universe'), ('return_proxy', 'return_proxy'), ('unspecified', 'unspecified')))
    source_tradable = models.BooleanField(null=True, blank=True)
    usage_restriction = models.CharField(max_length=30, db_default='research_only', default='research_only', choices=(('research_only', 'research_only'), ('product_reference', 'product_reference')))

    class Meta:
        db_table = 'market_data_instrument'
        constraints = [
            models.UniqueConstraint(fields=['namespace', 'external_code'], name='ns_1c8907ea930747cea5e'),
            models.CheckConstraint(condition=Q(asset_class__in=('cash', 'deposit', 'bond', 'equity_fund', 'equity', 'REIT', 'commodity', 'crypto', 'derivative', 'private_product', 'listed_real_estate', 'equity_us', 'equity_developed_ex_us')), name='ns_2986f945b2b48eb776b'),
            models.CheckConstraint(condition=Q(identity_kind__in=('tradable_instrument_reference', 'market_index', 'research_universe', 'return_proxy', 'unspecified')), name='ns_195f9425496041b7ab5'),
            models.CheckConstraint(condition=Q(usage_restriction__in=('research_only', 'product_reference')), name='ns_5b541ebba82c76f59d0'),
            models.CheckConstraint(condition=Q(quote_currency__isnull=True) | Q(quote_currency__regex=r'^[A-Z]{3}$'), name='ns_3db47dd6ff641791cff'),
        ]
        indexes = [
        ]


class InstrumentSeries(FoundationModel):
    'Explicit instrument-to-existingseries attachment and return-definition metadata.'
    series = models.OneToOneField('market_data.MarketSeries', on_delete=models.PROTECT, related_name='+', db_column='series_id', db_index=False, primary_key=True)
    instrument = models.ForeignKey('market_data.Instrument', on_delete=models.PROTECT, related_name='+', db_column='instrument_id')
    return_basis = models.CharField(max_length=30, choices=(('price_level', 'price_level'), ('price_return', 'price_return'), ('total_return_index', 'total_return_index'), ('total_return', 'total_return'), ('yield', 'yield'), ('distribution', 'distribution')))
    currency = FixedCharField(max_length=3)
    distribution_treatment = models.CharField(max_length=80)
    price_adjustment = models.CharField(max_length=80)
    calendar_code = models.CharField(max_length=80)

    class Meta:
        db_table = 'market_data_instrument_series'
        constraints = [
            models.CheckConstraint(condition=Q(return_basis__in=('price_level', 'price_return', 'total_return_index', 'total_return', 'yield', 'distribution')), name='ns_ea778810abdc05c4c70'),
            models.CheckConstraint(condition=Q(currency__isnull=True) | Q(currency__regex=r'^[A-Z]{3}$'), name='ns_c855904961715680e0d'),
        ]
        indexes = [
        ]
