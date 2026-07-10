import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchInteractions } from '../features/interactions/interactionsSlice'

const badgeClass = (sentiment) => {
  if (sentiment === 'Positive') return 'badge badge-positive'
  if (sentiment === 'Negative') return 'badge badge-negative'
  return 'badge badge-neutral'
}

export default function InteractionList() {
  const dispatch = useDispatch()
  const selectedHcpId = useSelector((s) => s.hcp.selectedHcpId)
  const items = useSelector((s) => s.interactions.items)

  useEffect(() => {
    if (selectedHcpId) dispatch(fetchInteractions(selectedHcpId))
  }, [dispatch, selectedHcpId])

  if (!selectedHcpId) return null

  return (
    <div className="log-list">
      <h3>Recent Interactions</h3>
      {items.length === 0 && (
        <div style={{ color: 'var(--color-text-muted)', fontSize: 13 }}>
          No interactions logged yet for this HCP.
        </div>
      )}
      {items.map((item) => (
        <div key={item.id} className="log-item">
          <div className="log-item-main">
            <div className="log-item-title">
              {item.interaction_type} · {item.channel}
            </div>
            <div className="log-item-meta">
              {new Date(item.date).toLocaleString()} · {item.duration_minutes} min ·{' '}
              {item.products_discussed || 'No products noted'}
            </div>
            <div>{item.summary || item.raw_notes}</div>
          </div>
          <span className={badgeClass(item.sentiment)}>{item.sentiment || 'Neutral'}</span>
        </div>
      ))}
    </div>
  )
}
