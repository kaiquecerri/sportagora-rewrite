# Deploy na AWS (EC2 + Docker Compose)

```
Internet ──443──> Caddy (HTTPS automático) ─┬─ /      → front Vue (arquivos estáticos)
                                            └─ /api/* → API (FastAPI) ──> Postgres (volume)
                       └─ tudo em 1 EC2 t3.micro, região sa-east-1 (São Paulo)
GitHub push na main ──> CI ──> Deploy: build da imagem + build do front → GHCR/SSH → docker compose up
Backup diário: pg_dump ──> S3 (cron + IAM Role, sem chaves no servidor)
```

Custo: no plano gratuito com créditos, tudo isso sai dos créditos. Depois deles, estimativa
de ~US$ 8 a 12 por mês (t3.micro + disco + IPv4 público). **O plano gratuito encerra a conta
após 6 meses ou ao acabar os créditos, a menos que você migre para o plano pago**: veja em
Billing o que vale para você e anote a data.

---

## 0. Segurança da conta (faça ANTES de criar recursos)
1. Ative **MFA** no usuário root (IAM > Security credentials).
2. Billing > **Budgets** > crie um orçamento mensal de US$ 5 com alerta por e-mail em 80%.
3. Crie um usuário IAM para o dia a dia e pare de usar o root.

## 1. Domínio gratuito (DuckDNS)
1. Entre em duckdns.org (login com GitHub), crie um subdomínio, ex.: `sportagora`.
   Seu endereço será `sportagora.duckdns.org` (anote: é o valor de `DOMAIN`).
2. O IP você preenche no passo 6.

## 2. Security Group (firewall)
EC2 > Security Groups > Create, região **sa-east-1**, nome `sportagora-sg`:

