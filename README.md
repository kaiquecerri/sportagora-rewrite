# 🏅 Sport Agora

**Plataforma para encontrar, organizar e se inscrever em eventos esportivos.**
Futebol, vôlei, corrida, basquete e mais: busque eventos perto de você, reserve ingresso (grátis ou pago), entre na portaria com QR code e organize os seus próprios eventos.

> Projeto de portfólio, reescrita completa de um sistema antigo. Backend em FastAPI + PostgreSQL, front em Vue 3 + Tailwind, deploy com Docker + Caddy (HTTPS automático) na AWS.

---

## Sumário
1. [O que o site faz](#o-que-o-site-faz)
2. [Stack e arquitetura](#stack-e-arquitetura)
3. [Rodando localmente](#rodando-localmente)
4. [Variáveis de ambiente](#variáveis-de-ambiente)
5. [Funcionalidades em detalhe](#funcionalidades-em-detalhe)
6. [Pagamentos](#pagamentos)
7. [Segurança e LGPD](#segurança-e-lgpd)
8. [Testes e qualidade](#testes-e-qualidade)
9. [Deploy e operação](#deploy-e-operação)
10. [Estrutura de pastas](#estrutura-de-pastas)
11. [O que foi verificado e o que não foi](#o-que-foi-verificado-e-o-que-não-foi)
12. [Roadmap](#roadmap)

---

## O que o site faz

| Para quem | O que pode fazer |
|---|---|
| **Visitante** | Ver e filtrar eventos (esporte, cidade, UF, nome), abrir a página do evento, ver o mapa **Pratique**, ler Termos e Privacidade |
| **Participante** | Criar conta (com aceite dos termos), confirmar e-mail, reservar ingresso, pagar, ver o **QR code** do ingresso, pedir estorno, receber notificações, denunciar evento, baixar ou apagar os próprios dados |
| **Organizador** | Criar/editar eventos com banner, definir ingressos, ver inscritos, fazer **check-in** na portaria (QR ou código), estornar inscrições, escolher um **plano** |
| **Admin** | Painel com métricas, usuários, eventos, esportes, **denúncias** e **locais** sugeridos para aprovar |

## Stack e arquitetura

```
 navegador ──HTTPS──► Caddy ──┬─► /             front estático (Vue, SPA)
                              ├─► /api/*        FastAPI  ──► PostgreSQL
                              ├─► /uploads/*    volume de imagens
                              └─► /sitemap.xml  API (dinâmico)
```

- **API**: FastAPI, SQLAlchemy 2, Alembic (migrations), Pydantic v2, JWT + argon2, httpx.
- **Banco**: PostgreSQL (limites de tentativas, fila de e-mails e bloqueios de linha também usam o banco, sem Redis).
- **Front**: Vue 3 + TypeScript, Pinia, Vue Router, Tailwind 4 (tokens semânticos, modo claro/escuro), Leaflet, `qrcode`.
- **Infra**: Docker Compose, Caddy (HTTPS Let's Encrypt, CSP, HSTS), GitHub Actions (CI + deploy), backup diário para S3.
- **Camadas da API**: `routes` (HTTP) → `services` (regras de negócio, sem HTTP) → `models`. Serviços fazem `flush`; as rotas fazem `commit`.

## Rodando localmente

Requisitos: Docker, Python 3.12+, Node 20+.

```powershell
# 1) Banco + API + Mailpit (e-mails de teste em http://localhost:8025)
docker compose up -d

# 2) Front (http://localhost:5173, proxy /api -> API)
cd web
npm install
npm run dev
```

Popular com dados de exemplo: `docker compose exec api python -m scripts.seed_load --n=200`.

Eventos de demonstração (passados e futuros, com foto de capa e aviso de "evento de teste"): `docker compose exec api python -m scripts.seed_demo` (`--reset` recria, `--clean` remove). Créditos das fotos em `api/scripts/demo_photos/CREDITS.md`.
Os e-mails (confirmação, recuperação de senha, notificações) aparecem no Mailpit.

## Variáveis de ambiente

Modelo completo e comentado em [`deploy/.env.example`](deploy/.env.example).

| Variável | Para quê |
|---|---|
| `SECRET_KEY` | assina os tokens JWT (gere com `openssl rand -hex 32`) |
| `DOMAIN` | domínio público (Caddy emite o HTTPS) |
| `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_NAME` | conta de admin criada na subida |
| `SMTP_*`, `MAIL_FROM` | envio de e-mails |
| `PAYMENT_PROVIDER` | `fake` (testes) ou `mercadopago` |
| `MP_ACCESS_TOKEN` | credencial do Mercado Pago (`TEST-...` ou `APP_USR-...`) |
| `PAYMENT_WEBHOOK_TOKEN` | segredo no fim da URL do webhook (cadastrada no painel do Mercado Pago) |
| `SENTRY_DSN` | (opcional) monitoramento de erros |
| `BACKUP_BUCKET` | bucket S3 dos backups |

## Funcionalidades em detalhe

### Eventos e ingressos
- Criação/edição com banner, esporte, datas, endereço (busca por CEP via ViaCEP) e vários tipos de ingresso.
- Reserva com **controle de estoque** (bloqueio de linha no banco: sem vender mais do que existe) e **uma inscrição por pessoa por evento**.
- Botões **Compartilhar** e **Adicionar ao calendário** (`.ics`).

### Ingresso com QR code e portaria
- Cada inscrição paga tem um código secreto de 32 caracteres, exibido como QR code no ingresso.
- Tela de **Portaria** (`/events/:id/check-in`): escaneia pela câmera (quando o navegador suporta `BarcodeDetector`) ou digita o código; mostra a lista de inscritos e marca presença. Ingresso usado duas vezes ou não pago é recusado.

### Favoritos, avaliações, cupons, eventos recorrentes e painel
- **Favoritos:** ☆ na página do evento e lista em *Favoritos* (menu da conta).
- **Avaliações:** quem fez check-in, depois que o evento termina, dá de 1 a 5 estrelas e comenta; a média aparece no evento.
- **Cupons:** o organizador cria códigos de desconto (%) por evento, com limite de usos e validade; o participante aplica em *Meus ingressos* antes de pagar. Cupom de 100 % confirma sem passar pelo Mercado Pago.
- **Repetir evento:** cria cópias semanais, quinzenais ou mensais (até 12) com os mesmos ingressos, respeitando o limite do plano.
- **Painel do organizador:** inscrições, presenças, fila e receita por evento, e gráfico dos últimos 14 dias.
- **Repasses:** o organizador cadastra a chave Pix e acompanha o saldo por evento; o admin vê o que está a pagar (já sem estornos, com comissão e prazo), paga por Pix e registra o repasse.
- **App instalável (PWA):** no celular, "Adicionar à tela inicial" abre o site em tela cheia, com ícone e atalhos (Pratique, Meus ingressos). Não há modo offline.
- **Testes ponta a ponta:** Playwright (`npm run e2e` em `web/`), também no CI.

### Lista de espera
Quando um ingresso esgota, a pessoa entra na fila (`Entrar na lista de espera`, na página do evento) e vê a posição em *Meus ingressos*. Ao abrir uma vaga (cancelamento, estorno, reserva não paga que venceu, conta apagada ou organizador que aumentou a quantidade), o **primeiro da fila recebe a vaga automaticamente** e é avisado no site e por e-mail: grátis já fica inscrito; pago ganha uma reserva de 30 minutos para pagar (se não pagar, a vaga passa ao próximo). Ao conseguir a vaga, a pessoa sai das outras filas do mesmo evento.

### Planos para organizadores
Grátis (3 eventos ativos), Organizador R$ 19,90 (20) e Pro R$ 49,90 (ilimitado), 30 dias, compra avulsa pelo mesmo checkout. O limite é aplicado na criação do evento. Admins não têm limite.

### Notificações
Sino no cabeçalho + página `/notificacoes`, e **e-mail** por fila (outbox) enviada em segundo plano: inscrição confirmada, pagamento aprovado, plano ativado, estorno, mudança de horário/local, evento cancelado, **lembrete 24 h antes** do evento.

### Denúncias e moderação
Qualquer usuário denuncia um evento; o admin vê a fila em `/admin/reports` e arquiva ou remove o evento (organizador e inscritos são avisados).

### Pratique (mapa)
Mapa com Leaflet + OpenStreetMap de quadras, parques e pistas, com filtro por esporte, "perto de mim" (geolocalização) e **sugestão de local** clicando no mapa. Sugestões entram como pendentes e o admin aprova em `/admin/places`.

### Conta e LGPD
Cadastro com aceite dos Termos, confirmação de e-mail, recuperação de senha, perfil com foto, **exportar meus dados (JSON)** e **apagar minha conta** (anonimização, pede a senha). Páginas `/termos` e `/privacidade`.

### Painel admin
Métricas, usuários (criar, editar, desativar, apagar), eventos, esportes, denúncias e locais.

### SEO e acessibilidade
Título e descrição, Open Graph e Twitter Card (com imagem de compartilhamento), dados estruturados JSON-LD, `robots.txt`, `sitemap.xml` dinâmico (um endereço por evento), canonical, conteúdo estático com `h1`/`h2` para rastreadores, 404 com status real, tema claro/escuro (no menu da conta), navegação por teclado.

## Pagamentos

A integração fica atrás de uma interface (`services/payment_providers.py`):

- **`fake`** (padrão em desenvolvimento): uma página de checkout de mentira (`/pay/fake/:id`). Não custa nada e funciona nos testes.
- **`mercadopago`**: Checkout Pro via **Orders API** (`POST /v1/orders`; página hospedada, o cartão nunca passa pelo nosso servidor). Funciona com **credenciais de teste grátis** (`TEST-...`) e contas de teste do painel de desenvolvedores, e com as de produção (`APP_USR-...`) sem mudar o código.

Regras importantes:
- A **confirmação sempre consulta o provedor** (o corpo do webhook não é confiável); referência e valor são conferidos.
- Reserva fica "segurada" por 30 min; vencida, libera o estoque. Se o pagamento aprovar depois de vencer, é **estornado automaticamente**.
- **Estorno**: o organizador/admin a qualquer momento; o participante até 24 h antes do evento. O provedor é chamado primeiro: se falhar, nada muda no sistema.
- Fora do escopo por enquanto: repasse automático do dinheiro ao organizador (split).

Configuração passo a passo: [`docs/operacao.md`](docs/operacao.md).

## Segurança e LGPD

- **Sessão em cookies httpOnly** (o JavaScript nunca vê o token, nada no `localStorage`): access token de 15 min + **refresh token** de 30 dias com **rotação** e detecção de reuso (token já usado derruba a sessão inteira), `SameSite=Lax`, `Secure` em https e proteção **CSRF** por cabeçalho `X-CSRF-Token`. Trocar a senha derruba as outras sessões. Endpoints: `POST /auth/token`, `/auth/refresh`, `/auth/logout`. Clientes de API ainda podem usar `Authorization: Bearer`.
- Senhas com argon2; limite de tentativas no login e cadastro (no Postgres).
- Caddy com **CSP restritiva**, HSTS, `X-Frame-Options: DENY`, `nosniff`, Referrer-Policy, Permissions-Policy.
- Upload de imagens validado (tipo, tamanho, reprocessamento).
- Dados pessoais mínimos; exportação e exclusão pelo próprio titular; o Sentry (opcional) não envia e-mail/IP.
- Webhook protegido por token; ações de dinheiro só de quem tem permissão.

## Testes e qualidade

```powershell
cd api;  ..\.venv\Scripts\python.exe -m pytest --cov=app --cov-fail-under=95   # ~504 testes, cobertura ~97%
cd web;  npm run typecheck; npm test; npm run build                              # 44 testes
```
O **CI** (`.github/workflows/ci.yml`) roda: ruff, pytest com cobertura mínima de 95%, typecheck/testes/build do front e build das imagens Docker.

## Deploy e operação

- Guia de AWS (EC2 + Caddy + backups): [`docs/deploy-aws.md`](docs/deploy-aws.md).
- Operação (backups testados, monitoramento, e-mail/domínio, pagamentos): [`docs/operacao.md`](docs/operacao.md).
- `docker-compose.prod.yml` se recusa a subir sem as variáveis obrigatórias (inclusive de pagamento).
- Health checks: `/health` (vivo) e `/health/ready` (confere o banco; use no monitor de disponibilidade).
- As migrations rodam sozinhas na subida da API.
- Para trocar o endereço público no SEO: `SITE_URL=https://seudominio.com.br npm run build` e ajuste `FRONTEND_URL` da API e o `Sitemap:` em `web/public/robots.txt`.

## Estrutura de pastas

```
api/      FastAPI (app/api/routes, app/services, app/models, app/schemas, alembic, tests, scripts)
web/      Vue 3 (src/views, src/components, src/stores, src/api, public)
deploy/   Caddyfile, bootstrap, backup.sh, restore-test.sh, .env.example
docs/     guias de deploy e operação
.github/  workflows de CI e deploy
```

## O que foi verificado e o que não foi

**Verificado** com testes automatizados (API e front), build e execução local. **Não verificado contra serviços reais**: checkout/webhook/estorno do Mercado Pago (testado só com transporte simulado e o provedor fake), envio de e-mail real (testado com Mailpit), leitura de QR pela câmera em celular e o fluxo completo de planos em produção. Teste com as credenciais `TEST-...` antes de usar valores reais.

## Roadmap

Repasse automático via Mercado Pago Marketplace (hoje é Pix manual com controle no site: `docs/operacao.md` §8), renovação automática de planos, modo offline do PWA e domínio próprio com SPF/DKIM (pendência de DNS, passo a passo em `docs/operacao.md` §6). Já entregues: lista de espera, favoritos, avaliações, cupons, eventos recorrentes, painel do organizador, páginas de evento pré-renderizadas para robôs e testes e2e no CI.
