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

// Link: pede o endereço num campo da própria interface (sem prompt do navegador).
// A seleção é guardada porque clicar no campo tira o foco do texto.
const linkOpen = ref(false)
const linkUrl = ref('')
const linkError = ref('')
let savedRange: Range | null = null

function openLink() {
  const sel = window.getSelection()
  savedRange = sel && sel.rangeCount && editor.value?.contains(sel.anchorNode) ? sel.getRangeAt(0).cloneRange() : null
  linkUrl.value = ''
  linkError.value = savedRange && !savedRange.collapsed ? '' : 'Selecione o texto que vai virar link.'
  linkOpen.value = true
}

function applyLink() {
  const url = linkUrl.value.trim()
  if (!savedRange || savedRange.collapsed) {
    linkError.value = 'Selecione o texto que vai virar link.'
    return
  }
  if (!/^(https?:\/\/|mailto:)\S+$/i.test(url)) {
    linkError.value = 'Use um endereço que comece com https://, http:// ou mailto:'
    return
  }
  editor.value?.focus()
  const sel = window.getSelection()
  sel?.removeAllRanges()
  sel?.addRange(savedRange)
  document.execCommand('createLink', false, url)
  sync()
  linkOpen.value = false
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
  'rounded-lg px-2.5 py-1 text-sm font-semibold text-ink-soft hover:bg-brand-soft focus-visible:outline focus-visible:outline-2 focus-visible:outline-brand-500'
</script>

<template>
  <div class="overflow-hidden rounded-xl border-2 border-line bg-surface focus-within:border-brand-500">
    <div class="flex flex-wrap items-center gap-1 border-b border-line bg-sunken p-1.5" role="toolbar" aria-label="Formatação do texto">
      <button type="button" :class="btn" title="Negrito" aria-label="Negrito" @mousedown.prevent @click="run('bold')"><b>B</b></button>
      <button type="button" :class="btn" title="Itálico" aria-label="Itálico" @mousedown.prevent @click="run('italic')"><i>I</i></button>
      <button type="button" :class="btn" title="Sublinhado" aria-label="Sublinhado" @mousedown.prevent @click="run('underline')"><u>U</u></button>
      <select
        class="rounded-lg border border-line bg-surface px-2 py-1 text-sm"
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
      <button type="button" :class="btn" title="Link" aria-label="Inserir link" @mousedown.prevent @click="openLink">Link</button>
      <button type="button" :class="btn" title="Limpar formatação" aria-label="Limpar formatação" @mousedown.prevent @click="run('removeFormat')">Limpar</button>
    </div>
    <form v-if="linkOpen" class="flex flex-wrap items-center gap-2 border-b border-line bg-sunken p-2" @submit.prevent="applyLink">
      <input v-model="linkUrl" class="input max-w-sm flex-1" type="text" placeholder="https://exemplo.com" aria-label="Endereço do link" autofocus />
      <button class="btn-primary">Aplicar</button>
      <button type="button" class="btn-secondary" @click="linkOpen = false">Cancelar</button>
      <p v-if="linkError" role="alert" class="w-full text-sm text-danger">{{ linkError }}</p>
    </form>
    <div
      :id="id"
      ref="editor"
      class="rich-editor rich-content min-h-40 px-3 py-2 text-sm outline-none"
      contenteditable="true"
      role="textbox"
      aria-label="Editor de texto"
      aria-multiline="true"
      :data-placeholder="placeholder"
      @input="sync"
      @paste="onPaste"
    />
  </div>
</template>
