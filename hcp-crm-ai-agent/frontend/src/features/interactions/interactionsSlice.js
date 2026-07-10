import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../app/api'

export const fetchInteractions = createAsyncThunk(
  'interactions/fetchInteractions',
  async (hcpId) => {
    const res = await api.get('/api/interactions/', { params: hcpId ? { hcp_id: hcpId } : {} })
    return res.data
  }
)

export const createInteraction = createAsyncThunk(
  'interactions/createInteraction',
  async (payload) => {
    const res = await api.post('/api/interactions/', payload)
    return res.data
  }
)

export const updateInteraction = createAsyncThunk(
  'interactions/updateInteraction',
  async ({ id, changes }) => {
    const res = await api.patch(`/api/interactions/${id}`, changes)
    return res.data
  }
)

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    items: [],
    status: 'idle',
    submitStatus: 'idle',
    error: null,
  },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchInteractions.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.items = action.payload
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
      })
      .addCase(createInteraction.pending, (state) => {
        state.submitStatus = 'loading'
        state.error = null
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.submitStatus = 'succeeded'
        state.items.unshift(action.payload)
      })
      .addCase(createInteraction.rejected, (state, action) => {
        state.submitStatus = 'failed'
        state.error = action.error.message
      })
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
      })
  },
})

export default interactionsSlice.reducer
