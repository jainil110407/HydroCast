import { Activity, Droplets } from 'lucide-react'

const isDemo = (import.meta.env.VITE_DATA_MODE ?? 'demo').toLowerCase() === 'demo'

function Navbar() {
  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-700/70 bg-hydro-surface px-4 md:px-6">
      <div className="flex items-center gap-3">
        <Droplets className="text-hydro-cyan" aria-hidden="true" size={23} />
        <div>
          <p className="text-base font-bold tracking-wide text-white">HydroCast</p>
          <p className="text-xs text-slate-400">Vadodara, Gujarat</p>
        </div>
      </div>
      <div className="flex items-center gap-2 text-xs">
        <span className={`inline-flex items-center gap-1.5 rounded px-2 py-1 font-semibold ${isDemo ? 'bg-amber-400/10 text-amber-300' : 'bg-slate-700 text-slate-300'}`}>
          <Activity size={13} aria-hidden="true" />
          {isDemo ? 'DEMO MODE' : 'LIVE UNCONFIGURED'}
        </span>
        <span className="hidden text-slate-400 sm:inline">Repository data only</span>
      </div>
    </header>
  )
}

export default Navbar
