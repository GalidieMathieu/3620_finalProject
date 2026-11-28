"""Display allowlists from existing verified references; no new spatial preparation."""

import json
from northstar_data.layout import resolve_existing_path

from .common import ExportError, read_rows, sha256
from .mappings import UNKNOWN_BOUNDARY


def truth(value):
    return value is True or str(value).lower() == 'true'


class GeographyReferences:
    def __init__(self, root):
        self.root = root
        self.municipalities = read_rows(
            root / 'data/prepared/approved_municipalities.csv'
        )
        self.by_name = {row['city_name'].casefold(): row for row in self.municipalities}
        self.by_fips = {
            row['municipal_fips'].zfill(5): row for row in self.municipalities
        }
        self.zips = {
            row['zip'].zfill(5): row
            for row in read_rows(root / 'data/prepared/approved_zip_candidates.csv')
        }
        self.reviews = {
            row['fips'].zfill(5): row
            for row in read_rows(root / 'data/reports/municipal_boundary_review.csv')
            if row['selected'] == 'True'
        }
        quality = json.loads(
            (root / 'data/reports/verified_geographic_scope_quality.json').read_text()
        )
        if not quality.get('original_gis_sha256_provenance_verified'):
            raise ExportError('Geographic source provenance is not verified')
        self.entries = {}

    def identify(self, source, row):
        native_level = row['geography_level']
        level = {'national': 'nation', 'place': 'city'}.get(native_level, native_level)
        review = truth(row.get('boundary_review_required', False))
        display = True
        scope_label = False
        extra = {}
        if source.startswith(('zhvi_', 'zori_')):
            namespace = 'zillow_' + native_level
            boundary = UNKNOWN_BOUNDARY
            if native_level == 'city':
                city = self.by_name.get(row['geo_name'].casefold())
                if city is None:
                    raise ExportError(
                        'City is absent from the verified municipal display allowlist'
                    )
                extra = self.city_metadata(city)
                review = review or truth(city['requires_boundary_review'])
            elif native_level == 'zip':
                candidate = self.zips.get(row['geo_name'].zfill(5))
                if candidate is None:
                    raise ExportError(
                        'ZIP is absent from the verified approximate-ZIP candidate list'
                    )
                extra = {
                    'postal_zip': row['geo_name'].zfill(5),
                    'zip_overlap_reference': candidate,
                    'zip_is_not_zcta': True,
                    'zip_overlap_does_not_certify_addresses': True,
                }
                review = review or truth(candidate['boundary_review_required'])
                scope_label = review
            else:
                display = not truth(row.get('research_only'))
                scope_label = True
        elif source.startswith('acs_'):
            namespace = 'census_county' if native_level == 'county' else 'census_place'
            boundary = 'acs_2024_5year_profile_geography_vintage'
            if native_level == 'county':
                display = row['geo_id'] in {
                    f'0500000US49{code}' for code in ('011', '029', '035', '057')
                }
                extra = {
                    'full_utah_county_is_not_northstar_corridor': row['geo_id']
                    == '0500000US49049'
                }
            else:
                city = self.by_fips.get(row['geo_id'][-5:])
                if city is None:
                    raise ExportError(
                        'Census place lacks an approved municipal FIPS reference'
                    )
                extra = self.city_metadata(city) | {
                    'census_place_is_not_current_municipal_polygon': True,
                    'contract_city_level_is_subcounty_place_alias': True,
                    'source_place_label': row['geo_name'],
                }
                review = True
        elif source.startswith('fred_'):
            namespace, boundary = 'nation', 'not_applicable'
            scope_label = True
        elif source == 'fhfa_metro':
            namespace, boundary = 'fhfa_cbsa', UNKNOWN_BOUNDARY
            display = not truth(row.get('research_only'))
            scope_label = True
        elif source == 'fhfa_state':
            namespace, boundary = 'fhfa_state', UNKNOWN_BOUNDARY
            display = False
        else:
            raise ExportError('Unmapped geography namespace')
        result = {
            'namespace': namespace,
            'code': row['geo_id'],
            'name': row['geo_name'],
            'level': level,
            'boundary_version': boundary,
            'source_geography_level': native_level,
            'source_boundary_version_known': boundary != UNKNOWN_BOUNDARY,
            'market_data_display_eligible': display,
            'property_address_eligible': False,
            'property_address_eligibility_status': 'not_assessed_no_parcel_crosswalk',
            'boundary_review_required': review,
            'display_requires_scope_label': scope_label,
            'original_customer_coverage': truth(row.get('customer_coverage', False)),
            'research_only': truth(row.get('research_only', False)),
            'source_geographic_precision': row.get('geographic_precision', ''),
            **extra,
        }
        key = (namespace, row['geo_id'], boundary)
        old = self.entries.get(key)
        if old is not None and old != result:
            raise ExportError('Conflicting source geography identity/eligibility')
        self.entries[key] = result
        return result

    def city_metadata(self, city):
        return {
            'municipal_display_allowlist': city['city_name'],
            'municipal_fips_reference': city['municipal_fips'],
            'municipal_boundary_review': self.reviews.get(
                city['municipal_fips'].zfill(5), {}
            ),
            'display_approval_is_not_address_approval': True,
        }

    def report(self):
        snapshots = {}
        for kind in ('counties', 'municipal', 'zips'):
            path = resolve_existing_path(
                self.root / f'data/raw/source_documentation/gis_{kind}_metadata.json'
            )
            metadata = json.loads(path.read_text())
            snapshots[kind] = {
                'metadata_sha256': sha256(path),
                'source_data_last_edit_milliseconds': metadata.get(
                    'editingInfo', {}
                ).get('dataLastEditDate'),
                'raw_geometry_sha256': sha256(
                    self.root / f'data/raw/gis_{kind}.geojson'
                ),
            }
        return {
            'policy_version': 'northstar-display-reference/1',
            'scope': 'northstar_local_v2',
            'full_county_fips': ['49011', '49029', '49035', '49057'],
            'partial_county': '49049: approved northern municipalities through complete Provo area',
            'unknown_boundary_version_meaning': 'Source supplies no historical polygon version. This label is explicitly unknown, not a fabricated boundary vintage; UGRC references only govern current display selection.',
            'city_alias_meaning': 'Census places retain full GEOIDs/labels/namespace. Contract city level is a subcounty hierarchy alias, not proof of legal city status or matching polygons.',
            'snapshots': snapshots,
            'municipal_display_allowlist': [
                {
                    'city_name': row['city_name'],
                    'municipal_fips': row['municipal_fips'],
                    'market_data_display_eligible': True,
                    'property_address_eligible': False,
                    'boundary_review_required': truth(row['requires_boundary_review']),
                    'original_research_reference': row,
                }
                for row in self.municipalities
            ],
            'approximate_zip_candidates': [
                {
                    'postal_zip': row['zip'],
                    'market_data_display_eligible': True,
                    'property_address_eligible': False,
                    'display_requires_scope_label': truth(
                        row['boundary_review_required']
                    ),
                    'boundary_review_required': truth(row['boundary_review_required']),
                    'original_research_reference': row,
                }
                for row in self.zips.values()
            ],
            'geographies': [self.entries[key] for key in sorted(self.entries)],
        }
