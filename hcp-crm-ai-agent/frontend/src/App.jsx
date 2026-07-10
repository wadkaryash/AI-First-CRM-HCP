import LogInteractionScreen from './components/LogInteractionScreen'

export default function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="sidebar-logo">🩺 AI-First CRM</div>
        <div className="sidebar-sub">HCP Module</div>
        <div className="sidebar-nav-item active">Log Interaction</div>
        <div className="sidebar-nav-item">HCP Directory</div>
        <div className="sidebar-nav-item">Follow-ups</div>
        <div className="sidebar-nav-item">Reports</div>
      </aside>
      <main className="main-content">
        <LogInteractionScreen />
      </main>
    </div>
  )
}
