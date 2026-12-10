import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { setUnauthorizedHandler } from './api/client'
import { router } from './router'
import { useAuthStore } from './stores/auth'
import './style.css'

// versões antigas guardavam o token aqui; a sessão agora vive em cookies httpOnly
localStorage.removeItem('sportagora.token')

const app = createApp(App)
app.use(createPinia())

const auth = useAuthStore()
// Token expirado ou revogado: volta para o login.
setUnauthorizedHandler(() => {
  auth.logout()
  void router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
})

// Restaura a sessão antes do primeiro render, para os guards já saberem quem é o usuário.
await auth.init()
app.use(router)
app.mount('#app')
