import { useEffect, useRef, useState } from 'react'
import maplibregl from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
import LoadingSpinner from '../LoadingSpinner'
import { getGisLayers } from '../../services/api'

const bounds = [[73.14, 22.255], [73.24, 22.36]]

function FloodMap({
  compact = false,
  routeGeometry = null,
  originCoordinate = null,
  destinationCoordinate = null,
  originLabel = null,
  destinationLabel = null,
}) {
  const container = useRef(null)
  const mapRef = useRef(null)
  const markerRefs = useRef([])
  const [layers, setLayers] = useState({
    elevation: false,
    roads: true,
    lowAreas: true,
  })
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    if (!container.current || mapRef.current) return undefined

    let active = true
    const map = new maplibregl.Map({
      container: container.current,
      bounds,
      fitBoundsOptions: { padding: 30 },
      style: {
        version: 8,
        sources: {
          osm: {
            type: 'raster',
            tiles: ['https://tile.openstreetmap.org/{z}/{x}/{y}.png'],
            tileSize: 256,
            attribution: '© OpenStreetMap contributors',
          },
        },
        layers: [
          {
            id: 'osm',
            type: 'raster',
            source: 'osm',
            paint: { 'raster-opacity': 0.72 },
          },
        ],
      },
    })

    mapRef.current = map
    map.addControl(new maplibregl.NavigationControl(), 'top-right')

    map.on('load', async () => {
      try {
        const response = await getGisLayers()
        const sources = [
          ['elevation', response.elevation],
          ['roads', response.roads],
          ['low-areas', response.flood_prone_areas],
        ]

        const unavailable = sources
          .filter(([, layer]) => layer?.status !== 'available' || !layer.data)
          .map(([name]) => name)

        if (unavailable.length > 0) {
          throw new Error(`GIS layer unavailable: ${unavailable.join(', ')}`)
        }

        if (!active) return

        sources.forEach(([name, layer]) => {
          map.addSource(name, {
            type: 'geojson',
            data: layer.data,
          })
        })

        map.addLayer({
          id: 'elevation-fill',
          type: 'fill',
          source: 'elevation',
          layout: { visibility: 'none' },
          paint: {
            'fill-color': [
              'interpolate',
              ['linear'],
              ['get', 'elevation_m'],
              30,
              '#1d4ed8',
              37,
              '#22d3ee',
              44,
              '#facc15',
            ],
            'fill-opacity': 0.45,
          },
        })

        map.addLayer({
          id: 'roads-line',
          type: 'line',
          source: 'roads',
          paint: {
            'line-color': '#dbeafe',
            'line-width': ['interpolate', ['linear'], ['zoom'], 12, 1, 16, 3],
            'line-opacity': 0.85,
          },
        })

        map.addLayer({
          id: 'low-areas-fill',
          type: 'fill',
          source: 'low-areas',
          paint: {
            'fill-color': '#f97316',
            'fill-opacity': 0.32,
          },
        })

        map.addLayer({
          id: 'low-areas-outline',
          type: 'line',
          source: 'low-areas',
          paint: {
            'line-color': '#fb923c',
            'line-width': 1.3,
          },
        })

        map.on('click', 'roads-line', (event) => {
          const feature = event.features?.[0]
          if (!feature) return

          const name = feature.properties.name ?? 'Unnamed road'
          const roadType = feature.properties.road_type ?? 'Unavailable'
          const oneway = feature.properties.oneway

          new maplibregl.Popup()
            .setLngLat(event.lngLat)
            .setText(` ${name}\nType: ${roadType}\nOne way: ${oneway}`)
            .addTo(map)
        })

        map.on('click', 'low-areas-fill', (event) => {
          const feature = event.features?.[0]
          if (!feature) return

          new maplibregl.Popup()
            .setLngLat(event.lngLat)
            .setText(
              `Potential low-lying area\nMean elevation: ${feature.properties.mean_elevation_m} m\nClassification: unverified`,
            )
            .addTo(map)
        })

        map.on('mouseenter', 'roads-line', () => {
          map.getCanvas().style.cursor = 'pointer'
        })
        map.on('mouseleave', 'roads-line', () => {
          map.getCanvas().style.cursor = ''
        })

        setStatus('ready')
      } catch (error) {
        if (active) {
          setStatus(
            error instanceof Error ? error.message : 'Could not load GIS layers.',
          )
        }
      }
    })

    return () => {
      active = false
      markerRefs.current.forEach((marker) => marker.remove())
      markerRefs.current = []
      map.remove()
      mapRef.current = null
    }
  }, [])

  useEffect(() => {
    const map = mapRef.current
    if (!map || status !== 'ready') return

    map.setLayoutProperty(
      'elevation-fill',
      'visibility',
      layers.elevation ? 'visible' : 'none',
    )
    map.setLayoutProperty(
      'roads-line',
      'visibility',
      layers.roads ? 'visible' : 'none',
    )
    map.setLayoutProperty(
      'low-areas-fill',
      'visibility',
      layers.lowAreas ? 'visible' : 'none',
    )
    map.setLayoutProperty(
      'low-areas-outline',
      'visibility',
      layers.lowAreas ? 'visible' : 'none',
    )
  }, [layers, status])

  useEffect(() => {
    const map = mapRef.current
    if (!map || status !== 'ready') return

    const routeSource = map.getSource('route')

    if (routeGeometry) {
      const routeFeature = {
        type: 'Feature',
        geometry: routeGeometry,
        properties: {},
      }

      if (routeSource) {
        routeSource.setData(routeFeature)
      } else {
        map.addSource('route', {
          type: 'geojson',
          data: routeFeature,
        })
        map.addLayer({
          id: 'route-casing',
          type: 'line',
          source: 'route',
          paint: {
            'line-color': '#ffffff',
            'line-width': 9,
            'line-opacity': 0.9,
          },
        })
        map.addLayer({
          id: 'route-line',
          type: 'line',
          source: 'route',
          paint: {
            'line-color': '#2563eb',
            'line-width': 5,
            'line-opacity': 1,
          },
        })
      }

      if (map.getLayer('route-casing')) {
        map.setLayoutProperty('route-casing', 'visibility', 'visible')
      }
      if (map.getLayer('route-line')) {
        map.setLayoutProperty('route-line', 'visibility', 'visible')
      }
    } else {
      if (routeSource) {
        routeSource.setData({
          type: 'FeatureCollection',
          features: [],
        })
      }
      if (map.getLayer('route-casing')) {
        map.setLayoutProperty('route-casing', 'visibility', 'none')
      }
      if (map.getLayer('route-line')) {
        map.setLayoutProperty('route-line', 'visibility', 'none')
      }
    }

    markerRefs.current.forEach((marker) => marker.remove())

    const endpoints = [
      {
        coordinate: originCoordinate,
        color: '#64748b',
        label: originLabel ? `Origin:\n${originLabel}` : 'Origin',
      },
      {
        coordinate: destinationCoordinate,
        color: '#dc2626',
        label: destinationLabel
          ? `Destination:\n${destinationLabel}`
          : 'Destination',
      },
    ].filter(
      ({ coordinate }) =>
        Number.isFinite(coordinate?.latitude) &&
        Number.isFinite(coordinate?.longitude),
    )

    markerRefs.current = endpoints.map(({ coordinate, color, label }) =>
      new maplibregl.Marker({ color })
        .setLngLat([coordinate.longitude, coordinate.latitude])
        .setPopup(new maplibregl.Popup({ offset: 25 }).setText(label))
        .addTo(map),
    )

    const routeCoordinates =
      routeGeometry?.type === 'MultiLineString'
        ? routeGeometry.coordinates.flat()
        : routeGeometry?.type === 'LineString'
          ? routeGeometry.coordinates
          : []
    const endpointCoordinates = endpoints.map(({ coordinate }) => [
      coordinate.longitude,
      coordinate.latitude,
    ])
    const allCoordinates = [...routeCoordinates, ...endpointCoordinates]

    if (allCoordinates.length > 0) {
      const routeBounds = new maplibregl.LngLatBounds()
      allCoordinates.forEach((coordinate) => routeBounds.extend(coordinate))

      map.fitBounds(routeBounds, {
        padding: { top: 35, bottom: 35, left: 45, right: 45 },
        maxZoom: 16,
        duration: 600,
      })
    }
  }, [
    routeGeometry,
    originCoordinate?.latitude,
    originCoordinate?.longitude,
    destinationCoordinate?.latitude,
    destinationCoordinate?.longitude,
    originLabel,
    destinationLabel,
    status,
  ])

  const toggle = (key) => {
    setLayers((current) => ({ ...current, [key]: !current[key] }))
  }

  return (
    <section className="relative overflow-hidden border border-slate-700/70 bg-hydro-card">
      <div
        ref={container}
        className={
          compact
            ? 'h-[380px] w-full'
            : 'h-[calc(100vh-13rem)] min-h-[440px] w-full'
        }
        aria-label="Interactive map of the HydroCast study area"
      />

      {status === 'loading' && (
        <div className="absolute inset-0 grid place-items-center bg-hydro-surface/90">
          <LoadingSpinner label="Loading GIS layers" />
        </div>
      )}

      {status !== 'loading' && status !== 'ready' && (
        <div className="absolute inset-0 grid place-items-center bg-hydro-surface/90 p-6 text-center text-sm text-slate-300">
          {status}. GIS data is unavailable; no static fallback is being used.
        </div>
      )}

      {status === 'ready' && (
        <div
          className={
            compact
              ? 'mt-3 flex flex-wrap items-start gap-x-5 gap-y-2 border border-slate-600 bg-hydro-surface/95 p-3 text-xs text-slate-200'
              : 'absolute bottom-3 left-3 max-w-[260px] border border-slate-600 bg-hydro-surface/95 p-3 text-xs text-slate-200 shadow-lg'
          }
        >
          <p
            className={`mb-2 font-semibold text-white ${compact ? 'w-full' : ''}`}
          >
            Layers
          </p>
          {[
            ['elevation', 'Elevation cells'],
            ['roads', 'Road network'],
            ['lowAreas', 'Potential low-lying areas'],
          ].map(([key, label]) => (
            <label
              className={`mb-1 flex cursor-pointer items-center gap-2 ${compact ? 'min-w-[140px]' : ''}`}
              key={key}
            >
              <input
                type="checkbox"
                checked={layers[key]}
                onChange={() => toggle(key)}
              />
              {label}
            </label>
          ))}
          <div
            className={`mt-2 border-t border-slate-600 pt-2 ${compact ? 'w-full' : ''}`}
          >
            <p className="mb-1.5 font-semibold text-white">Legend / Key</p>

            <div className="mb-2">
              <div
                className="h-2.5 w-full rounded-sm border border-slate-600"
                style={{
                  background:
                    'linear-gradient(to right, #1d4ed8, #22d3ee, #facc15)',
                }}
              />
              <div className="mt-0.5 flex justify-between text-[10px] text-slate-400">
                <span>~30 m (Low)</span>
                <span>~37 m</span>
                <span>~44 m (High)</span>
              </div>
            </div>

            <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-[11px] text-slate-300">
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 shrink-0 border border-orange-400 bg-orange-500/50" />
                Low-lying area
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-1.5 w-4 shrink-0 border border-white bg-blue-600" />
                Route
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-full bg-slate-500" />
                Origin (start)
              </span>
              <span className="flex items-center gap-1.5">
                <span className="inline-block h-2.5 w-2.5 shrink-0 rounded-full bg-red-600" />
                Destination
              </span>
            </div>
          </div>

          <p
            className={`mt-2 border-t border-slate-600 pt-2 leading-4 text-slate-400 ${compact ? 'w-full' : ''}`}
          >
            Dark blue shows lower elevation (not active flooding). Orange areas
            are terrain indicators only. DSM heights may include buildings and
            trees.
          </p>
        </div>
      )}
    </section>
  )
}

export default FloodMap