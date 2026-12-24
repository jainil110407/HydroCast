import { useState } from 'react'
import FloodMap from '../components/map/FloodMap'
import SafeRoutePanel from '../components/routes/SafeRoutePanel'
import { postSafeRoute } from '../services/api'

function SafeRoutePage() {
  const [routeState, setRouteState] = useState({
    loading: false,
    error: null,
    result: null,
  })

  async function handleSubmit(event) {
    event.preventDefault()

    const formData = new FormData(event.currentTarget)
    const startNodeId = Number(formData.get('start_node_id'))
    const destinationNodeId = Number(formData.get('destination_node_id'))

    if (
      !Number.isSafeInteger(startNodeId) ||
      !Number.isSafeInteger(destinationNodeId)
    ) {
      setRouteState({
        loading: false,
        error: 'Enter valid integer OSM node IDs.',
        result: null,
      })
      return
    }

    setRouteState({ loading: true, error: null, result: null })

    try {
      const result = await postSafeRoute({
        start_node_id: startNodeId,
        destination_node_id: destinationNodeId,
      })
      setRouteState({ loading: false, error: null, result })
    } catch (error) {
      setRouteState({
        loading: false,
        error: error instanceof Error ? error.message : 'Route request failed.',
        result: null,
      })
    }
  }

  return (
    <div className="mx-auto max-w-[1400px] space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Route planning</h1>
        <p className="mt-1 text-sm text-slate-400">
          Shortest-distance route baseline; not a flood-safety result.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-[340px_minmax(0,1fr)]">
        <div className="space-y-5">
          <form
            className="border border-slate-700/70 bg-hydro-card p-4"
            onSubmit={handleSubmit}
          >
            <h2 className="text-sm font-semibold text-white">Route request</h2>
            <p className="mt-2 text-xs leading-5 text-slate-400">
              Enter node IDs from the GIS road data. Street names and addresses
              are not supported.
            </p>

            <label
              className="mt-4 block text-sm text-slate-300"
              htmlFor="start_node_id"
            >
              Start OSM node ID
              <input
                id="start_node_id"
                name="start_node_id"
                type="number"
                min="1"
                step="1"
                required
                className="mt-1 w-full border border-slate-600 bg-hydro-background px-3 py-2 text-white outline-none focus:border-hydro-cyan"
              />
            </label>

            <label
              className="mt-4 block text-sm text-slate-300"
              htmlFor="destination_node_id"
            >
              Destination OSM node ID
              <input
                id="destination_node_id"
                name="destination_node_id"
                type="number"
                min="1"
                step="1"
                required
                className="mt-1 w-full border border-slate-600 bg-hydro-background px-3 py-2 text-white outline-none focus:border-hydro-cyan"
              />
            </label>

            <button
              type="submit"
              disabled={routeState.loading}
              className="mt-4 w-full bg-hydro-blue px-3 py-2 text-sm font-semibold text-white hover:bg-blue-500 disabled:cursor-wait disabled:opacity-60"
            >
              {routeState.loading ? 'Calculating…' : 'Calculate route'}
            </button>
          </form>

          <SafeRoutePanel
            loading={routeState.loading}
            error={routeState.error}
            result={routeState.result}
          />
        </div>

        <div>
          <FloodMap
            compact
            routeGeometry={routeState.result?.route?.geometry ?? null}
          />
          <p className="mt-2 text-xs text-slate-500">
            The displayed route is distance-only; it is not verified as safe.
          </p>
        </div>
      </div>
    </div>
  )
}

export default SafeRoutePage