import { useEffect, useState } from 'react'
import FloodMap from '../components/map/FloodMap'
import SafeRoutePanel from '../components/routes/SafeRoutePanel'
import { postSafeRouteByCoordinates } from '../services/api'

const VADODARA_VIEWBOX = '73.14,22.36,73.24,22.25'
const STORAGE_KEY = 'hydrocast_saved_route_v1'

function loadSavedRoute() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return null
    return JSON.parse(raw)
  } catch {
    return null
  }
}

async function searchAddresses(query) {
  if (query.trim().length < 3) return []

  const params = new URLSearchParams({
    format: 'jsonv2',
    q: `${query}, Vadodara, Gujarat, India`,
    countrycodes: 'in',
    viewbox: VADODARA_VIEWBOX,
    bounded: '1',
    addressdetails: '1',
    limit: '5',
  })

  const response = await fetch(
    `https://nominatim.openstreetmap.org/search?${params.toString()}`,
  )

  if (!response.ok) {
    throw new Error('Address search is currently unavailable.')
  }

  return response.json()
}

async function reverseAddress(latitude, longitude) {
  try {
    const params = new URLSearchParams({
      format: 'jsonv2',
      lat: String(latitude),
      lon: String(longitude),
    })

    const response = await fetch(
      `https://nominatim.openstreetmap.org/reverse?${params.toString()}`,
    )

    if (!response.ok) return null
    return await response.json()
  } catch {
    return null
  }
}

function AddressInput({
  id,
  label,
  value,
  suggestions,
  onChange,
  onSelect,
  loading,
}) {
  return (
    <div className="relative mt-4">
      <label className="block text-sm text-slate-300" htmlFor={id}>
        {label}
        <input
          id={id}
          name={id}
          value={value}
          required
          autoComplete="off"
          onChange={(event) => onChange(event.target.value)}
          className="mt-1 w-full border border-slate-600 bg-hydro-background px-3 py-2 text-white outline-none focus:border-hydro-cyan"
          placeholder={`Enter ${label.toLowerCase()}`}
        />
      </label>

      {loading && (
        <p className="mt-1 text-xs text-slate-400">Searching addresses…</p>
      )}

      {suggestions.length > 0 && (
        <div className="absolute z-20 mt-1 max-h-56 w-full overflow-auto border border-slate-600 bg-hydro-surface shadow-lg">
          {suggestions.map((suggestion) => (
            <button
              key={suggestion.place_id}
              type="button"
              onClick={() => onSelect(suggestion)}
              className="block w-full border-b border-slate-700 px-3 py-2 text-left text-xs leading-5 text-slate-200 last:border-b-0 hover:bg-slate-700"
            >
              {suggestion.display_name}
            </button>
          ))}
        </div>
      )}
    </div>
  )
}

