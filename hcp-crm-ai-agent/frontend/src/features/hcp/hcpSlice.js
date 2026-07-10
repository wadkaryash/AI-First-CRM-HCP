import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../app/api'

export const fetchHcps = createAsyncThunk('hcp/fetchHcps', async () => {
  const res = await api.get('/api/hcps/')
  return res.data
})

const hcpSlice = createSlice({
  name: 'hcp',
  initialState: {
    list: [],
    selectedHcpId: null,
    status: 'idle',
    error: null,
  },
  reducers: {
    selectHcp(state, action) {
      state.selectedHcpId = action.payload
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchHcps.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.list = action.payload
        if (!state.selectedHcpId && action.payload.length > 0) {
          state.selectedHcpId = action.payload[0].id
        }
      })
      .addCase(fetchHcps.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
      })
  },
})

export const { selectHcp } = hcpSlice.actions
export default hcpSlice.reducer
