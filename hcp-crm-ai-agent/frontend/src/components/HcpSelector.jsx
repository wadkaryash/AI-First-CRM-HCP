import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { fetchHcps, selectHcp } from '../features/hcp/hcpSlice'

export default function HcpSelector() {
  const dispatch = useDispatch()
  const { list, selectedHcpId, status } = useSelector((s) => s.hcp)

  useEffect(() => {
    dispatch(fetchHcps())
  }, [dispatch])

  return (
    <div className="hcp-picker">
      <label style={{ fontSize: 13, fontWeight: 600, color: 'var(--color-text-muted)' }}>
        HCP:
      </label>
      <select
        value={selectedHcpId || ''}
        onChange={(e) => dispatch(selectHcp(e.target.value))}
        disabled={status === 'loading'}
      >
        {list.map((hcp) => (
          <option key={hcp.id} value={hcp.id}>
            {hcp.name} — {hcp.specialty} ({hcp.tier})
          </option>
        ))}
      </select>
    </div>
  )
}
