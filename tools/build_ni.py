"""Build data/ni-heritage.json from the three DfC Historic Environment Division
open datasets on OpenDataNI (SMR, Industrial Heritage Record, Defence Heritage Record).

Download the GeoJSON of each from opendatani.gov.uk into one folder as
smr.geojson, ihr.geojson and dh.geojson, then run:

    python3 tools/build_ni.py <that folder> data/ni-heritage.json

The SMR and IHR are in Irish Grid (EPSG:29902) and converted with irishgrid.py
(checked against the Defence record's own lat/long: median error under 1 m)."""
import json, re, sys, collections
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from irishgrid import ig_to_wgs84
src_dir, out = sys.argv[1], sys.argv[2]

def title(s):
    s = (s or '').strip()
    if not s: return ''
    if s.islower(): s = s.title()  # 'derryoge' -> 'Derryoge'
    # Capitalise shouting words only ('ENCLOSURE (O.S. memoir site)' -> 'Enclosure (O.S. memoir site)').
    t = re.sub(r"\b[A-Z][A-Z']{2,}\b", lambda m: m.group(0).capitalize(), s)
    return re.sub(r"\b(Of|And|The|In|On|At|With|For)\b", lambda m: m.group(1).lower(), t).replace("'S ", "'s ")

PERIOD = {'E.CHRIST.': 'Early Christian', 'POST-MED': 'Post-medieval', 'MED/L.MED': 'Medieval / late medieval',
          'LATE-MED': 'Late medieval', 'L.MED': 'Late medieval', 'E.MED': 'Early medieval', 'UNCERTAIN': '',
          'PREHISTORIC': 'Prehistoric', 'MODERN': 'Modern', 'MEDIEVAL': 'Medieval', 'BRONZE AGE': 'Bronze Age',
          'NEOLITHIC': 'Neolithic', 'MESOLITHIC': 'Mesolithic', 'IRON AGE': 'Iron Age', 'ANGLO-NORMAN': 'Anglo-Norman'}
def period(p):
    out = []
    for part in re.split(r'[;/]\s*', p or ''):
        part = part.strip()
        if not part: continue
        m = re.fullmatch(r'C(\d+)(?:TH|ST|ND|RD)', part)
        v = f'{m.group(1)}th century' if m else PERIOD.get(part, title(part))
        if v and v not in out: out.append(v)
    # "Prehistoric" adds nothing next to "Bronze Age" etc.
    if len(out) > 1 and 'Prehistoric' in out: out.remove('Prehistoric')
    return ', '.join(out)

WAR = {'ww1': 'First World War', 'ww2': 'Second World War', 'cold_war': 'Cold War', 'troubles': 'The Troubles', 'inter-war': 'Inter-war'}

# Categories (colour on the map): 0 prehistoric & archaeology, 1 church & religious,
# 2 castle & fortification, 3 industrial & transport, 4 20th-century military, 5 other.
RELIGIOUS = re.compile(r'CHURCH|ECCLES|ABBEY|PRIORY|FRIARY|MONAST|CHAPEL|GRAVEYARD|BURIAL GROUND|HOLY WELL|CROSS|BULLAUN|CILLIN|HIGH CROSS|ROUND TOWER|CATHEDRAL|HERMIT|NUNNERY|MEETING HOUSE|GRAVE ?SLAB|MASS ROCK|MASS SITE|BURIAL')
FORT = re.compile(r'CASTLE|TOWER HOUSE|MOTTE|BAWN|FORT|CASHEL|RATH|RING ?FORT|STRONGHOLD|BATTLE|PLANTATION|DEFENSIVE|SIEGE|EARTHWORK')
INDUSTRY = re.compile(r'MILL|KILN|QUARRY|MINE|BRIDGE|SLIPWAY|QUAY|HARBOUR|PIER|CANAL|RAILWAY|WEIR|FORGE|FURNACE|LIME|BRICK|SALT|FISH ?TRAP|INTERTIDAL|KELP|WRACK|FORD|CAUSEWAY')
PREHIST = re.compile(r'STANDING STONE|MEGALITH|CAIRN|TOMB|CIST|BARROW|STONE CIRCLE|STONE ROW|BURNT MOUND|ROCK ART|CUP|HENGE|FULACHT|SOUTERRAIN|CRANNOG|ENCLOSURE|HUT|FINDSPOT|MOUND|A\.P\. SITE|AP SITE|CROPMARK|SWEAT HOUSE|TRACKWAY|SETTLEMENT|FIELD SYSTEM|PORTAL|COURT TOMB|WEDGE|PASSAGE')
def smr_cat(t, per):
    t = t.upper()
    if re.search(r'PILLBOX|SEARCHLIGHT|AIRFIELD|ANTI-', t): return 4
    if RELIGIOUS.search(t): return 1
    if FORT.search(t): return 2
    if INDUSTRY.search(t): return 3
    if PREHIST.search(t) or 'PREHIST' in per or 'AGE' in per or 'NEOLITH' in per: return 0
    return 5

