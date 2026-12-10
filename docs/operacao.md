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

## 5. Rotina de atualização
`git push` na `main` → CI (lint, testes com cobertura ≥ 95 %, front, build Docker) → deploy.
As migrations rodam sozinhas na subida do container.
