// Traduz os erros de validação do FastAPI (422) para mensagens que o usuário entende.

const FIELD_LABELS: Record<string, string> = {
  title: 'Título',
  description: 'Descrição',
  sport_id: 'Esporte',
  starts_at: 'Início',
  ends_at: 'Fim',
  'address.uf': 'UF',
  'address.city': 'Cidade',
  'address.street': 'Rua',
  'address.cep': 'CEP',
  'address.house_number': 'Número',
  'address.district': 'Bairro',
  name: 'Nome',
  email: 'E-mail',
  password: 'Senha',
  current_password: 'Senha atual',
  new_password: 'Nova senha',
  birth_date: 'Data de nascimento',
  value: 'Valor',
  quantity: 'Quantidade',
}

export interface ValidationItem {
  loc?: (string | number)[]
  msg?: string
  type?: string
  ctx?: Record<string, unknown>
}

export function fieldLabel(path: string): string {
  return FIELD_LABELS[path] ?? path
}

function capitalize(text: string): string {
  return text.charAt(0).toUpperCase() + text.slice(1)
}

/** Mensagem em português para um item de erro de validação. */
export function describeIssue(item: ValidationItem): string {
  const ctx = item.ctx ?? {}
  switch (item.type) {
    case 'missing':
      return 'campo obrigatório'
    case 'string_too_short':
      return ctx.min_length === 1 ? 'não pode ficar vazio' : `use pelo menos ${String(ctx.min_length)} caracteres`
    case 'string_too_long':
      return `use no máximo ${String(ctx.max_length)} caracteres`
    case 'string_pattern_mismatch':
      return 'formato inválido'
    case 'greater_than_equal':
      return `deve ser no mínimo ${String(ctx.ge)}`
    case 'less_than_equal':
      return `deve ser no máximo ${String(ctx.le)}`
    case 'greater_than':
      return `deve ser maior que ${String(ctx.gt)}`
    case 'value_error':
      // nossas próprias regras já vêm em português ("Value error, A data ... futuro")
      return capitalize((item.msg ?? '').replace(/^Value error, /, ''))
    default:
      break
  }
  const msg = (item.msg ?? '').replace(/^Value error, /, '')
  if (/valid email/i.test(msg)) return 'e-mail inválido'
  if (/valid (integer|number|decimal)/i.test(msg)) return 'número inválido'
  if (/valid datetime|valid date/i.test(msg)) return 'data inválida'
  return msg || 'valor inválido'
}

export function describeValidation(items: ValidationItem[]): string {
  return items
    .map((item) => {
      const path = (item.loc ?? []).slice(1).join('.')
      const issue = describeIssue(item)
      return path ? `${fieldLabel(path)}: ${issue}` : capitalize(issue)
    })
    .join('; ')
}