function SafeRoutePage() {
  const saved = loadSavedRoute()

  const [originText, setOriginText] = useState(saved?.originText ?? '')
  const [destinationText, setDestinationText] = useState(
    saved?.destinationText ?? '',
  )
  const [originSuggestions, setOriginSuggestions] = useState([])
  const [destinationSuggestions, setDestinationSuggestions] = useState([])
  const [origin, setOrigin] = useState(saved?.origin ?? null)
  const [destination, setDestination] = useState(saved?.destination ?? null)
  const [searching, setSearching] = useState({
    origin: false,
    destination: false,
  })
  const [routeState, setRouteState] = useState({
    loading: false,
    error: null,
    result: saved?.result ?? null,
    startAddress: saved?.startAddress ?? null,
    destinationAddress: saved?.destinationAddress ?? null,
  })
  const [error, setError] = useState(null)

  // Persist route & inputs across tab switches and page refreshes
  useEffect(() => {
    try {
      if (!originText && !destinationText && !routeState.result) {
        window.localStorage.removeItem(STORAGE_KEY)
        return
      }
      window.localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          originText,
          destinationText,
          origin,
          destination,
          result: routeState.result,
          startAddress: routeState.startAddress,
          destinationAddress: routeState.destinationAddress,
        }),
      )
    } catch {
      // Ignore storage quota errors
    }
  }, [
    originText,
    destinationText,
    origin,
    destination,
    routeState.result,
    routeState.startAddress,
    routeState.destinationAddress,
  ])

  useEffect(() => {
    if (originText.trim().length < 3 || origin) {
      setOriginSuggestions([])
      return
    }

    const timeoutId = window.setTimeout(async () => {
      setSearching((current) => ({ ...current, origin: true }))
      try {
        setOriginSuggestions(await searchAddresses(originText))
      } catch (searchError) {
        setError(searchError.message)
      } finally {
        setSearching((current) => ({ ...current, origin: false }))
      }
    }, 350)

    return () => window.clearTimeout(timeoutId)
  }, [originText, origin])

  useEffect(() => {
    if (destinationText.trim().length < 3 || destination) {
      setDestinationSuggestions([])
      return
    }

    const timeoutId = window.setTimeout(async () => {
      setSearching((current) => ({ ...current, destination: true }))
      try {
        setDestinationSuggestions(await searchAddresses(destinationText))
      } catch (searchError) {
        setError(searchError.message)
      } finally {
        setSearching((current) => ({ ...current, destination: false }))
      }
    }, 350)

    return () => window.clearTimeout(timeoutId)
  }, [destinationText, destination])

  function handleOriginChange(value) {
    setOriginText(value)
    setOrigin(null)
    setRouteState({
      loading: false,
      error: null,
      result: null,
      startAddress: null,
      destinationAddress: null,
    })
    setError(null)
  }

  function handleDestinationChange(value) {
    setDestinationText(value)
    setDestination(null)
    setRouteState({
      loading: false,
      error: null,
      result: null,
      startAddress: null,
      destinationAddress: null,
    })
    setError(null)
  }

  function handleClear() {
    setOriginText('')
    setDestinationText('')
    setOrigin(null)
    setDestination(null)
    setOriginSuggestions([])
    setDestinationSuggestions([])
    setRouteState({
      loading: false,
      error: null,
      result: null,
      startAddress: null,
      destinationAddress: null,
    })
    setError(null)
    try {
      window.localStorage.removeItem(STORAGE_KEY)
    } catch {
      // ignore
    }
  }

  async function handleSubmit(event) {
    event.preventDefault()

    if (!origin || !destination) {
      setRouteState({
        loading: false,
        error: 'Select an origin and destination from the address suggestions.',
        result: null,
        startAddress: null,
        destinationAddress: null,
      })
      return
    }

    setRouteState({
      loading: true,
      error: null,
      result: null,
      startAddress: null,
      destinationAddress: null,
    })

    try {
      const result = await postSafeRouteByCoordinates({
        start_latitude: Number(origin.lat),
        start_longitude: Number(origin.lon),
        destination_latitude: Number(destination.lat),
        destination_longitude: Number(destination.lon),
      })

      // Show route + grey/red markers immediately without waiting for Nominatim
      setRouteState({
        loading: false,
        error: null,
        result,
        startAddress: null,
        destinationAddress: null,
      })

      const [startAddress, destinationAddress] = await Promise.all([
        reverseAddress(
          result.start_coordinate.latitude,
          result.start_coordinate.longitude,
        ),
        reverseAddress(
          result.destination_coordinate.latitude,
          result.destination_coordinate.longitude,
        ),
      ])

      setRouteState((current) =>
        current.result === result
          ? { ...current, startAddress, destinationAddress }
          : current,
      )
    } catch (routeError) {
      setRouteState({
        loading: false,
        error:
          routeError instanceof Error
            ? routeError.message
            : 'Route request failed.',
        result: null,
        startAddress: null,
        destinationAddress: null,
      })
    }
  }

  return (
    <div className="mx-auto max-w-[1400px] space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Safe routes</h1>
        <p className="mt-1 text-sm text-slate-400">
          Search addresses within Vadodara. Grey marker = Origin, Red marker = Destination.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
        <div className="space-y-5">
          <form
            className="border border-slate-700/70 bg-hydro-card p-4"
            onSubmit={handleSubmit}
          >
            <h2 className="text-sm font-semibold text-white">Route request</h2>

            <AddressInput
              id="origin"
              label="Origin"
              value={originText}
              suggestions={originSuggestions}
              loading={searching.origin}
              onChange={handleOriginChange}
              onSelect={(suggestion) => {
                setOrigin(suggestion)
                setOriginText(suggestion.display_name)
                setOriginSuggestions([])
              }}
            />

            <AddressInput
              id="destination"
              label="Destination"
              value={destinationText}
              suggestions={destinationSuggestions}
              loading={searching.destination}
              onChange={handleDestinationChange}
              onSelect={(suggestion) => {
                setDestination(suggestion)
                setDestinationText(suggestion.display_name)
                setDestinationSuggestions([])
              }}
            />

            {error && <p className="mt-3 text-sm text-rose-300">{error}</p>}

            <div className="mt-4 flex gap-2">
              <button
                type="submit"
                className="flex-1 bg-hydro-blue px-3 py-2 text-sm font-semibold text-white hover:bg-blue-500"
              >
                Show route
              </button>
              <button
                type="button"
                onClick={handleClear}
                className="border border-slate-600 bg-hydro-background px-3 py-2 text-sm text-slate-300 hover:bg-slate-700"
              >
                Clear
              </button>
            </div>
          </form>

          <SafeRoutePanel
            loading={routeState.loading}
            error={routeState.error}
            result={routeState.result}
            originAddress={
              routeState.startAddress?.display_name ?? origin?.display_name
            }
            destinationAddress={
              routeState.destinationAddress?.display_name ??
              destination?.display_name
            }
          />
        </div>

        <div>
          <FloodMap
            compact
            routeGeometry={routeState.result?.route?.geometry ?? null}
            originCoordinate={routeState.result?.start_coordinate ?? null}
            destinationCoordinate={
              routeState.result?.destination_coordinate ?? null
            }
            originLabel={
              routeState.startAddress?.display_name ??
              origin?.display_name ??
              originText
            }
            destinationLabel={
              routeState.destinationAddress?.display_name ??
              destination?.display_name ??
              destinationText
            }
          />
          <p className="mt-2 text-xs text-slate-500">
            Shortest-distance route over the GIS road network. Grey marker =
            Origin, Red marker = Destination.
          </p>
        </div>
      </div>
    </div>
  )
}

export default SafeRoutePage