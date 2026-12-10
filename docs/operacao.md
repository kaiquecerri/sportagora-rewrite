# Operação em produção

Checklist do que mantém o Sport Agora saudável depois do deploy.

## 1. Backups que funcionam de verdade
- `deploy/backup.sh` roda todo dia às 3h (cron) e envia banco + uploads para o S3.
- **Backup que nunca foi restaurado não vale.** `deploy/restore-test.sh` baixa o dump mais recente,
  restaura num banco temporário (`restore_check`), conta linhas das tabelas principais e apaga o banco.
  Rode **uma vez por mês** e depois de qualquer mudança grande de schema:
  ```bash
  /opt/sportagora/restore-test.sh
  ```
- Ative *versioning* e uma regra de expiração (ex.: 30 dias) no bucket.

## 2. Monitoramento
- **Disponibilidade:** monitore `https://SEU_DOMINIO/api/health/ready` (responde 503 se o banco cair)
  em um serviço grátis como UptimeRobot ou Better Stack, com alerta por e-mail.
- **Erros:** crie um projeto no Sentry (plano grátis, plataforma Python) e coloque o DSN em
  `SENTRY_DSN` no `.env` do servidor. Vazio = desligado. O envio não leva e-mail, IP nem cabeçalhos
  (`send_default_pii=False`).
- **Logs:** `docker compose logs -f api` (e-mails de console, falhas de envio e de notificações).

## 3. Domínio próprio e e-mail
- Aponte o domínio para o IP elástico da EC2; o Caddy emite o HTTPS sozinho.
- Para os e-mails não caírem no spam use um remetente do **seu domínio** (SES ou Gmail com domínio)
  e configure SPF, DKIM e DMARC no DNS. Detalhes em `docs/deploy-aws.md`.

## 4. Pagamentos (Mercado Pago, Checkout Pro via Orders API)
O site cria uma **order** (`POST /v1/orders`) para cada cobrança e leva o comprador ao `checkout_url`.
Estorno é `POST /v1/orders/{id}/refund` e a consulta é `GET /v1/orders/{id}`.

1. Em mercadopago.com.br/developers crie uma aplicação do tipo **Checkout Pro** (Orders).
2. **Teste (sem gastar):** não precisa de conta de teste. No painel da aplicação, em **Credenciais**, deixe o
   seletor em **Teste** e copie o **Access Token de teste** para `MP_ACCESS_TOKEN`. Pague numa **janela anônima, sem
   estar logado no Mercado Pago**, com um cartão de teste do painel (validade 11/30, CVV 123) e titular `APRO`
   (CPF 12345678909) para aprovar. Se o checkout pedir e-mail, use qualquer e-mail válido.
3. **Produção:** troque pelo Access Token de produção. Nenhum código muda.
4. Gere o segredo do webhook: `openssl rand -hex 32` e coloque em `PAYMENT_WEBHOOK_TOKEN`.
5. **Webhook:** na aplicação, menu **Webhooks > Configurar notificações**, escolha **Teste** (e depois **Produção**),
   cadastre a URL `https://SEU_DOMINIO/api/payments/webhook?token=SEU_SEGREDO` e marque o evento **Order (Mercado Pago)**.
   O site nunca confia no corpo do aviso: ele só serve para saber qual order consultar.
6. **Nunca** suba com `PAYMENT_PROVIDER=fake`: ele aprova pagamentos de mentira (o compose de
   produção já se recusa a iniciar sem a variável definida).
7. O dinheiro dos ingressos cai na conta Mercado Pago da plataforma; o repasse aos organizadores é
   manual por enquanto (ver "Roadmap" no README).

## 4b. Rotina em segundo plano e e-mails
A cada minuto a API libera reservas vencidas, manda lembretes (evento e plano vencendo) e envia os e-mails da caixa de saída.
E-mail que falha é tentado de novo depois de 1, 5, 15 min, 1 h e 3 h; na 6ª falha desiste e escreve `E-mail desistido` no log.
`/health/ready` mostra `"worker": "ok"`; se a rotina parar por mais de 5 minutos responde **503** com `"worker": "parado"`
(configure o monitor de disponibilidade para avisar nesse caso). E-mails de confirmação de conta e de redefinição de senha são
enviados na hora (sem fila): se o SMTP estiver fora, o usuário pode pedir o reenvio na tela de login.

## 5. Rotina de atualização
`git push` na `main` → CI (lint, testes com cobertura ≥ 95 %, front, build Docker) → deploy.
As migrations rodam sozinhas na subida do container.

