import { describe, expect, it } from 'vitest'
import { describeValidation } from '@/lib/messages'

describe('describeValidation', () => {
  it('usa o nome do campo na tela, não o da API', () => {
    expect(
      describeValidation([
        { loc: ['body', 'starts_at'], msg: 'Value error, A data de início deve estar no futuro', type: 'value_error' },
      ]),
    ).toBe('Início: A data de início deve estar no futuro')
  })
  it('traduz os erros padrão do Pydantic', () => {
    expect(describeValidation([{ loc: ['body', 'title'], type: 'string_too_short', ctx: { min_length: 3 }, msg: 'x' }])).toBe(
      'Título: use pelo menos 3 caracteres',
    )
    expect(describeValidation([{ loc: ['body', 'address', 'street'], type: 'missing', msg: 'Field required' }])).toBe(
      'Rua: campo obrigatório',
    )
    expect(describeValidation([{ loc: ['body', 'address', 'street'], type: 'string_too_short', ctx: { min_length: 1 }, msg: '' }])).toBe(
      'Rua: não pode ficar vazio',
    )
    expect(describeValidation([{ loc: ['body', 'email'], type: 'value_error', msg: 'value is not a valid email address: x' }])).toContain('E-mail')
    expect(describeValidation([{ loc: ['body', 'quantity'], type: 'greater_than_equal', ctx: { ge: 1 }, msg: '' }])).toBe(
      'Quantidade: deve ser no mínimo 1',
    )
  })
  it('junta vários erros', () => {
    const msg = describeValidation([
      { loc: ['body', 'title'], type: 'missing', msg: '' },
      { loc: ['body', 'sport_id'], type: 'missing', msg: '' },
    ])
    expect(msg).toBe('Título: campo obrigatório; Esporte: campo obrigatório')
  })
})
