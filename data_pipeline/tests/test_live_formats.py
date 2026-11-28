from pathlib import Path
from northstar_data.normalize import fhfa


def test_headerless_state_preserves_first_observation(tmp_path):
    p = tmp_path / 'fhfa_state.csv'
    p.write_text('UT,1980,1,100.00\nUT,1980,2,102.50\n')
    d = fhfa(p)
    assert len(d) == 2 and d.iloc[0]['value'] == 100
    assert set(d.unit) == {'index_1980Q1_equals_100'}


def test_headerless_metro_preserves_uncertainty_and_missing(tmp_path):
    p = tmp_path / 'fhfa_metro.csv'
    p.write_text(
        '"Logan, UT-ID",30860,1994,4,-,-\n"Logan, UT-ID",30860,1995,1,100.00,( 0.89)\n'
    )
    d = fhfa(p)
    assert len(d) == 2 and d.value.isna().sum() == 1
    assert d.iloc[1]['index_standard_error'] == 0.89
    assert set(d.geo_id) == {'30860'} and d.research_only.all()
    assert d.iloc[1]['index_standard_error_raw'] == '( 0.89)'


def test_fhfa_raw_shape_does_not_count_first_data_row_as_header(tmp_path):
    from northstar_data.cli import _raw_shape

    p = tmp_path / 'fhfa_state.csv'
    p.write_text('UT,1980,1,100.00\nUT,1980,2,102.50\n')
    assert _raw_shape(p)['rows'] == 2
    assert _raw_shape(p)['header_present'] is False
