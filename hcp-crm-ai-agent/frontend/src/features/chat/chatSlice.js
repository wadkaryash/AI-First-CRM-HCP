import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../app/api'

export const sendChatMessage = createAsyncThunk(
  'chat/sendChatMessage',
  async ({ message, sessionId, hcpId }) => {
    const res = await api.post('/api/chat/', {
      message,
      session_id: sessionId || null,
      hcp_id: hcpId || null,
    })
    return res.data
  }
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    sessionId: null,
    messages: [], // { role: 'user' | 'assistant', content, toolCalls? }
    status: 'idle',
    error: null,
    lastInteraction: null,
  },
  reducers: {
    resetChat(state) {
      state.sessionId = null
      state.messages = []
      state.lastInteraction = null
      state.error = null
      state.status = 'idle'
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChatMessage.pending, (state, action) => {
        state.status = 'loading'
        state.error = null
        state.messages.push({ role: 'user', content: action.meta.arg.message })
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.sessionId = action.payload.session_id
        state.messages.push({
          role: 'assistant',
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls,
        })
        if (action.payload.interaction) {
          state.lastInteraction = action.payload.interaction
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
        state.messages.push({
          role: 'assistant',
          content: 'Sorry, something went wrong reaching the agent. Please try again.',
        })
      })
  },
})

export const { resetChat } = chatSlice.actions
export default chatSlice.reducer
