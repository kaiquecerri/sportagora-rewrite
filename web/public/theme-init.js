// Aplica o tema antes de pintar a página (evita o "flash" branco no modo escuro).
// Fica em arquivo próprio para a Content-Security-Policy poder proibir scripts inline.
try {
  var t = localStorage.getItem('sportagora.theme')
  if (t === 'dark' || (t !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark')
  }
} catch (e) {}
