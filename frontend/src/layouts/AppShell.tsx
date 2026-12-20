import { useEffect, useState } from 'react'
import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { Award, BarChart3, BookOpen, BrainCircuit, ChevronLeft, Flame, LayoutDashboard, LogOut, MessageCircleMore, Mic2, Network, Settings, Sparkles, Target, Trophy, Upload } from 'lucide-react'
import { useAuthStore } from '../stores/auth'

const navigation = [
  ['Dashboard', '/app', LayoutDashboard], ['Learning path', '/app/path', Network], ['Courses', '/app/courses', BookOpen], ['Practice', '/app/practice', Target], ['Pronunciation lab', '/app/pronunciation', Mic2], ['AI conversation', '/app/conversation', MessageCircleMore], ['Document tutor', '/app/tutor', Upload], ['Mistake memory', '/app/mistakes', BrainCircuit], ['Knowledge graph', '/app/graph', Network], ['Smart revision', '/app/revision', Sparkles], ['Analytics', '/app/analytics', BarChart3], ['Achievements', '/app/achievements', Award], ['Settings', '/app/settings', Settings],
] as const

export function AppShell() {
  const user = useAuthStore((state) => state.user)
  const logout = useAuthStore((state) => state.logout)
  const [compact, setCompact] = useState(false)
  const navigate = useNavigate()
  useEffect(() => { document.body.classList.toggle('dark', Boolean(localStorage.getItem('linguamind_dark'))) }, [])
  return <div className={`app-shell ${compact ? 'compact' : ''}`}>
    <aside className="sidebar">
      <div className="brand"><span className="brand-mark">L</span><span className="brand-name">linguamind</span><button className="icon-button collapse" onClick={() => setCompact(!compact)} aria-label="Toggle navigation"><ChevronLeft size={18} /></button></div>
      <nav>{navigation.map(([label, to, Icon]) => <NavLink key={to} to={to} end={to === '/app'} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} title={label}><Icon size={19} /><span>{label}</span></NavLink>)}</nav>
      <div className="sidebar-footer"><div className="profile-dot">{user?.display_name[0]?.toUpperCase()}</div><div className="profile-copy"><strong>{user?.display_name}</strong><span>{user?.xp ?? 0} XP · {user?.streak ?? 0} day streak</span></div><button className="icon-button" aria-label="Log out" onClick={() => { logout(); navigate('/') }}><LogOut size={18} /></button></div>
    </aside>
    <main className="workspace"><header className="topbar"><div><span className="eyebrow">YOUR LEARNING SPACE</span><h1>Make today count.</h1></div><div className="top-stats"><span><Flame size={17} /> {user?.streak ?? 0}</span><span><Trophy size={17} /> {user?.xp ?? 0} XP</span></div></header><div className="page"><Outlet /></div></main>
  </div>
}
