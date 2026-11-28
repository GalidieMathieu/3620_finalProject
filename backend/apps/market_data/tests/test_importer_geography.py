from datetime import date
from decimal import Decimal

from django.test import SimpleTestCase

from apps.market_data.prepared_import.errors import ImportRejected
from apps.market_data.prepared_import.policies import POLICIES
from apps.market_data.prepared_import.readers import Row
from apps.market_data.prepared_import.validation import (
    geography_index,
    validate_geography,
)


class GeographicImportTests(SimpleTestCase):
    def validate(self, dataset, record, **document):
        policy = POLICIES[dataset]
        fields = dict(
            geography_namespace=record['namespace'],
            geography_code=record['code'],
            boundary_version=record['boundary_version'],
            geography_name=record['name'],
            geography_level=record['level'],
        )
        row = Row(
            fields, Decimal(1), date(2024, 1, 1), None, None, {'geography': record}, 2
        )
        document['geographies'] = [record]
        return validate_geography(row, policy, document, geography_index(document))

    def record(self, namespace, code, level, **flags):
        return dict(
            namespace=namespace,
            code=code,
            name='Synthetic source geography',
            level=level,
            boundary_version='unknown_source_boundary_version',
            property_address_eligible=False,
            market_data_display_eligible=True,
            research_only=False,
            **flags,
        )

    def test_city_display_is_independent_of_address_and_boundary_review(self):
        for name, municipal in [
            ('Salt Lake City', '67000'),
            ('Lehi', '44320'),
            ('Draper', '20120'),
        ]:
            with self.subTest(city=name):
                item = self.record(
                    'zillow_city',
                    f'fixture-{municipal}',
                    'city',
                    municipal_fips_reference=municipal,
                    boundary_review_required=True,
                )
                item['name'] = name
                accepted = self.validate(
                    'zillow_zhvi_city_uc_sfrcondo_tier_0_33_0_67_sm_sa_month',
                    item,
                    municipal_display_allowlist=[
                        dict(
                            municipal_fips=municipal,
                            market_data_display_eligible=True,
                            property_address_eligible=False,
                        )
                    ],
                )
                self.assertFalse(accepted['property_address_eligible'])
                self.assertTrue(accepted['boundary_review_required'])

    def test_zip_keeps_uncertainty_and_cannot_be_substituted_by_zcta(self):
        item = self.record(
            'zillow_zip',
            'fixture-zip',
            'zip',
            postal_zip='84020',
            zip_is_not_zcta=True,
            display_requires_scope_label=True,
        )
        candidates = [
            dict(
                postal_zip='84020',
                property_address_eligible=False,
                boundary_review_required=True,
            )
        ]
        dataset = 'zillow_zori_zip_uc_sfrcondomfr_sm_month'
        self.validate(dataset, item, approximate_zip_candidates=candidates)
        item['display_requires_scope_label'] = False
        with self.assertRaises(ImportRejected) as error:
            self.validate(dataset, item, approximate_zip_candidates=candidates)
        self.assertEqual(error.exception.code, 'ZIP_UNCERTAINTY')
        item['namespace'] = 'census_zcta'
        with self.assertRaises(ImportRejected) as error:
            self.validate(dataset, item, approximate_zip_candidates=candidates)
        self.assertEqual(error.exception.code, 'GEOGRAPHY_UNKNOWN')

    def test_logan_history_requires_research_only_and_cannot_become_local_display(self):
        item = self.record('fhfa_cbsa', '30860', 'metro')
        item.update(research_only=True, market_data_display_eligible=False)
        dataset = 'fhfa_all_transactions_metro_nsa_1995q1_100'
        self.validate(dataset, item)
        item['market_data_display_eligible'] = True
        with self.assertRaises(ImportRejected) as error:
            self.validate(dataset, item)
        self.assertEqual(error.exception.code, 'RESEARCH_GEOGRAPHY')
        item.update(research_only=False, market_data_display_eligible=False)
        with self.assertRaises(ImportRejected):
            self.validate(dataset, item)

    def test_whole_utah_county_is_not_the_northern_corridor(self):
        item = self.record('census_county', '0500000US49049', 'county')
        with self.assertRaises(ImportRejected) as error:
            self.validate('acs_2024_5year_four_full_counties', item)
        self.assertEqual(error.exception.code, 'SCOPE_GEOGRAPHY')

    def test_statistics_cannot_certify_address_eligibility(self):
        item = self.record('nation', 'US', 'nation')
        item.update(property_address_eligible=True, boundary_version='not_applicable')
        with self.assertRaises(ImportRejected) as error:
            self.validate('fred_cpiaucsl', item)
        self.assertEqual(error.exception.code, 'ADDRESS_ELIGIBILITY')
