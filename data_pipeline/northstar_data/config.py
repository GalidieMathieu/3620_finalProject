"""Public source catalog. No credentials are hardcoded."""

from dataclasses import dataclass
from pathlib import Path

GIS_BASE = "https://services1.arcgis.com/99lidPhWCzftIe9K/ArcGIS/rest/services/"
COUNTY_GIS = GIS_BASE + "UtahCountyBoundaries/FeatureServer/0"
MUNICIPAL_GIS = GIS_BASE + "UtahMunicipalBoundaries/FeatureServer/0"
ZIP_GIS = GIS_BASE + "UtahZipCodeAreas/FeatureServer/0"
UTAH_FIPS = "49"
FULL_COUNTIES = {"Weber": "057", "Davis": "011", "Salt Lake": "035", "Morgan": "029"}
PARTIAL_COUNTY = {"Utah": "049"}
COUNTY_CODES = set(FULL_COUNTIES.values()) | set(PARTIAL_COUNTY.values())
RESEARCH_METROS = {"Salt Lake City, UT", "Ogden, UT", "Provo, UT", "Logan, UT"}
ZHVI_SUBTYPE = "uc_sfrcondo_tier_0.33_0.67_sm_sa_month"
ZORI_SUBTYPE = "uc_sfrcondomfr_sm_month"
BASE_ZILLOW = "https://files.zillowstatic.com/research/public_csvs"


@dataclass(frozen=True)
class Source:
    id: str
    url: str
    kind: str
    required_geography: bool = False

    def as_dict(self):
        return vars(self)


SOURCES = {
    **{
        f"zhvi_{level.lower()}": Source(
            f"zhvi_{level.lower()}",
            f"{BASE_ZILLOW}/zhvi/{level}_zhvi_{ZHVI_SUBTYPE}.csv",
            "zillow",
            level != "Metro",
        )
        for level in ["Metro", "City", "Zip"]
    },
    **{
        f"zori_{level.lower()}": Source(
            f"zori_{level.lower()}",
            f"{BASE_ZILLOW}/zori/{level}_zori_{ZORI_SUBTYPE}.csv",
            "zillow",
            level != "Metro",
        )
        for level in ["Metro", "City", "Zip"]
    },
    "fred_mortgage30us": Source(
        "fred_mortgage30us",
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=MORTGAGE30US",
        "fred",
    ),
    "fred_cpiaucsl": Source(
        "fred_cpiaucsl",
        "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL",
        "fred",
    ),
    "fhfa_state": Source(
        "fhfa_state",
        "https://www.fhfa.gov/hpi/download/quarterly_datasets/hpi_at_state.csv",
        "fhfa",
    ),
    "fhfa_metro": Source(
        "fhfa_metro",
        "https://www.fhfa.gov/hpi/download/quarterly_datasets/hpi_at_metro.csv",
        "fhfa",
    ),
    "tax_area_2025": Source(
        "tax_area_2025",
        "https://files.tax.utah.gov/propertytax/tax-rates/area-rates/taxarearates2025.pdf",
        "tax",
    ),
    "gis_counties": Source("gis_counties", COUNTY_GIS, "arcgis"),
    "gis_municipal": Source("gis_municipal", MUNICIPAL_GIS, "arcgis"),
    "gis_zips": Source("gis_zips", ZIP_GIS, "arcgis"),
    "acs_2024_counties": Source(
        "acs_2024_counties",
        "https://api.census.gov/data/2024/acs/acs5/profile",
        "acs",
        True,
    ),
    "acs_2024_places": Source(
        "acs_2024_places",
        "https://api.census.gov/data/2024/acs/acs5/profile",
        "acs",
        True,
    ),
}

ACS_VARIABLES = {
    "DP03_0062": ("median_household_income", "usd_2024"),
    "DP04_0089": ("median_owner_occupied_home_value", "usd_2024"),
    "DP04_0134": ("median_gross_rent", "usd_2024_per_month"),
    "DP04_0001": ("housing_units_total", "units"),
    "DP04_0002": ("housing_units_occupied", "units"),
    "DP04_0003": ("housing_units_vacant", "units"),
}


def root_dir():
    return Path(__file__).resolve().parents[2]
