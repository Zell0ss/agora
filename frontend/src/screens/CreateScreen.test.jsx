import { describe, it, expect, beforeEach, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'

vi.mock('../services/api', () => ({
  getProfiles: vi.fn(),
  createChannel: vi.fn(),
  addToRoster: vi.fn(),
  getChannels: vi.fn(),
  getRoster: vi.fn(),
  getChannelMessages: vi.fn(),
}))

import * as api from '../services/api'
import CreateScreen from './CreateScreen'

const PROFILES = [
  { id: 1, name: 'Sócrates', tipo: 'tertuliano', color: 'vera', funcion: 'Pregunta', archived: false },
  { id: 2, name: 'Platón', tipo: 'tertuliano', color: 'bruno', funcion: 'Idealiza', archived: false },
  { id: 3, name: 'Tío Gilito', tipo: 'tertuliano', color: 'oro', funcion: 'Cuenta', archived: false },
  { id: 10, name: 'RUIZ', tipo: 'facilitador', color: 'bruno', funcion: 'Modera', archived: false },
]

async function setup() {
  const user = userEvent.setup()
  render(
    <MemoryRouter>
      <CreateScreen />
    </MemoryRouter>,
  )
  await screen.findByText('Sócrates')
  return user
}

const row = (name) => screen.getByText(name).closest('.t-prow')
const selectedNames = () =>
  [...document.querySelectorAll('.t-prow.is-sel .t-prow-name')].map((n) => n.textContent)

describe('CreateScreen · modo reflexion', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    api.getProfiles.mockResolvedValue(PROFILES)
    api.createChannel.mockResolvedValue({ id: 5, title: 'x', mode: 'reflexion' })
    api.addToRoster.mockResolvedValue({})
    api.getRoster.mockResolvedValue([])
    api.getChannelMessages.mockResolvedValue([])
  })

  it('ofrece la opción reflexion junto a debate y crítica', async () => {
    await setup()
    expect(screen.getByText('Debate')).toBeInTheDocument()
    expect(screen.getByText('Crítica')).toBeInTheDocument()
    expect(screen.getByText('Reflexión')).toBeInTheDocument()
  })

  it('oculta los facilitadores en reflexion', async () => {
    const user = await setup()
    expect(screen.getByText('RUIZ')).toBeInTheDocument()
    await user.click(screen.getByText('Reflexión'))
    expect(screen.queryByText('RUIZ')).not.toBeInTheDocument()
  })

  it('solo permite un tertuliano: elegir otro reemplaza al anterior', async () => {
    const user = await setup()
    await user.click(screen.getByText('Reflexión'))
    await user.click(row('Sócrates'))
    await user.click(row('Platón'))
    expect(selectedNames()).toEqual(['Platón'])
  })

  it('al pasar de debate (3 elegidos) a reflexion se queda con el primero elegido', async () => {
    const user = await setup()
    await user.click(row('Platón'))
    await user.click(row('Sócrates'))
    await user.click(row('Tío Gilito'))
    expect(selectedNames()).toHaveLength(3)
    await user.click(screen.getByText('Reflexión'))
    expect(selectedNames()).toEqual(['Platón'])
  })

  it('al pasar a reflexion descarta el facilitador aunque fuera el primero elegido', async () => {
    const user = await setup()
    await user.click(row('RUIZ'))
    await user.click(row('Sócrates'))
    await user.click(screen.getByText('Reflexión'))
    expect(selectedNames()).toEqual(['Sócrates'])
  })

  it('crea el canal con mode reflexion y un único perfil en el roster', async () => {
    const user = await setup()
    await user.click(screen.getByText('Reflexión'))
    await user.click(row('Sócrates'))
    await user.click(screen.getByRole('button', { name: /abrir canal/i }))
    await waitFor(() => expect(api.createChannel).toHaveBeenCalled())
    expect(api.createChannel.mock.calls[0][0].mode).toBe('reflexion')
    expect(api.addToRoster).toHaveBeenCalledTimes(1)
  })

  it('debate sigue permitiendo hasta 3 perfiles y facilitadores', async () => {
    const user = await setup()
    await user.click(row('Sócrates'))
    await user.click(row('RUIZ'))
    await user.click(row('Platón'))
    expect(selectedNames()).toEqual(['Sócrates', 'Platón', 'RUIZ'])
  })
})
