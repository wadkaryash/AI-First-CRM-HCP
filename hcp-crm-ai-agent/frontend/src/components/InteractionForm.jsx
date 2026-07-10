import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { createInteraction, fetchInteractions } from '../features/interactions/interactionsSlice'

const initialState = {
  interaction_type: 'Visit',
  channel: 'In-person',
  duration_minutes: 15,
  products_discussed: '',
  topics_discussed: '',
  samples_distributed: '',
  materials_shared: '',
  sentiment: 'Neutral',
  summary: '',
  raw_notes: '',
  follow_up_required: false,
  follow_up_notes: '',
}

export default function InteractionForm() {
  const dispatch = useDispatch()
  const selectedHcpId = useSelector((s) => s.hcp.selectedHcpId)
  const submitStatus = useSelector((s) => s.interactions.submitStatus)
  const [form, setForm] = useState(initialState)
  const [submitted, setSubmitted] = useState(false)

  const handleChange = (field) => (e) => {
    const value = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    setForm((f) => ({ ...f, [field]: value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!selectedHcpId) return
    const payload = { ...form, hcp_id: selectedHcpId, source: 'form' }
    await dispatch(createInteraction(payload))
    dispatch(fetchInteractions(selectedHcpId))
    setForm(initialState)
    setSubmitted(true)
    setTimeout(() => setSubmitted(false), 3000)
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      {submitted && (
        <div style={{ marginBottom: 16, color: 'var(--color-positive)', fontSize: 13, fontWeight: 600 }}>
          ✓ Interaction logged successfully
        </div>
      )}
      <div className="form-grid">
        <div className="form-field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={handleChange('interaction_type')}>
            <option>Visit</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
            <option>Virtual Meeting</option>
          </select>
        </div>
        <div className="form-field">
          <label>Channel</label>
          <select value={form.channel} onChange={handleChange('channel')}>
            <option>In-person</option>
            <option>Phone</option>
            <option>Email</option>
            <option>Video</option>
          </select>
        </div>
        <div className="form-field">
          <label>Duration (minutes)</label>
          <input type="number" min="0" value={form.duration_minutes} onChange={handleChange('duration_minutes')} />
        </div>
        <div className="form-field">
          <label>Sentiment</label>
          <select value={form.sentiment} onChange={handleChange('sentiment')}>
            <option>Positive</option>
            <option>Neutral</option>
            <option>Negative</option>
          </select>
        </div>
        <div className="form-field">
          <label>Products Discussed</label>
          <input
            type="text"
            placeholder="e.g. CardioPlus, GlucoBalance"
            value={form.products_discussed}
            onChange={handleChange('products_discussed')}
          />
        </div>
        <div className="form-field">
          <label>Samples Distributed</label>
          <input
            type="text"
            placeholder="e.g. CardioPlus:5"
            value={form.samples_distributed}
            onChange={handleChange('samples_distributed')}
          />
        </div>
        <div className="form-field full">
          <label>Topics Discussed</label>
          <input
            type="text"
            placeholder="e.g. efficacy data, dosing, pricing"
            value={form.topics_discussed}
            onChange={handleChange('topics_discussed')}
          />
        </div>
        <div className="form-field full">
          <label>Notes / Summary</label>
          <textarea
            placeholder="Describe what was discussed..."
            value={form.raw_notes}
            onChange={handleChange('raw_notes')}
          />
        </div>
        <div className="form-field full">
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={form.follow_up_required}
              onChange={handleChange('follow_up_required')}
            />
            Follow-up required
          </label>
        </div>
        {form.follow_up_required && (
          <div className="form-field full">
            <label>Follow-up Notes</label>
            <input
              type="text"
              placeholder="What should the follow-up cover?"
              value={form.follow_up_notes}
              onChange={handleChange('follow_up_notes')}
            />
          </div>
        )}
      </div>
      <div className="form-actions">
        <button type="button" className="btn btn-secondary" onClick={() => setForm(initialState)}>
          Clear
        </button>
        <button type="submit" className="btn btn-primary" disabled={submitStatus === 'loading' || !selectedHcpId}>
          {submitStatus === 'loading' ? 'Saving…' : 'Log Interaction'}
        </button>
      </div>
    </form>
  )
}
