# HydroCast frontend data copies

The JSON and GeoJSON files in this folder are byte-for-byte copies of the
repository's current GIS and hydrology outputs, placed here so Vite can serve
them to browser code. They are not frontend-generated data and are not live
API responses. Refreshing them requires copying confirmed upstream outputs
again; do not edit these copies manually.

The map basemap uses OpenStreetMap raster tiles from `tile.openstreetmap.org`.
It requires internet access and is attributed in the map UI.
