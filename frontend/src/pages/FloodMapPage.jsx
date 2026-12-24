import FloodMap from '../components/map/FloodMap'

function FloodMapPage() {
  return <div className="mx-auto max-w-[1600px] space-y-4"><div><h1 className="text-xl font-semibold text-white">Flood map</h1><p className="mt-1 text-sm text-slate-400">Terrain and road reference layers for the defined Vadodara study area.</p></div><FloodMap /><p className="border-l-2 border-amber-400/70 bg-amber-400/5 p-3 text-sm leading-6 text-amber-100">Potential low-lying areas are derived from terrain analysis. They are not confirmed active flood areas. The displayed road network is not a safe-route result.</p></div>
}

export default FloodMapPage
