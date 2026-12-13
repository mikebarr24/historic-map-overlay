# Historic Map Overlay

**Live site:** https://mikebarr24.github.io/historic-map-overlay/

A single-page Leaflet map that overlays georeferenced historic maps from the
[National Library of Scotland](https://maps.nls.uk/) on an OpenStreetMap base map.

- The bottom bar is just an opacity slider until you hover over it (or tap it on a touch screen); then the year, timeline and legend appear
- Pick a historic map by year on the timeline (or with the ← → keys)
- As you pan or zoom, maps that don't cover the view are greyed out, and the overlay switches to the nearest-year map that does (and back to your pick when it covers the view again)
- Fade the historic map in and out with the opacity slider, or flip fully between historic and modern with the toggle button (or the T key); Q / W keys lower / raise opacity by 10% (Shift for 1%)
- Press "History of this area" to list nearby historic places from Wikipedia (free, no key), with numbered pins on the map
- Press "Historic sites" (or H) for colour-coded dots on ancient and historic sites (raths, standing stones, churches, castles, mills, WWII sites…); click one for details. Zoom in to level 12+ to see them:
  - **Northern Ireland:** about 38,000 official records from the Department for Communities: the Sites & Monuments Record, Industrial Heritage Record and Defence Heritage Record (OpenDataNI, Open Government Licence). They're stored in `data/ni-heritage.json`; rebuild it with `tools/build_ni.py` (see the top of that file)
  - **Everywhere:** OpenStreetMap features tagged `historic=*`, from the free Overpass API (zoom 13+). The public servers can be slow, taking 30+ seconds when busy; the button shows ⚠ if they're unavailable
- Double-click anywhere on the map (long-press on a phone) to open that exact spot in Google Maps (map, satellite or Street View)
- Search for a place in the UK or Ireland (top-left) and fly straight there (OpenStreetMap Nominatim, free, no key)
- Press E for a one-second swipe that wipes the historic map away; press E again to swipe it back
- Choose the modern base map (top-left): OpenStreetMap, OSM Humanitarian, Topographic, CARTO Light/Dark/Voyager, or Esri satellite imagery
- No backend and no API key: open `index.html` through any static web server

Covers Scotland, England & Wales, Great Britain and Ireland, including OS six-inch maps of all 32 Irish counties (three editions, 1830s–1915).

NLS publishes the Irish six-inch maps one tileset per county, and each runs past the county edge as blank paper. So
neighbouring counties don't cover each other, every county's tiles are clipped to its outline (plus 10 km of sea),
stored in `data/irish-county-clips.json`. Rebuild it with `tools/build_county_clips.py` (outlines from OpenStreetMap; see the top of that file).

Tile layers come from the NLS [georeferenced layers list](https://maps.nls.uk/guides/georeferencing/layers-list/)
and, for Ireland, from the layer definitions of the [Georeferenced Maps viewer](https://maps.nls.uk/geo/explore/)
(CC-BY, attribute the National Library of Scotland). Check the NLS copyright page before commercial use.
