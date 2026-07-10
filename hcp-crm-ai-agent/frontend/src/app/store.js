import { configureStore } from '@reduxjs/toolkit'
import hcpReducer from '../features/hcp/hcpSlice'
import interactionsReducer from '../features/interactions/interactionsSlice'
import chatReducer from '../features/chat/chatSlice'

export const store = configureStore({
  reducer: {
    hcp: hcpReducer,
    interactions: interactionsReducer,
    chat: chatReducer,
  },
})
