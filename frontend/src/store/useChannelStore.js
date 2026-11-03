import { create } from 'zustand'
import { getChannels, getRoster, getChannelMessages, getProfiles, getChannelCost } from '../services/api'
import { useThreadStore } from './useThreadStore'

export const useChannelStore = create((set, get) => ({
  channels: [],
  activeChannelId: null,
  roster: [],

  fetchChannels: async () => {
    const channels = await getChannels()
    set({ channels })
  },

  setActive: async (channelId) => {
    set({ activeChannelId: channelId, roster: [] })
    useThreadStore.getState().setMessages([])

    try {
      const [rosterEntries, allProfiles, rawMessages, cost] = await Promise.all([
        getRoster(channelId),
        getProfiles(),
        getChannelMessages(channelId),
        // D21: el total incluye compresión y síntesis; si falla, se usa la suma local (abajo).
        getChannelCost(channelId).catch(() => null),
      ])

      // Discard stale results if user switched channels while fetching
      if (get().activeChannelId !== channelId) return

      const profileMap = Object.fromEntries(allProfiles.map((p) => [p.id, p]))
      const roster = rosterEntries.map((entry) => ({
        ...profileMap[entry.profile_id],
        ...entry,
      }))

      const messages = rawMessages.map((m) => ({
        id: m.id,
        role: m.role,
        profileId: m.profile_id,
        content: m.content,
        time: new Date(m.created_at).toLocaleTimeString('es', {
          hour: '2-digit',
          minute: '2-digit',
        }),
        streaming: false,
        costUsd: m.cost_usd ? String(m.cost_usd) : null,
      }))

      const localTotal = rawMessages.reduce((sum, m) => sum + parseFloat(m.cost_usd || 0), 0)
      const totalCost = cost?.total_cost_usd ?? (localTotal > 0 ? String(localTotal) : '0')

      set({ roster })
      const ts = useThreadStore.getState()
      ts.setMessages(messages)
      ts.setCost(totalCost)
    } catch (err) {
      useThreadStore.getState().setError('Error al cargar el canal. ¿Reintentar?')
    }
  },

  addChannel: (channel) =>
    set((s) => ({ channels: [channel, ...s.channels] })),

  removeChannel: (channelId) =>
    set((s) => ({
      channels: s.channels.filter((c) => c.id !== channelId),
      activeChannelId: s.activeChannelId === channelId ? null : s.activeChannelId,
      roster: s.activeChannelId === channelId ? [] : s.roster,
    })),
}))
