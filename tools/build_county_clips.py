"""Build data/irish-county-clips.json: one clip shape per Irish county for the
OS six-inch maps.

NLS publishes those maps one tileset per county, and each county's sheets run
on past the county edge as opaque blank paper. Where two counties meet (say
Antrim and Down at Belfast), whichever tileset is drawn on top hides the other
under its margin. The page clips each county's tiles to the shape built here.

Each county gets two shapes:
  main: the county itself, plus the sea within BUFFER_KM (10 km) of it, so
        coastal detail (sandbanks, soundings, quays) isn't cut off. Where two
        counties' sea margins overlap (Belfast Lough, Carlingford Lough...)
        the water goes to whichever county is nearer.
  fill: the county and everything within BUFFER_KM of it, roughly. The page
        draws it in a layer underneath every county's main shape, to fill
        water where the nearer county's sheets stop short but its
        neighbour's carry on. Land is always covered by a main shape on top,
        so this can be crude.

County outlines come from OpenStreetMap via Nominatim (ODbL). Needs shapely:

    python3 -m venv /tmp/venv && /tmp/venv/bin/pip install shapely
    /tmp/venv/bin/python tools/build_county_clips.py data/irish-county-clips.json

Pass --cache <folder> to keep the downloaded outlines between runs."""
import json, math, os, sys, time, urllib.parse, urllib.request
from shapely import MultiPoint, voronoi_polygons, unary_union, set_precision
from shapely.affinity import scale
from shapely.geometry import shape, Polygon

# Tileset name (as in index.html's IRISH_COUNTIES) -> Nominatim query.
COUNTIES = {c: f'County {c.title()}, Ireland' for c in [
    'carlow', 'cavan', 'clare', 'cork', 'donegal', 'dublin', 'galway', 'kerry', 'kildare',
    'kilkenny', 'leitrim', 'limerick', 'longford', 'louth', 'mayo', 'meath', 'monaghan',
    'roscommon', 'sligo', 'tipperary', 'waterford', 'westmeath', 'wexford', 'wicklow']}
COUNTIES.update({'kings': 'County Offaly, Ireland', 'queens': 'County Laois, Ireland'})
COUNTIES.update({c: f'County {c.title()}, Northern Ireland' for c in
                 ['antrim', 'armagh', 'down', 'fermanagh', 'londonderry', 'tyrone']})

BUFFER_KM = 10
SIMPLIFY_M = 25
# Work in a flat km grid centred on Ireland (good enough at this scale).
KX, KY = 111.32 * math.cos(math.radians(53.5)), 110.57

def fetch(query, cache):
    path = cache and os.path.join(cache, query.replace(' ', '_').replace(',', '') + '.json')
    if path and os.path.exists(path):
        return json.load(open(path))
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(
        {'q': query, 'format': 'json', 'polygon_geojson': 1, 'polygon_threshold': 0.0003, 'limit': 1})
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'historic-map-overlay-build/1.0'})
            data = json.load(urllib.request.urlopen(req, timeout=60))
            break
        except Exception as e:
            print(f'  {query}: {e}, retrying', file=sys.stderr)
            time.sleep(5 * (attempt + 1))
    else:
        sys.exit(f'Could not fetch {query}')
    time.sleep(1.1)  # Nominatim usage policy: at most one request a second
    if path:
        json.dump(data, open(path, 'w'))
    return data

def main():
    args = sys.argv[1:]
    cache = None
    if '--cache' in args:
        i = args.index('--cache'); cache = args[i + 1]; del args[i:i + 2]
        os.makedirs(cache, exist_ok=True)
    out = args[0]

    land = {}
    for name, query in COUNTIES.items():
        hit = fetch(query, cache)[0]
        assert hit['geojson']['type'] in ('Polygon', 'MultiPolygon'), (name, hit['display_name'])
        land[name] = scale(shape(hit['geojson']), KX, KY, origin=(0, 0)).buffer(0)
        print(f'{name:12} {hit["display_name"][:60]}', file=sys.stderr)

    # Nearest-county regions: Voronoi cells of points along every county edge.
    # Neighbours share border points: keep one of each (to the metre).
    seen = {}
    for name, g in land.items():
        for poly in getattr(g, 'geoms', [g]):
            for ring in [poly.exterior, *poly.interiors]:
                for x, y in ring.segmentize(0.5).coords:
                    seen.setdefault((round(x, 3), round(y, 3)), name)
    pts, owner = list(seen), list(seen.values())
    cells = voronoi_polygons(MultiPoint(pts), ordered=True).geoms
    nearest = {name: [] for name in land}
    for cell, name in zip(cells, owner):
        nearest[name].append(cell)

    all_land = unary_union(list(land.values()))
    clips = {}
    def rings(region, simplify_m=SIMPLIFY_M):
        region = region.simplify(simplify_m / 1000)
        region = scale(region, 1 / KX, 1 / KY, origin=(0, 0))
        region = set_precision(region, 1e-5)
        polys = [p for p in getattr(region, 'geoms', [region]) if isinstance(p, Polygon) and p.area > 1e-7]
        return [[[list(c) for c in ring.coords[:-1]] for ring in [p.exterior, *p.interiors]] for p in polys]
    for name, g in land.items():
        # Sea near this county (never a neighbour's land).
        sea = g.buffer(BUFFER_KM).difference(all_land)
        clips[name] = {'main': rings(unary_union(nearest[name]).intersection(sea).union(g)),
                       'fill': rings(g.buffer(BUFFER_KM, quad_segs=4), 300)}
        n = {k: sum(len(r) for p in v for r in p) for k, v in clips[name].items()}
        print(f'{name:12} {n["main"]} + {n["fill"]} points', file=sys.stderr)

    with open(out, 'w') as f:
        f.write('{\n' + ',\n'.join(f'"{k}":{json.dumps(v, separators=(",", ":"))}' for k, v in clips.items()) + '\n}\n')
    print(f'Wrote {out} ({os.path.getsize(out) // 1024} KB)', file=sys.stderr)

main()
