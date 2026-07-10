import { useEffect, useRef, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendChatMessage, resetChat } from '../features/chat/chatSlice'
import { fetchInteractions } from '../features/interactions/interactionsSlice'

const SUGGESTIONS = [
  "Visited Dr. Mehta today, discussed CardioPlus efficacy data, left 5 samples, she was very receptive.",
  "Change the sentiment on that last interaction to neutral",
  "What did we discuss with Dr. Mehta last time?",
  "Schedule a follow-up in 2 weeks to share the new trial data",
]

export default function ChatInterface() {
  const dispatch = useDispatch()
  const { messages, status, sessionId } = useSelector((s) => s.chat)
  const selectedHcpId = useSelector((s) => s.hcp.selectedHcpId)
  const [input, setInput] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const handleSend = async (text) => {
    const message = (text ?? input).trim()
    if (!message) return
    setInput('')
    const result = await dispatch(sendChatMessage({ message, sessionId, hcpId: selectedHcpId }))
    if (result.payload?.interaction) {
      dispatch(fetchInteractions(selectedHcpId))
    }
  }

  return (
    <div className="card" style={{ padding: 0 }}>
      <div className="chat-shell">
        <div className="chat-messages" ref={scrollRef}>
          {messages.length === 0 && (
            <div style={{ color: 'var(--color-text-muted)', fontSize: 13 }}>
              Tell the assistant what happened during your HCP interaction — it will log it,
              extract key details, and can edit or schedule follow-ups for you. Try one of the
              suggestions below.
              <div style={{ marginTop: 12, display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    className="btn btn-secondary"
                    style={{ fontSize: 12, padding: '6px 10px' }}
                    onClick={() => handleSend(s)}
                  >
                    {s.length > 46 ? s.slice(0, 46) + '…' : s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {m.role === 'assistant' && m.toolCalls && m.toolCalls.length > 0 && (
                <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                  {m.toolCalls.map((tc, j) => (
                    <span key={j} className="chat-tool-tag">🔧 {tc}</span>
                  ))}
                </div>
              )}
              <div className={`chat-bubble ${m.role}`}>{m.content}</div>
            </div>
          ))}
          {status === 'loading' && (
            <div className="chat-bubble assistant" style={{ opacity: 0.6 }}>
              Thinking…
            </div>
          )}
        </div>
        <div className="chat-input-row">
          <input
            type="text"
            placeholder="Describe your interaction, or ask to edit a previous one…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleSend()}
            disabled={!selectedHcpId}
          />
          <button className="btn btn-primary" onClick={() => handleSend()} disabled={status === 'loading'}>
            Send
          </button>
          <button className="btn btn-secondary" onClick={() => dispatch(resetChat())}>
            New
          </button>
        </div>
      </div>
    </div>
  )
}
