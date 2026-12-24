import RainfallChart from '../components/charts/RainfallChart'
import LoadingSpinner from '../components/LoadingSpinner'
import { useDataResource } from '../hooks/useDataResource'
import { formatLocalTime } from '../utils/formatters'
import { getRainfall } from '../services/api'

const validRainfall = (data) => Array.isArray(data?.records) && data.records.every((record) => 'data_type' in record && 'timestamp' in record)

function RainfallPage() {
  const { data, loading, error } = useDataResource(getRainfall, validRainfall)
  const records = data?.records ?? []
  return <div className="mx-auto max-w-[1200px] space-y-5"><div><h1 className="text-xl font-semibold text-white">Rainfall</h1><p className="mt-1 text-sm text-slate-400">Hourly precipitation depth and interval-average intensity.</p></div>{loading ? <LoadingSpinner label="Loading rainfall records" /> : error ? <p className="border border-rose-900 bg-rose-950/30 p-4 text-sm text-rose-200">{error}</p> : records.length === 0 ? <p className="border border-slate-700 bg-hydro-card p-4 text-sm text-slate-300">No rainfall records available.</p> : <><section className="border border-slate-700/70 bg-hydro-card p-4"><h2 className="text-sm font-semibold text-white">Precipitation per hourly interval</h2><p className="mt-1 text-xs text-slate-400">Millimetres accumulated over each preceding interval.</p><RainfallChart records={records} /></section><section className="border border-slate-700/70 bg-hydro-card p-4"><h2 className="text-sm font-semibold text-white">Interval-average rainfall intensity</h2><p className="mt-1 text-xs text-slate-400">Millimetres per hour; this is not an instantaneous peak measurement.</p><RainfallChart records={records} metric="rainfall_intensity_mm_per_hour" /></section><section className="border border-slate-700/70 bg-hydro-card p-4 text-sm text-slate-300"><dl className="grid gap-3 sm:grid-cols-2"><div><dt className="text-xs uppercase text-slate-500">Source</dt><dd>{data.metadata?.source ?? 'Unavailable'}</dd></div><div><dt className="text-xs uppercase text-slate-500">Retrieved</dt><dd>{formatLocalTime(data.metadata?.retrieved_at)}</dd></div><div><dt className="text-xs uppercase text-slate-500">Data split</dt><dd>{data.metadata?.counts_by_data_type?.HISTORICAL ?? 0} historical/reanalysis · {data.metadata?.counts_by_data_type?.FORECAST ?? 0} forecast</dd></div><div><dt className="text-xs uppercase text-slate-500">Weather model location</dt><dd>{data.metadata?.model_grid_latitude ?? '—'}, {data.metadata?.model_grid_longitude ?? '—'}</dd></div></dl><p className="mt-4 border-t border-slate-700 pt-3 text-xs leading-5 text-amber-100">Historical records are weather-model/reanalysis values, not verified physical rain-gauge observations. Forecast records are not live sensor readings.</p></section></>}</div>
}

export default RainfallPage
