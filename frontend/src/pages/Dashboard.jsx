import AlertPanel from '../components/dashboard/AlertPanel'
import RiskPanel from '../components/dashboard/RiskPanel'
import StatCard from '../components/dashboard/StatCard'
import RainfallChart from '../components/charts/RainfallChart'
import FloodMap from '../components/map/FloodMap'
import LoadingSpinner from '../components/LoadingSpinner'
import { useDataResource } from '../hooks/useDataResource'
import { getHydrology, getRainfall } from '../services/api'
import { formatLocalTime } from '../utils/formatters'

const validRecords = (data) => Array.isArray(data?.records)

const validHydrology = (data) =>
  ['runoff', 'drainage', 'water_accumulation'].every((key) =>
    ['available', 'unavailable'].includes(data?.[key]?.status),
  )

function describeHydrologyValue(
  hydrology,
  component,
  record,
  property,
  missingMessage,
  unit,
) {
  if (hydrology.loading) return 'Loading…'
  if (hydrology.error) return 'Hydrology API unavailable.'
  if (component?.status !== 'available') return 'Hydrology output unavailable.'

  const value = record?.[property]
  if (value === null || value === undefined) return missingMessage

  return `${value} ${unit}`
}

function Dashboard() {
  const rainfall = useDataResource(getRainfall, validRecords)
  const hydrology = useDataResource(getHydrology, validHydrology)

  const records = rainfall.data?.records ?? []
  const forecastCount = records.filter(
    (record) => record.data_type === 'FORECAST',
  ).length

  const runoff = hydrology.data?.runoff
  const drainage = hydrology.data?.drainage
  const accumulation = hydrology.data?.water_accumulation

  const latestRunoff = runoff?.data?.records?.at(-1)
  const latestDrainage = drainage?.data?.records?.at(-1)
  const latestAccumulation = accumulation?.data?.records?.at(-1)

  return (
    <div className="mx-auto max-w-[1600px] space-y-5">
      <div>
        <h1 className="text-xl font-semibold text-white">Operational overview</h1>
        <p className="mt-1 text-sm text-slate-400">
          Alkapuri · Sayajigunj · Akota — repository output review
        </p>
      </div>

      <div className="grid gap-px border border-slate-700/70 bg-slate-700/70 sm:grid-cols-3">
        <StatCard
          label="Rainfall records"
          value={rainfall.loading ? 'Loading…' : records.length || 'Unavailable'}
          detail="Hourly model/reanalysis and forecast records"
          tone="cyan"
        />
        <StatCard
          label="Forecast records"
          value={rainfall.loading ? 'Loading…' : forecastCount || 'Unavailable'}
          detail="Not a live warning feed"
        />
        <StatCard
          label="Safe routing"
          value="Not connected"
          detail="Route API requires OSM node IDs"
          tone="warning"
        />
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_340px]">
        <div>
          <FloodMap compact />
          <p className="mt-2 text-xs text-slate-500">
            GIS source copies: current team outputs. External basemap: OpenStreetMap.
          </p>
        </div>
        <div className="space-y-5">
          <RiskPanel accumulation={accumulation?.data} />
          <AlertPanel />
        </div>
      </div>

      <section className="border border-slate-700/70 bg-hydro-card p-4">
        <div className="mb-2 flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-sm font-semibold text-white">Hourly rainfall</h2>
          <p className="text-xs text-slate-400">
            {rainfall.data?.metadata?.source ?? 'Source unavailable'} · retrieved{' '}
            {formatLocalTime(rainfall.data?.metadata?.retrieved_at)}
          </p>
        </div>
        {rainfall.loading ? (
          <LoadingSpinner />
        ) : rainfall.error ? (
          <p className="text-sm text-rose-300">{rainfall.error}</p>
        ) : records.length ? (
          <RainfallChart records={records} />
        ) : (
          <p className="text-sm text-slate-300">No rainfall records available.</p>
        )}
      </section>

      <section className="border border-slate-700/70 bg-hydro-card p-4">
        <div className="mb-4">
          <h2 className="text-sm font-semibold text-white">Hydrology output status</h2>
          <p className="mt-1 text-xs text-slate-400">
            Screening outputs; values are not municipal measurements or flood-depth predictions.
          </p>
          {hydrology.error && (
            <p className="mt-2 text-sm text-rose-300">{hydrology.error}</p>
          )}
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          <article className="border border-slate-700/70 bg-hydro-surface p-3">
            <h3 className="text-sm font-medium text-white">Runoff</h3>
            <p className="mt-2 text-sm text-amber-200">
              {describeHydrologyValue(
                hydrology,
                runoff,
                latestRunoff,
                'runoff_m3_per_second',
                'Unavailable — validated catchment area required.',
                'm³/s',
              )}
            </p>
            <dl className="mt-3 space-y-1 text-xs text-slate-400">
              <div className="flex justify-between gap-3">
                <dt>Status</dt>
                <dd>{latestRunoff?.status ?? 'Unavailable'}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Timestamp</dt>
                <dd>{formatLocalTime(latestRunoff?.timestamp)}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Coefficient</dt>
                <dd>{latestRunoff?.runoff_coefficient ?? 'Unavailable'} (assumption)</dd>
              </div>
            </dl>
          </article>

          <article className="border border-slate-700/70 bg-hydro-surface p-3">
            <h3 className="text-sm font-medium text-white">Drainage</h3>
            <p className="mt-2 text-sm text-amber-200">
              {describeHydrologyValue(
                hydrology,
                drainage,
                latestDrainage,
                'drainage_outflow_m3_per_second',
                'Outflow unavailable — missing runoff input.',
                'm³/s',
              )}
            </p>
            <dl className="mt-3 space-y-1 text-xs text-slate-400">
              <div className="flex justify-between gap-3">
                <dt>Network capacity</dt>
                <dd>
                  {latestDrainage?.network_capacity_m3_per_second ?? 'Unavailable'} m³/s
                </dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Bottleneck</dt>
                <dd>{latestDrainage?.bottleneck_drainage_id ?? 'Unavailable'}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Status</dt>
                <dd>{latestDrainage?.capacity_status ?? 'Unavailable'}</dd>
              </div>
            </dl>
            <p className="mt-3 text-xs text-amber-100">
              SIMULATED conceptual network; not municipal drainage infrastructure.
            </p>
          </article>

          <article className="border border-slate-700/70 bg-hydro-surface p-3">
            <h3 className="text-sm font-medium text-white">Water accumulation</h3>
            <p className="mt-2 text-sm text-amber-200">
              {describeHydrologyValue(
                hydrology,
                accumulation,
                latestAccumulation,
                'estimated_accumulation_m3',
                'Unavailable — missing runoff input.',
                'm³',
              )}
            </p>
            <dl className="mt-3 space-y-1 text-xs text-slate-400">
              <div className="flex justify-between gap-3">
                <dt>Status</dt>
                <dd>{latestAccumulation?.status ?? 'Unavailable'}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Data status</dt>
                <dd>{latestAccumulation?.data_status ?? 'Unavailable'}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt>Unit</dt>
                <dd>m³, not depth</dd>
              </div>
            </dl>
          </article>
        </div>
      </section>
    </div>
  )
}

export default Dashboard