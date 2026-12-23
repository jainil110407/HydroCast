import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import LoadingSpinner from '../LoadingSpinner'

const bounds = [[73.165, 22.29], [73.19, 22.315]]
const sources = [
  ['elevation', '/data/elevation.geojson'],
  ['roads', '/data/roads.geojson'],
  ['low-areas', '/data/flood_prone_areas.geojson'],
]

function FloodMap({ compact = false }) {
  const container = useRef(null)
  const mapRef = useRef(null)
  const [layers, setLayers] = useState({ elevation: false, roads: true, lowAreas: true })
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    if (!container.current || mapRef.current) return undefined
    const map = new maplibregl.Map({
      container: container.current,
      bounds,
      fitBoundsOptions: { padding: 30 },
      style: {
        version: 8,
        sources: { osm: { type: 'raster', tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'], tileSize: 256, attribution: '© OpenStreetMap contributors' } },
        layers: [{ id: 'osm', type: 'raster', source: 'osm', paint: { 'raster-opacity': 0.72 } }],
      },
    })
    mapRef.current = map
    map.addControl(new maplibregl.NavigationControl(), 'top-right')

    map.on('load', async () => {
      try {
        const entries = await Promise.all(sources.map(async ([key, path]) => {
          const response = await fetch(path)
          if (!response.ok) throw new Error(`${key} data could not be loaded.`)
          return [key, await response.json()]
        }))
        entries.forEach(([key, data]) => map.addSource(key, { type: 'geojson', data }))
        map.addLayer({ id: 'elevation-fill', type: 'fill', source: 'elevation', layout: { visibility: 'none' }, paint: { 'fill-color': ['interpolate', ['linear'], ['get', 'elevation_m'], 30, '#1d4ed8', 37, '#22d3ee', 44, '#facc15'], 'fill-opacity': 0.45 } })
        map.addLayer({ id: 'roads-line', type: 'line', source: 'roads', paint: { 'line-color': '#dbeafe', 'line-width': ['interpolate', ['linear'], ['zoom'], 12, 1, 16, 3], 'line-opacity': 0.85 } })
        map.addLayer({ id: 'low-areas-fill', type: 'fill', source: 'low-areas', paint: { 'fill-color': '#f97316', 'fill-opacity': 0.32 } })
        map.addLayer({ id: 'low-areas-outline', type: 'line', source: 'low-areas', paint: { 'line-color': '#fb923c', 'line-width': 1.3 } })
        map.on('click', 'roads-line', (event) => {
          const feature = event.features?.[0]
          if (!feature) return
          const name = feature.properties.name ?? 'Unnamed road'
          new maplibregl.Popup().setLngLat(event.lngLat).setHTML(`<strong>${name}</strong><br>Type: ${feature.properties.road_type ?? 'Unavailable'}<br>One way: ${feature.properties.oneway}`).addTo(map)
        })
        map.on('click', 'low-areas-fill', (event) => {
          const feature = event.features?.[0]
          if (!feature) return
          new maplibregl.Popup().setLngLat(event.lngLat).setHTML(`<strong>Potential low-lying area</strong><br>Mean elevation: ${feature.properties.mean_elevation_m} m<br>Classification: unverified`).addTo(map)
        })
        map.on('mouseenter', 'roads-line', () => { map.getCanvas().style.cursor = 'pointer' })
        map.on('mouseleave', 'roads-line', () => { map.getCanvas().style.cursor = '' })
        setStatus('ready')
      } catch (error) {
        setStatus(error.message)
      }
    })

    return () => { map.remove(); mapRef.current = null }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (!map || status !== 'ready') return
    map.setLayoutProperty('elevation-fill', 'visibility', layers.elevation ? 'visible' : 'none')
    map.setLayoutProperty('roads-line', 'visibility', layers.roads ? 'visible' : 'none')
    map.setLayoutProperty('low-areas-fill', 'visibility', layers.lowAreas ? 'visible' : 'none')
    map.setLayoutProperty('low-areas-outline', 'visibility', layers.lowAreas ? 'visible' : 'none')
  }, [layers, status])

  const toggle = (key) => setLayers((current) => ({ ...current, [key]: !current[key] }))
  return (
    <section className="relative overflow-hidden border border-slate-700/70 bg-hydro-card">
      <div ref={container} className={compact ? 'h-[380px] w-full' : 'h-[calc(100vh-13rem)] min-h-[440px] w-full'} aria-label="Interactive map of the HydroCast study area" />
      {status === 'loading' && <div className="absolute inset-0 grid place-items-center bg-hydro-surface/90"><LoadingSpinner label="Loading GIS layers" /></div>}
      {status !== 'loading' && status !== 'ready' && <div className="absolute inset-0 grid place-items-center bg-hydro-surface/90 p-6 text-center text-sm text-slate-300">{status} The map cannot show unverified replacement geometry.</div>}
      {status === 'ready' && <div className="absolute bottom-3 left-3 max-w-[260px] border border-slate-600 bg-hydro-surface/95 p-3 text-xs text-slate-200 shadow-lg">
        <p className="mb-2 font-semibold text-white">Layers</p>
        {[['elevation', 'Elevation cells'], ['roads', 'Road network'], ['lowAreas', 'Potential low-lying areas']].map(([key, label]) => <label className="mb-1 flex cursor-pointer items-center gap-2" key={key}><input type="checkbox" checked={layers[key]} onChange={() => toggle(key)} />{label}</label>)}
        <p className="mt-2 border-t border-slate-600 pt-2 leading-4 text-slate-400">Orange areas are terrain indicators only, not confirmed active flooding. Roads are not safe-route results.</p>
      </div>}
    </section>
  )
}

export default FloodMap
