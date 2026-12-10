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

## 4. Pagamentos (Mercado Pago)
1. Em mercadopago.com.br/developers crie uma aplicação (Checkout Pro).
2. **Teste:** use a credencial `TEST-...` em `MP_ACCESS_TOKEN` e as *contas de teste* (vendedor e
   comprador) do painel. Nenhum dinheiro real é movido.
3. **Produção:** troque pela credencial `APP_USR-...`. Defina `PUBLIC_API_URL` com a URL pública
   HTTPS da API (o Mercado Pago avisa os pagamentos em `/payments/webhook?token=...`).
4. Gere o segredo do webhook: `openssl rand -hex 32` → `PAYMENT_WEBHOOK_TOKEN`.
5. **Nunca** suba com `PAYMENT_PROVIDER=fake`: ele aprova pagamentos de mentira (o compose de
   produção já se recusa a iniciar sem a variável definida).
6. O dinheiro dos ingressos cai na conta Mercado Pago da plataforma; o repasse aos organizadores é
   manual por enquanto (ver "O que falta" no README).

## 5. Rotina de atualização
`git push` na `main` → CI (lint, testes com cobertura ≥ 95 %, front, build Docker) → deploy.
As migrations rodam sozinhas na subida do container.
