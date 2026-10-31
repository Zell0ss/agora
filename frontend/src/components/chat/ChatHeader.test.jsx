import { describe, it, expect, beforeEach } from 'vitest'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import ChatHeader from './ChatHeader'
import { useChannelStore } from '../../store/useChannelStore'

function badgeFor(mode) {
  useChannelStore.setState({
    channels: [{ id: 1, title: 'Canal', mode }],
    activeChannelId: 1,
    roster: [],
  })
  const { container } = render(
    <MemoryRouter>
      <ChatHeader onExport={() => {}} onSynthesize={() => {}} onBack={() => {}} />
    </MemoryRouter>,
  )
  return container.querySelector('.t-badge.is-mode')?.textContent
}

describe('ChatHeader · etiqueta de modo', () => {
  beforeEach(() => useChannelStore.setState({ channels: [], activeChannelId: null, roster: [] }))

  it('muestra Debate', () => expect(badgeFor('debate')).toBe('Debate'))
  it('muestra Crítica', () => expect(badgeFor('critica')).toBe('Crítica'))
  it('muestra Reflexión', () => expect(badgeFor('reflexion')).toBe('Reflexión'))
})