## 6. E-mail de verdade com Amazon SES (passo a passo)
O site envia por SMTP (`MAIL_BACKEND=smtp`). O SES é barato (US$ 0,10 por mil e-mails) e entrega bem **se** o domínio estiver autenticado.

1. **Verifique o domínio** (SES > Identities > Create identity > Domain, na mesma região da EC2, ex.: `sa-east-1`).
   Marque **Easy DKIM**. O SES mostra 3 registros CNAME: crie-os no DNS do domínio.
2. **SPF:** registro TXT no domínio: `v=spf1 include:amazonses.com ~all` (se já houver SPF, acrescente só o `include:`).
3. **DMARC:** registro TXT em `_dmarc.SEU_DOMINIO`: `v=DMARC1; p=none; rua=mailto:voce@seu-dominio` (depois de 2 semanas sem
   problemas, suba para `p=quarantine`).
4. **Saia do sandbox:** SES > Account dashboard > *Request production access* (conta nova só envia para e-mails verificados até isso).
5. **Credenciais SMTP:** SES > SMTP settings > *Create SMTP credentials* (gera usuário e senha SMTP; não são as chaves da AWS).
6. No `.env` do servidor:
   ```
   MAIL_BACKEND=smtp
   MAIL_FROM=Sport Agora <nao-responda@SEU_DOMINIO>
   SMTP_HOST=email-smtp.sa-east-1.amazonaws.com
   SMTP_PORT=587
   SMTP_USER=...        # usuário SMTP do passo 5
   SMTP_PASSWORD=...    # senha SMTP do passo 5
   ```
7. `docker compose up -d` e teste: crie uma conta nova e confira se o e-mail de confirmação chega (veja também o cabeçalho
   do e-mail: `dkim=pass`, `spf=pass`, `dmarc=pass`). Acompanhe taxa de rejeição e reclamação no painel do SES (mantenha < 5 % / < 0,1 %).

## 7. Mercado Pago em produção: checklist
- [ ] `MP_ACCESS_TOKEN` é o de **produção** (painel > Credenciais > Produção) e `PAYMENT_PROVIDER=mercadopago`.
- [ ] Aplicação com as credenciais de produção **ativadas** (o MP pede dados do negócio na primeira vez).
- [ ] Webhook cadastrado no modo **Produção** com a URL `https://SEU_DOMINIO/api/payments/webhook?token=...` e evento *Order*.
- [ ] `FRONTEND_URL` com `https://` (as URLs de retorno e os cookies seguros dependem disso).
- [ ] Faça **uma compra real de baixo valor** (ex.: ingresso de R$ 1,00 criado por você) e confira: pedido aprovado no painel do MP,
      ingresso liberado em *Meus ingressos*, e-mail "Pagamento confirmado". Depois peça o estorno pelo próprio site e confira o reembolso.
- [ ] Cupons que deixam o valor entre R$ 0,01 e R$ 0,99 podem ser recusados pelo MP (valor mínimo): prefira cupons de 100 % ou que mantenham o valor ≥ R$ 1.
- [ ] Veja `docker compose logs api` logo após a primeira venda real para garantir que nenhum erro de provedor apareceu.

## 8. Repasse aos organizadores (Pix manual, com controle no site)
O dinheiro dos ingressos cai na conta Mercado Pago da plataforma e **você** paga o organizador por Pix. O site calcula e controla:
- **Organizador** (Painel do organizador > Repasses): cadastra a chave Pix e vê, por evento, arrecadado, comissão, já recebido, saldo e situação.
- **Administrador** (Admin > Repasses): vê o que está **A pagar** (evento terminou há `PAYOUT_HOLD_DAYS` dias ou mais), copia a chave Pix, faz o Pix no banco e **registra o repasse** (valor + comprovante). O organizador é avisado por notificação e e-mail.
- **Cálculo:** arrecadado = soma do que os participantes pagaram (já sem estornos e com cupons) − comissão da plataforma (`PLATFORM_FEE_PERCENT`) − taxa do Mercado Pago (`MP_FEE_PERCENT`) − repasses já registrados. Cada taxa é um percentual sobre o arrecadado e aparece separada para o organizador. O site recusa repasse acima do saldo ou antes do prazo.
- **Estorno depois do repasse:** o saldo fica **negativo** (situação *Acerto*): desconte do próximo repasse do mesmo organizador.
- **Taxa do Mercado Pago:** o site não a consulta no Mercado Pago; você informa o percentual em `MP_FEE_PERCENT` (confira a sua taxa real no painel: Pix e cartão diferem, então use uma média). Deixe 0 se a plataforma absorver a taxa.
- O site **não movimenta dinheiro**: registrar só anota que você já pagou.

