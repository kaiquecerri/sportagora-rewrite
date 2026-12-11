import { tt } from '@/lib/i18n'
import { reactive } from 'vue'

export interface ConfirmOptions {
  title: string
  message: string
  confirmText?: string
  cancelText?: string
  /** Ação destrutiva: botão de confirmar em vermelho forte. */
  danger?: boolean
}

interface State extends ConfirmOptions {
  open: boolean
  resolve: ((value: boolean) => void) | null
}

/** Estado do diálogo de confirmação (um só, renderizado por <ConfirmDialog /> no App). */
export const confirmState = reactive<State>({
  open: false,
  title: '',
  message: '',
  resolve: null,
})

/**
 * Substitui o window.confirm do navegador, que não tem a cara do site.
 * `if (!(await confirmDialog({...}))) return`
 */
export function confirmDialog(options: ConfirmOptions): Promise<boolean> {
  // se já houver um aberto, ele é cancelado antes de abrir o novo
  confirmState.resolve?.(false)
  return new Promise<boolean>((resolve) => {
    Object.assign(confirmState, { confirmText: tt('Confirmar'), cancelText: tt('Cancelar'), danger: false }, options, {
      open: true,
      resolve,
    })
  })
}

export function answerConfirm(value: boolean): void {
  const resolve = confirmState.resolve
  confirmState.open = false
  confirmState.resolve = null
  resolve?.(value)
}
