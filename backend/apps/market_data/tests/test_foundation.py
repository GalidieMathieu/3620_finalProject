"""Real PostgreSQL/PostGIS tests using synthetic rows in Django's test database."""
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import GEOSGeometry
from django.core.exceptions import ValidationError
from django.db import connection, transaction, IntegrityError
from django.test import TestCase
from django.utils import timezone

from apps.customer.models import AccountBalance, FinancialAccount, Profile
from apps.market_data.models import DataArtifact, HousingSegment, Instrument, MarketDataset, SpatialFeature, SpatialLayer
from apps.simulation.models import Revision, Scenario, Run
from .helpers import add_artifact, assert_deferred_constraints, digest, make_fixture


class FoundationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create(username='foundation-test-owner')
        cls.other = get_user_model().objects.create(username='foundation-test-other')
        cls.account = FinancialAccount.objects.create(owner_user=cls.owner, name='Test cash', account_kind='cash', currency='USD')
        cls.source, cls.dataset, cls.geography, cls.metric, cls.series, cls.release = make_fixture()
        # No observations exist in this synthetic release; payload kind is fixed at creation.
        cls.spatial_dataset = MarketDataset.objects.create(source=cls.source, code='test_spatial', name='Test spatial', payload_kind='reference')
        from .helpers import make_release
        cls.spatial_release = make_release(cls.spatial_dataset, 'test-spatial-v1')
        cls.artifact = DataArtifact.objects.create(sha256=digest('spatial-test-artifact'), storage_path='test/spatial',
            kind='prepared', content_type='application/octet-stream', size_bytes=1, original_filename='synthetic-only')
        cls.layer = SpatialLayer.objects.create(release=cls.spatial_release, artifact=cls.artifact, source_id='test-boundary',
            layer_name='features', layer_kind='boundary', native_srid=4326, geometry_mode='PUBLISHER_ORIGINAL',
            feature_count=1, source_identifier_kind='test_record_id')

    def reject(self, action):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                action()
                assert_deferred_constraints()

    def feature(self, **changes):
        args=dict(layer=self.layer, source_record_id='test-feature', source_oid='1', native_srid=4326,
            native_geom=GEOSGeometry('POINT(1 2)', srid=4326), geometry_missing=False, geometry_valid=True,
            county_boundary_checked=False, display_candidate=False, property_eligible=False)
        args.update(changes)
        return SpatialFeature(**args)

    def test_composite_owner_guard_rejects_cross_owner_bulk_write(self):
        self.reject(lambda: AccountBalance.objects.bulk_create([AccountBalance(owner_user=self.other, account=self.account,
            balance_on=date(2025,1,1), amount=Decimal('1.25'), valuation_basis='user_entered')]))

    def test_owner_is_immutable_even_for_queryset_update(self):
        self.reject(lambda: FinancialAccount.objects.filter(pk=self.account.pk).update(owner_user=self.other))

    def test_financial_precision_and_negative_source_balance(self):
        row=AccountBalance.objects.create(owner_user=self.owner, account=self.account, balance_on=date(2025,1,1),
            amount=Decimal('-12.12345678'), valuation_basis='statement')
        row.refresh_from_db()
        self.assertEqual(row.amount,Decimal('-12.12345678'))
        row.amount=Decimal('0.123456789')
        with self.assertRaises(ValidationError):row.full_clean()

    def test_native_geometry_orm_does_not_transform_srid_or_coordinates(self):
        feature=self.feature();feature.save();feature.refresh_from_db()
        self.assertEqual(feature.native_geom.srid,4326)
        self.assertEqual(feature.native_geom.coords,(1.0,2.0))

    def test_layer_native_srid_mismatch_is_rejected(self):
        self.reject(lambda: SpatialFeature.objects.bulk_create([self.feature(native_srid=3857,
            native_geom=GEOSGeometry('POINT(1 2)',srid=3857))]))

    def test_geometry_srid_column_mismatch_is_rejected(self):
        self.reject(lambda: SpatialFeature.objects.bulk_create([self.feature(native_srid=3857)]))

    def test_source_invalid_geometry_is_retained_without_repair(self):
        original=GEOSGeometry('POLYGON((0 0,1 1,1 0,0 1,0 0))',srid=4326)
        feature=self.feature(native_geom=original,geometry_valid=False)
        feature.save();feature.refresh_from_db()
        self.assertFalse(feature.native_geom.valid)
        self.assertEqual(bytes(feature.native_geom.ewkb),bytes(original.ewkb))

    def test_unapproved_property_flag_is_rejected(self):
        self.reject(lambda: SpatialFeature.objects.bulk_create([self.feature(property_eligible=True)]))

    def test_reference_finalization_uses_reference_role(self):
        add_artifact(self.spatial_release,'manifest','manifest')
        add_artifact(self.spatial_release,'prepared_observations','prepared')
        self.reject(lambda: type(self.spatial_release).objects.filter(pk=self.spatial_release.pk).update(validation_state='validated',validated_at=timezone.now()))
        add_artifact(self.spatial_release,'prepared_reference','prepared')
        self.spatial_release.validation_state='validated';self.spatial_release.validated_at=timezone.now();self.spatial_release.save()
        self.reject(lambda: SpatialFeature.objects.bulk_create([self.feature()]))

    def test_french_universe_cannot_be_promoted_to_tradable(self):
        self.reject(lambda: Instrument.objects.bulk_create([Instrument(namespace='french_research_universe', external_code='test',
            name='Synthetic research universe',asset_class='equity_us',quote_currency='USD',identity_kind='research_universe',
            source_tradable=True,usage_restriction='research_only')]))

    def test_draft_revision_does_not_allow_run(self):
        scenario=Scenario.objects.create(owner_user=self.owner,name='Synthetic scenario',scenario_type='F01')
        revision=Revision.objects.create(owner_user=self.owner,scenario=scenario,revision_number=1,as_of=date(2025,1,1),
            horizon_months=12,base_currency='USD',input_schema_version='test-only',input_sha256=digest('test-input'))
        self.reject(lambda: Run.objects.bulk_create([Run(owner_user=self.owner,revision=revision,engine_version='test',
            engine_artifact_sha256=digest('test-engine'),conventions_version='test',configuration_sha256=digest('test-config'))]))

    def test_spatial_indexes_exist(self):
        with connection.cursor() as cursor:
            cursor.execute("SELECT indexdef FROM pg_indexes WHERE tablename='market_data_spatial_feature' AND indexdef ILIKE '%gist%'")
            indexes=[row[0] for row in cursor.fetchall()]
        self.assertEqual(len(indexes),2)
        self.assertTrue(any('analysis_geom' in row and 'WHERE' in row for row in indexes))

    def test_exact_bedrooms_cannot_use_null_as_unknown(self):
        self.reject(lambda: HousingSegment.objects.bulk_create([HousingSegment(series=self.series,
            property_type_code='test',bedroom_definition='exact',bedrooms_min=None,bedrooms_max=None,
            rent_measurement='unknown',publisher_segment_label='Synthetic',projection_version='test')]))

    def test_declared_profile_json_limit_and_timezone(self):
        profile=Profile(owner_user=self.owner,onboarding_answers={'test':'x'*65536})
        with self.assertRaises(ValidationError):profile.full_clean()
        profile.onboarding_answers={};profile.timezone='Not/A_Real_Zone'
        with self.assertRaises(ValidationError):profile.full_clean()

    def test_french_namespace_cannot_claim_a_tradable_identity(self):
        self.reject(lambda: Instrument.objects.bulk_create([Instrument(namespace='french_research_universe',external_code='test',
            name='Synthetic',asset_class='equity_us',quote_currency='USD',identity_kind='tradable_instrument_reference',
            source_tradable=False,usage_restriction='research_only')]))
