"""Render official candidate polygons; no basemap or invented geography."""

from pathlib import Path
from northstar_data.layout import data_dir, resolve_legacy_path
import json
import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as PlotPolygon
from matplotlib.ticker import MaxNLocator
from shapely.geometry import shape
from shapely.ops import unary_union
import pandas as pd

root = Path(__file__).resolve().parents[1]
out = data_dir(root, '03_quality_reports') / 'maps'
out.mkdir(exist_ok=True)
raw = data_dir(root, '01_raw_data')
prep = data_dir(root, '02_prepared_data')
coverage = shape(
    json.loads((prep / 'customer_coverage.geojson').read_text())['geometry']
)
counties = json.loads((raw / 'gis_counties.geojson').read_text())['features']
cities = json.loads((raw / 'gis_municipal.geojson').read_text())['features']
zips = json.loads((raw / 'gis_zips.geojson').read_text())['features']


def draw(ax, g, face='none', edge='#283747', alpha=1, lw=0.6):
    for p in (
        [g] if g.geom_type == 'Polygon' else g.geoms if hasattr(g, 'geoms') else []
    ):
        if p.geom_type == 'Polygon':
            ax.add_patch(
                PlotPolygon(
                    list(p.exterior.coords),
                    facecolor=face,
                    edgecolor=edge,
                    alpha=alpha,
                    linewidth=lw,
                )
            )
            for ring in p.interiors:
                ax.add_patch(
                    PlotPolygon(
                        list(ring.coords),
                        facecolor='none' if face == 'none' else 'white',
                        edgecolor=edge,
                        linewidth=0.2,
                    )
                )


def style(ax):
    ax.set_aspect(1.3)
    ax.set_xlabel('Longitude')
    ax.set_ylabel('Latitude')
    ax.grid(alpha=0.15)
    ax.xaxis.set_major_locator(MaxNLocator(3))
    ax.yaxis.set_major_locator(MaxNLocator(4))
    ax.tick_params(labelsize=9)
    ax.ticklabel_format(useOffset=False, style='plain')


fig, ax = plt.subplots(figsize=(8, 10))
for f in counties:
    if f['properties']['NAME'].title() in [
        'Weber',
        'Davis',
        'Salt Lake',
        'Morgan',
        'Utah',
        'Cache',
    ]:
        g = shape(f['geometry'])
        draw(ax, g, face='#f1f3f4', edge='#777', lw=1)
        pt = g.representative_point()
        ax.text(pt.x, pt.y, f['properties']['NAME'].title(), ha='center', fontsize=10)
draw(ax, coverage, face='#69b7bc', edge='#167781', alpha=0.55, lw=1)
ax.set_xlim(-113, -110.8)
ax.set_ylim(39.7, 42.05)
style(ax)
ax.set_title(
    'Northstar customer-region approximation\nFour full counties and northern Utah County',
    loc='left',
    fontsize=14,
)
fig.text(
    0.1,
    0.025,
    'Source: Utah UGRC county and municipal polygons, retrieved 8 Nov 2026.\nSouthern cutoff: Provo southernmost latitude. Boundary seams require review.',
    fontsize=9,
)
fig.savefig(out / 'county_coverage.png', dpi=160, bbox_inches='tight')
plt.close(fig)
focus = [
    'Lehi',
    'American Fork',
    'Pleasant Grove',
    'Lindon',
    'Orem',
    'Provo',
    'Springville',
    'Eagle Mountain',
    'Saratoga Springs',
]
fig, axes = plt.subplots(3, 3, figsize=(13, 12))
for ax, name in zip(axes.flat, focus):
    g = unary_union(
        [shape(f['geometry']) for f in cities if f['properties']['NAME'] == name]
    )
    b = g.bounds
    draw(ax, coverage, face='#d9edef', edge='#168491', alpha=0.8)
    draw(ax, g, face='none', edge='#b34b2e', lw=1.2)
    ax.set_xlim(b[0] - 0.01, b[2] + 0.01)
    ax.set_ylim(b[1] - 0.01, b[3] + 0.01)
    style(ax)
    overlap = g.intersection(coverage).area / g.area
    status = (
        'Contained'
        if coverage.covers(g)
        else (
            'Near-total overlap; review'
            if overlap > 0.99
            else f'{overlap:.2%} overlap; excluded'
        )
    )
    ax.set_title(f'{name}\n{status}', loc='left', fontsize=11)
fig.suptitle(
    'Boundary review: official municipal geometry (orange), candidate coverage (blue)',
    fontsize=15,
)
fig.tight_layout(rect=[0, 0.04, 1, 0.94])
fig.text(
    0.05,
    0.015,
    'Geographic-degree area ratios are diagnostic, not geodesic land-area estimates. Springville is excluded from the city allowlist.',
    fontsize=10,
)
fig.savefig(out / 'boundary_cities.png', dpi=160, bbox_inches='tight')
plt.close(fig)
candidates = pd.read_csv(
    prep / 'approved_zip_candidates.csv', dtype={'zip': str}
).set_index('zip')
fig, ax = plt.subplots(figsize=(9, 11))
draw(ax, coverage, face='#f1f3f4', edge='#333', lw=1)
for f in zips:
    code = str(f['properties'].get('ZIP5'))
    if code not in candidates.index:
        continue
    cross = bool(candidates.loc[code, 'boundary_review_required'])
    draw(
        ax,
        shape(f['geometry']),
        face='#e6ad70' if cross else '#6fb6bb',
        edge='#666',
        alpha=0.35,
        lw=0.4,
    )
ax.set_xlim(-112.8, -110.8)
ax.set_ylim(40.1, 41.8)
style(ax)
ax.set_title(
    'Approximate ZIP candidates\nOrange: partial overlap; teal: geometrically contained',
    loc='left',
    fontsize=14,
)
fig.text(
    0.12,
    0.025,
    'Source: Utah UGRC approximate USPS ZIP polygons. These are not Census ZCTAs.\n101 candidate ZIPs; eligibility of cross-boundary locations requires review.',
    fontsize=9,
)
fig.savefig(out / 'zip_candidates.png', dpi=160, bbox_inches='tight')
plt.close(fig)
print('Rendered three geographic review maps')
