import { useState } from 'react'
import { BarChart3, CloudRain, Map, Menu, Route, X } from 'lucide-react'
import { NavLink } from 'react-router-dom'

const links = [
  ['Dashboard', '/', BarChart3],
  ['Flood Map', '/flood-map', Map],
  ['Rainfall', '/rainfall', CloudRain],
  ['Predictions', '/predictions', BarChart3],
  ['Safe Routes', '/safe-routes', Route],
]

function Sidebar() {
  const [open, setOpen] = useState(false)
  const navigation = (
    <nav className="space-y-1 p-3" aria-label="Primary navigation">
      {links.map(([label, path, Icon]) => (
        <NavLink key={path} to={path} onClick={() => setOpen(false)} className={({ isActive }) => `flex items-center gap-3 rounded-md px-3 py-2.5 text-sm font-medium ${isActive ? 'bg-hydro-card text-hydro-cyan' : 'text-slate-300 hover:bg-slate-800 hover:text-white'}`}>
          <Icon size={18} aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  )

  return (
    <>
      <button type="button" className="fixed bottom-4 right-4 z-50 rounded-full bg-hydro-blue p-3 text-white shadow-lg md:hidden" onClick={() => setOpen(!open)} aria-label="Toggle navigation" aria-expanded={open}>
        {open ? <X size={20} /> : <Menu size={20} />}
      </button>
      {open && <button className="fixed inset-0 z-30 bg-black/50 md:hidden" onClick={() => setOpen(false)} aria-label="Close navigation" />}
      <aside className={`fixed bottom-0 left-0 top-16 z-40 w-60 border-r border-slate-700/70 bg-hydro-surface transition-transform md:translate-x-0 ${open ? 'translate-x-0' : '-translate-x-full'}`}>
        {navigation}
        <p className="absolute bottom-4 px-4 text-xs leading-5 text-slate-500">Operational display. Verify local conditions and official instructions.</p>
      </aside>
    </>
  )
}

export default Sidebar