Consulta SQL equivalente (conferência direta no banco):
   ```sql
   SELECT e.id, e.title, u.email AS organizador,
          COUNT(*) FILTER (WHERE r.paid_at IS NOT NULL AND r.price_paid > 0) AS pagas,
          COALESCE(SUM(r.price_paid) FILTER (WHERE r.paid_at IS NOT NULL), 0) AS bruto
   FROM events e
   JOIN users u ON u.id = e.user_id
   JOIN tickets t ON t.event_id = e.id
   LEFT JOIN registrations r ON r.ticket_id = t.id
   WHERE e.ends_at < now() - interval '7 days'
   GROUP BY e.id, u.email ORDER BY e.ends_at;
   ```
3. Pague por Pix e **registre** (planilha com evento, valor, data e comprovante). Estornos feitos depois do repasse precisam ser descontados do próximo.
4. Quando o volume justificar, o caminho é o **Mercado Pago Marketplace** (cada organizador conecta a própria conta por OAuth e o MP divide o pagamento na hora). Exige mudar a criação da order para usar o token do vendedor.

## 9. Testes ponta a ponta (Playwright)
- No CI o job **e2e** sobe Postgres + API real, roda `python -m scripts.seed_e2e` e executa `web/e2e/*.spec.ts` no Chromium.
- Local: com a API no ar (`docker compose up -d`), rode `cd api && python -m scripts.seed_e2e` (zera o estado dos eventos `[E2E]`) e depois `cd web && npm run e2e`.
- Falhou no CI? Baixe o artefato **playwright-report** (traces e capturas de tela).

## 10. SEO: páginas de evento para robôs
O app é renderizado no navegador; Google/WhatsApp/Facebook nem sempre executam JavaScript. Por isso o Caddy detecta o
User-Agent de robôs em `/events/<id>` e entrega o HTML pronto gerado pela API (`/seo/events/<id>`: título, descrição, Open Graph e
JSON-LD `SportsEvent`). Pessoas continuam recebendo o app normal. Para testar: `curl -A "facebookexternalhit/1.1" https://SEU_DOMINIO/events/1`.
Depois de atualizar o Caddyfile no servidor, rode `docker compose exec caddy caddy reload --config /etc/caddy/Caddyfile`.

## 11. Revisao de seguranca e capacidade (dez/2026)
Revisao manual do codigo (auth/JWT, rotacao de refresh token, CSRF, rate limit, upload de imagem,
sanitizacao de HTML, webhook de pagamento, permissoes/IDOR) e checagens nao destrutivas em
producao: nada de grave encontrado -- a base ja seguia boas praticas (ver `app/core/security.py`,
`app/api/deps.py`, `app/api/cookies.py`, `app/core/html.py`). `pip-audit` sem CVEs conhecidos nas
dependencias.

Teste de carga **local** (nunca em producao: a instancia e uma t3.micro pequena usada para
apresentacoes) revelou dois problemas reais de **capacidade/disponibilidade**, ja corrigidos:

1. **Consulta da home ficava mais lenta para sempre.** `GET /events` varria o historico inteiro
   de eventos, do mais antigo ao mais novo, pulando um por um os que ja tinham terminado, ate
   achar os 20 da pagina. Com ~100 mil eventos de teste, isso ja custava ~56 ms e 28 mil paginas
   lidas; o problema cresce para sempre conforme o catalogo cresce. Corrigido limitando a duracao
   de um evento a 30 dias (`max_duration`, migration `a7c1f49e6d82`) e usando esse teto para a
   consulta pular direto para a janela certa (`upcoming_floor()` em `app/services/events.py`):
   caiu para ~5 ms e 2 mil paginas, e deixa de piorar com o tempo.
2. **Sob pico de acessos, a API ficava travada por MINUTOS depois do pico passar.** Sem limite de
   concorrencia, o uvicorn empilhava pedidos sem fim; o pool de conexoes do banco (20 por worker)
   estourava e virava um erro 500 cru. Corrigido com `--limit-concurrency 30` (uvicorn, alinhado
   ao pool) -- acima disso a API responde 503 na hora -- e um handler que transforma o esgotamento
   do pool num 503 limpo (`app/main.py`), em vez de um 500 sem tratamento. Testado localmente com
   ate 600 usuarios simultaneos: zero erro 500, e o site volta ao normal (resposta em ~20 ms)
   assim que o pico passa, sem deixar rastro de pedidos acumulados.
