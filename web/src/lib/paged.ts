import { computed, ref, watch, type Ref } from 'vue'

/** Pagina uma lista que já está na memória. Volta para a página 1 quando a lista muda de tamanho. */
export function usePaged<T>(items: Ref<T[]>, size: number) {
  const offset = ref(0)
  const visible = computed(() => items.value.slice(offset.value, offset.value + size))
  watch(
    () => items.value.length,
    () => {
      if (offset.value >= items.value.length) offset.value = 0
    },
  )
  return { offset, visible, size, total: computed(() => items.value.length), go: (next: number) => (offset.value = next) }
}
