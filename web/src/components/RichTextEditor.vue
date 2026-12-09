<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'

const model = defineModel<string>({ required: true })
defineProps<{ id?: string; placeholder?: string }>()

const editor = ref<HTMLDivElement | null>(null)

// O editor usa document.execCommand: é antigo, mas é o que todos os navegadores entendem
// para negrito/itálico/tamanho sem biblioteca. O servidor sanitiza o resultado de qualquer forma.
function run(command: string, value?: string) {
  editor.value?.focus()
  document.execCommand(command, false, value)
  sync()
}

function sync() {
  const html = editor.value?.innerHTML ?? ''
  model.value = html === '<br>' ? '' : html
}

function addLink() {
  const url = window.prompt('Endereço do link (https://...)')
  if (url && /^(https?:\/\/|mailto:)/i.test(url.trim())) run('createLink', url.trim())
}

function onSize(e: Event) {
  const select = e.target as HTMLSelectElement
  if (select.value) run('fontSize', select.value)
  select.value = ''
}

// Cola sempre como texto puro: evita trazer estilos e HTML de outros sites.
function onPaste(e: ClipboardEvent) {
  e.preventDefault()
  const text = e.clipboardData?.getData('text/plain') ?? ''
  document.execCommand('insertText', false, text)
}

onMounted(() => {
  if (editor.value) editor.value.innerHTML = model.value
})
// Mudança vinda de fora (ex.: carregar dados); não mexe enquanto o usuário digita.
watch(model, (value) => {
  if (editor.value && editor.value.innerHTML !== value && document.activeElement !== editor.value) {
    editor.value.innerHTML = value
  }
})

const btn =
  'rounded-lg px-2.5 py-1 text-sm font-semibold text-slate-700 hover:bg-brand-100 focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-500'
</script>

<template>
  <div class="overflow-hidden rounded-xl border-2 border-slate-200 bg-white focus-within:border-brand-500">
    <div class="flex flex-wrap items-center gap-1 border-b border-slate-200 bg-slate-50 p-1.5" role="toolbar" aria-label="Formatação do texto">
      <button type="button" :class="btn" title="Negrito" aria-label="Negrito" @mousedown.prevent @click="run('bold')"><b>B</b></button>
      <button type="button" :class="btn" title="Itálico" aria-label="Itálico" @mousedown.prevent @click="run('italic')"><i>I</i></button>
      <button type="button" :class="btn" title="Sublinhado" aria-label="Sublinhado" @mousedown.prevent @click="run('underline')"><u>U</u></button>
      <select
        class="rounded-lg border border-slate-200 bg-white px-2 py-1 text-sm"
        aria-label="Tamanho da fonte"
        @mousedown.stop
        @change="onSize"
      >
        <option value="">Tamanho</option>
        <option value="1">Muito pequeno</option>
        <option value="2">Pequeno</option>
        <option value="3">Normal</option>
        <option value="5">Grande</option>
        <option value="6">Muito grande</option>
      </select>
      <button type="button" :class="btn" title="Título" aria-label="Título" @mousedown.prevent @click="run('formatBlock', 'h2')">T</button>
      <button type="button" :class="btn" title="Lista" aria-label="Lista com marcadores" @mousedown.prevent @click="run('insertUnorderedList')">• Lista</button>
      <button type="button" :class="btn" title="Lista numerada" aria-label="Lista numerada" @mousedown.prevent @click="run('insertOrderedList')">1. Lista</button>
      <button type="button" :class="btn" title="Link" aria-label="Inserir link" @mousedown.prevent @click="addLink">Link</button>
      <button type="button" :class="btn" title="Limpar formatação" aria-label="Limpar formatação" @mousedown.prevent @click="run('removeFormat')">Limpar</button>
    </div>
    <div
      :id="id"
      ref="editor"
      class="rich-editor rich-content min-h-40 px-3 py-2 text-sm outline-none"
      contenteditable="true"
      role="textbox"
      aria-multiline="true"
      :data-placeholder="placeholder"
      @input="sync"
      @paste="onPaste"
    />
  </div>
</template>
