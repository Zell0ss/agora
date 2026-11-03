// Pruebas normativas fase 1, retoque H2.1 (H2-revision.md §2.1; D21): el total del canal
// al cargarlo sale de GET /channels/{id}/cost, con la suma local como respaldo.
import { describe, it, expect, beforeEach, vi } from 'vitest'

vi.mock('../services/api', () => ({
  getChannels: vi.fn(),
  getRoster: vi.fn(),
  getProfiles: vi.fn(),
  getChannelMessages: vi.fn(),
  getChannelCost: vi.fn(),
}))

import * as api from '../services/api'
import { useChannelStore } from './useChannelStore'
import { useThreadStore } from './useThreadStore'

const MESSAGES = [
  { id: 1, role: 'human', profile_id: null, content: 'hola', created_at: '2026-11-03T10:00:00', cost_usd: null },
  { id: 2, role: 'persona', profile_id: 1, content: 'ok', created_at: '2026-11-03T10:00:05', cost_usd: '0.10' },
]

describe('setActive → total del canal', () => {
  beforeEach(() => {
    vi.resetAllMocks()
    api.getRoster.mockResolvedValue([])
    api.getProfiles.mockResolvedValue([])
    api.getChannelMessages.mockResolvedValue(MESSAGES)
    useThreadStore.setState({ accumulatedCost: '0', error: null })
    useChannelStore.setState({ activeChannelId: null, roster: [] })
  })

  it('usa total_cost_usd de /cost en setCost', async () => {
    api.getChannelCost.mockResolvedValue({ total_cost_usd: '0.15' })
    await useChannelStore.getState().setActive(7)
    expect(api.getChannelCost).toHaveBeenCalledWith(7)
    expect(useThreadStore.getState().accumulatedCost).toBe('0.15')
  })

  it('si /cost falla, setCost recibe la suma de messages.cost_usd', async () => {
    api.getChannelCost.mockRejectedValue(new Error('HTTP 500'))
    await useChannelStore.getState().setActive(7)
    expect(useThreadStore.getState().accumulatedCost).toBe('0.1')
    expect(useThreadStore.getState().error).toBeNull()
  })
})
