import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import ExportModal from './ExportModal'
import { useChannelStore } from '../../store/useChannelStore'
import { useThreadStore } from '../../store/useThreadStore'

describe('ExportModal · etiqueta de modo en el markdown', () => {
  it.each([
    ['debate', 'Debate'],
    ['critica', 'Crítica'],
    ['reflexion', 'Reflexión'],
  ])('modo %s → %s', (mode, label) => {
    useChannelStore.setState({
      channels: [{ id: 1, title: 'Canal', mode }],
      activeChannelId: 1,
      roster: [{ profile_id: 1, name: 'Sócrates', funcion: 'x' }],
    })
    useThreadStore.setState({ messages: [] })
    render(<ExportModal onClose={() => {}} />)
    expect(screen.getByText(new RegExp(`_${label} · Sócrates`))).toBeInTheDocument()
  })
})
