import { useState } from 'react'
import HcpSelector from './HcpSelector'
import InteractionForm from './InteractionForm'
import ChatInterface from './ChatInterface'
import InteractionList from './InteractionList'

export default function LogInteractionScreen() {
  const [mode, setMode] = useState('form') // 'form' | 'chat'

  return (
    <div>
      <div className="page-header">
        <div>
          <h1 className="page-title">Log Interaction</h1>
          <p className="page-subtitle">
            Record an HCP interaction via structured form or conversational AI assistant.
          </p>
        </div>
        <div className="mode-toggle">
          <button className={mode === 'form' ? 'active' : ''} onClick={() => setMode('form')}>
            📋 Structured Form
          </button>
          <button className={mode === 'chat' ? 'active' : ''} onClick={() => setMode('chat')}>
            💬 Conversational
          </button>
        </div>
      </div>

      <HcpSelector />

      {mode === 'form' ? <InteractionForm /> : <ChatInterface />}

      <InteractionList />
    </div>
  )
}