strings, index = [], {}
def S(s):
    """Intern a string; returns its index in the string table."""
    if s not in index: index[s] = len(strings); strings.append(s)
    return index[s]

sites, skipped = [], collections.Counter()
def add(lat, lng, src, cat, name, typ, per, townland, ref, note):
    if not (54.0 < lat < 55.4 and -8.3 < lng < -5.3): skipped[f'{src} out of NI'] += 1; return
    sites.append([round(lat, 5), round(lng, 5), src, cat, name, S(typ), S(per), S(townland), ref, note])

# 0: Sites and Monuments Record
for f in json.load(open(f'{src_dir}/smr.geojson'))['features']:
    p = f['properties']
    if p['General_Ty'].strip() in ('NON-ANTIQUITY', ''): skipped['smr non-antiquity'] += 1; continue
    if not p['X'] or not p['Y']: skipped['smr no coords'] += 1; continue
    lat, lng = ig_to_wgs84(p['X'], p['Y'])
    typ = p['Edited_Typ'].strip() or p['General_Ty']
    notes = []
    if p['Protection'].strip(): notes.append(p['Protection'].strip().replace('Proposed for scheduling', 'Proposed for Scheduling'))
    if p['Located'] == 'Unlocated': notes.append('Exact position not known')
    add(lat, lng, 0, smr_cat(typ, p['General_Pe']), '', title(typ).replace('A.p. Site', 'Aerial photo site'),
        period(p['General_Pe']), title(p['Townland_s']), p['SMRNo'], '. '.join(notes))

# 1: Industrial Heritage Record
for f in json.load(open(f'{src_dir}/ihr.geojson'))['features']:
    c, p = f['geometry']['coordinates'], f['properties']
    if not c or not p['X_TYPE'].strip() or p['X_TYPE'].strip().lower() == 'unclear': skipped['ihr empty'] += 1; continue
    lat, lng = ig_to_wgs84(*c)
    add(lat, lng, 1, 3, '', p['X_TYPE'].strip(), '', title(p['TD']), p['IHR'].strip(), title(p['LOCATION'].strip(' ;')))

# 2: Defence Heritage Record (already WGS84)
for f in json.load(open(f'{src_dir}/dh.geojson'))['features']:
    lng, lat = f['geometry']['coordinates']; p = f['properties']
    hist = (p['General_Hi'] or '').strip()
    if len(hist) > 280: hist = hist[:hist.rfind(' ', 0, 277)] + '…'
    per = ', '.join(WAR.get(x.strip(), '') for x in (p['Period'] or '').split(',') if WAR.get(x.strip()))
    add(lat, lng, 2, 4, (p['Site_Name'] or '').strip(), p['Site_Type'].replace('_', ' ').replace('nissan', 'Nissen').capitalize(),
        per, title(p['Townland']), p['DHR_Number'].strip(), hist)

# Trim trailing empty fields to save space.
for s in sites:
    while s[-1] in ('', None): s.pop()
json.dump({'v': 1, 'strings': strings, 'sites': sites}, open(out, 'w'), separators=(',', ':'), ensure_ascii=False)
print(len(sites), 'sites;', len(strings), 'strings; skipped', dict(skipped))
print(collections.Counter((s[2], s[3]) for s in sites))
