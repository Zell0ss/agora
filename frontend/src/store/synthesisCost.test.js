// Prueba fase 1, H2 (D21): el done de la síntesis actualiza el total del canal en el store.
import { describe, it, expect, beforeEach } from 'vitest'
import { dispatchSynthesisEvent, parseSSEChunk } from '../services/sse'
import { useThreadStore } from './useThreadStore'

const noop = () => {}

function handlers(overrides = {}) {
  return {
    onStart: noop,
    onToken: noop,
    onDone: noop,
    onComplete: (total) => useThreadStore.getState().setCost(total),
    onError: noop,
    ...overrides,
  }
}

describe('síntesis → total del canal', () => {
  beforeEach(() => useThreadStore.setState({ accumulatedCost: '0.10', error: null }))

  it('el done con total_cost_usd actualiza accumulatedCost', () => {
    let done = false
    parseSSEChunk(
      'data: {"type":"token","token":"x"}\n\ndata: {"type":"done","total_cost_usd":"0.127"}\n\n',
      '',
      (evt) => dispatchSynthesisEvent(evt, handlers({ onDone: () => { done = true } })),
    )
    expect(useThreadStore.getState().accumulatedCost).toBe('0.127')
    expect(done).toBe(true)
  })

  it('un done sin total (backend anterior) no toca el total', () => {
    dispatchSynthesisEvent({ type: 'done' }, handlers())
    expect(useThreadStore.getState().accumulatedCost).toBe('0.10')
  })
})
