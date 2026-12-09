<script setup lang="ts">
import { nextTick, ref, watch } from 'vue'
import { answerConfirm, confirmState } from '@/lib/confirm'

const cancelBtn = ref<HTMLButtonElement | null>(null)
const confirmBtn = ref<HTMLButtonElement | null>(null)
let previouslyFocused: HTMLElement | null = null

watch(
  () => confirmState.open,
  async (open) => {
    if (open) {
      previouslyFocused = document.activeElement as HTMLElement | null
      await nextTick()
      cancelBtn.value?.focus() // o botão seguro recebe o foco: Enter sem querer não destrói nada
    } else {
      previouslyFocused?.focus()
    }
  },
)

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    e.stopPropagation()
    answerConfirm(false)
  } else if (e.key === 'Tab') {
    // mantém o foco dentro do diálogo
    const first = cancelBtn.value
    const last = confirmBtn.value
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault()
      last?.focus()
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault()
      first?.focus()
    }
  }
}
</script>

<template>
  <Teleport to="body">
    <div
      v-if="confirmState.open"
      class="fixed inset-0 z-[60] grid place-items-center bg-black/60 p-4"
      @keydown="onKey"
      @click.self="answerConfirm(false)"
    >
      <div
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="confirm-title"
        aria-describedby="confirm-message"
        class="w-full max-w-md rounded-2xl bg-surface p-6 shadow-2xl"
      >
        <h2 id="confirm-title" class="text-lg font-bold text-heading">{{ confirmState.title }}</h2>
        <p id="confirm-message" class="mt-2 text-sm text-ink-soft">{{ confirmState.message }}</p>
        <div class="mt-6 flex justify-end gap-2">
          <button ref="cancelBtn" type="button" class="btn-secondary" @click="answerConfirm(false)">
            {{ confirmState.cancelText }}
          </button>
          <button
            ref="confirmBtn"
            type="button"
            :class="confirmState.danger ? 'btn bg-red-700 text-white hover:bg-red-800' : 'btn-primary'"
            @click="answerConfirm(true)"
          >
            {{ confirmState.confirmText }}
          </button>
        </div>
      </div>
    </div>
  </Teleport>
</template>