| Tipo | Porta | Origem | Motivo |
|---|---|---|---|
| HTTP | 80 | 0.0.0.0/0 | desafio do certificado (Let's Encrypt) |
| HTTPS | 443 | 0.0.0.0/0 | a API |
| SSH | 22 | 0.0.0.0/0 | o GitHub Actions faz o deploy por SSH |

SSH aberto só é aceitável porque o login é **somente por chave** (senha desativada por padrão
no Ubuntu da AWS) e o bootstrap instala o `fail2ban`. Melhoria futura: trocar SSH por SSM.
**Não abra a 5432**: o Postgres nunca fica exposto.

## 3. Par de chaves do deploy (na sua máquina)
```powershell
ssh-keygen -t ed25519 -f $HOME\.ssh\sportagora_deploy -C "sportagora-deploy"
```
Gera `sportagora_deploy` (privada, vai para o GitHub) e `sportagora_deploy.pub` (pública, vai para o servidor).

## 4. Bucket S3 de backup e IAM Role
1. S3 > Create bucket: nome único (ex. `sportagora-backups-<seu-nome>`), região sa-east-1,
   **Block all public access ligado**. Em Management, crie uma lifecycle rule: expirar objetos em 30 dias.
2. IAM > Policies > Create, aba JSON (troque o nome do bucket):
```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["s3:PutObject"],
    "Resource": "arn:aws:s3:::SEU-BUCKET/*"
  }]
}
```
   Nome: `sportagora-backup-put`.
3. IAM > Roles > Create role > serviço **EC2** > anexe a policy acima > nome `sportagora-ec2-role`.

## 5. Criar a EC2
EC2 > Launch instance, região **sa-east-1**:
- AMI: **Ubuntu Server 24.04 LTS** (x86_64).
- Tipo: **t3.micro** (o que o console marcar como "Free tier eligible").
- Key pair: crie um só para o seu acesso de emergência (baixe o `.pem`).
- Network: Security Group existente `sportagora-sg`.
- Storage: **20 GiB gp3**.
- Advanced details: **IAM instance profile** = `sportagora-ec2-role`; **Metadata version** = *V2 only*.

## 6. IP fixo e DNS
1. EC2 > Elastic IPs > Allocate > Associate com a instância. (IP público não é grátis: ~US$ 3,6/mês.)
2. No DuckDNS, cole esse IP no seu subdomínio e clique em *update*.
3. Teste: `nslookup sportagora.duckdns.org` deve devolver o IP.

## 7. Preparar o servidor
Pelo console da EC2 use *Connect > EC2 Instance Connect* (ou SSH com o `.pem`). Primeiro autorize a chave do deploy:
```bash
echo "COLE_AQUI_O_CONTEUDO_DO_sportagora_deploy.pub" >> ~/.ssh/authorized_keys
```
Depois, com o repositório já no GitHub, traga e rode o bootstrap:
```bash
curl -fsSL https://raw.githubusercontent.com/kaiquecerri/sportagora-rewrite/main/deploy/bootstrap.sh -o bootstrap.sh
bash bootstrap.sh        # saia e entre no SSH de novo ao terminar
```
(se o repositório for privado, copie o conteúdo do `deploy/bootstrap.sh` e cole num arquivo.)

Crie o `.env` do servidor:
```bash
cd /opt/sportagora
nano .env                # use deploy/.env.example como modelo; preencha todos os campos
chmod 600 .env
```
Gere os segredos assim: `openssl rand -hex 24` (senha do banco) e
`python3 -c "import secrets; print(secrets.token_urlsafe(48))"` (SECRET_KEY).

### E-mail (obrigatório)
O cadastro só é ativado depois que a pessoa abre o link enviado por e-mail, e a redefinição de
senha também usa e-mail. Sem SMTP configurado ninguém consegue criar conta. Opção barata: **Amazon SES**
(console SES > *Verified identities*: verifique o domínio ou o e-mail remetente; *SMTP settings* >
*Create SMTP credentials*) e preencha `MAIL_FROM`, `SMTP_HOST`, `SMTP_USER` e `SMTP_PASSWORD` no `.env`.
Contas novas do SES começam em modo *sandbox* (só envia para endereços verificados): peça a saída do
sandbox no próprio console antes de abrir o site ao público. Com `DOMAIN` num DuckDNS você não consegue
verificar o domínio no SES; verifique apenas o e-mail remetente (um Gmail seu serve para começar).

## 8. GitHub: segredos do deploy
Repo > Settings > Environments > **New environment** `production`
(opcional: *Required reviewers* = você, para aprovar cada deploy). Em Secrets do environment:

| Secret | Valor |
|---|---|
| `EC2_HOST` | o Elastic IP |
| `EC2_USER` | `ubuntu` |
| `EC2_SSH_KEY` | conteúdo do arquivo `sportagora_deploy` (privada) |
| `EC2_KNOWN_HOSTS` | saída de `ssh-keyscan -t ed25519 SEU_IP` (rode na sua máquina) |
| `DOMAIN` | `sportagora.duckdns.org` |

Repo > Settings > Actions > General > Workflow permissions: **Read and write** (para publicar a imagem no GHCR).

## 9. Primeiro deploy
Commit e push na `main`. O CI roda; se passar, o workflow **Deploy** constrói a imagem,
publica no GHCR, copia o compose, sobe os containers e testa `https://SEU_DOMINIO/health`.
Acompanhe em *Actions*. Na primeira vez o Caddy leva ~30 s para emitir o certificado.

Depois, teste (troque pelo seu domínio):
- `https://sportagora-cerri.duckdns.org/` → o site (front Vue)
- `https://sportagora-cerri.duckdns.org/api/health` → `{"status":"ok"}`
- `https://sportagora-cerri.duckdns.org/api/docs` → documentação interativa da API

## 10. Backup diário
No servidor:
```bash
crontab -e
# adicione:
0 3 * * * /opt/sportagora/backup.sh >> /opt/sportagora/backup.log 2>&1
```
Teste uma vez à mão: `/opt/sportagora/backup.sh` e confira o arquivo no bucket.
**Backup que nunca foi restaurado não é backup**: teste restaurar num banco local:
`gunzip -c arquivo.sql.gz | docker exec -i sportagora-db psql -U sportagora -d teste`.

## Operação do dia a dia
- **Logs:** `cd /opt/sportagora && docker compose logs -f api`
- **Rollback:** Actions > Deploy > Run workflow > `rollback_sha` = SHA de um commit anterior que já foi deployado.
- **Atualizar o SO:** `sudo apt update && sudo apt upgrade` (as atualizações de segurança já são automáticas).
- **Desligar tudo (parar de gastar):** terminate da EC2, release do Elastic IP, delete do bucket.

## Limitações conhecidas (para evoluir)
- Uma só máquina: se ela cair, a API cai. O próximo nível é RDS + mais de uma instância atrás de um balanceador.
- O deploy derruba a API por alguns segundos (sem rolling update).
- SSH aberto ao mundo (mitigado por chave + fail2ban); o ideal é SSM.
- O backup é diário: o pior caso é perder até 24 h de dados.
