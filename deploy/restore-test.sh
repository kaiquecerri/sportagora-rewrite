#!/usr/bin/env bash
# Prova que o backup SERVE: baixa o dump mais recente do S3, restaura num banco temporário
# e confere que as tabelas principais têm dados. Rode todo mês (ou depois de mudar o schema):
#   /opt/sportagora/restore-test.sh
# Não toca no banco de produção (usa o banco temporário "restore_check", apagado no fim).
set -euo pipefail
cd /opt/sportagora
set -a; source .env; set +a

latest=$(aws s3 ls "s3://$BACKUP_BUCKET/" | awk '{print $4}' | grep '^sportagora-' | sort | tail -n 1)
[ -n "$latest" ] || { echo "nenhum backup encontrado em s3://$BACKUP_BUCKET"; exit 1; }
echo "restaurando $latest num banco temporário..."

aws s3 cp "s3://$BACKUP_BUCKET/$latest" "/tmp/$latest"
docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE IF EXISTS restore_check" -c "CREATE DATABASE restore_check"
gunzip -c "/tmp/$latest" | docker compose exec -T db psql -q -U "$POSTGRES_USER" -d restore_check -v ON_ERROR_STOP=1 > /dev/null

for t in users events tickets registrations sports; do
  n=$(docker compose exec -T db psql -U "$POSTGRES_USER" -d restore_check -tAc "SELECT count(*) FROM $t")
  echo "  $t: $n linhas"
done
users=$(docker compose exec -T db psql -U "$POSTGRES_USER" -d restore_check -tAc "SELECT count(*) FROM users")
[ "$users" -gt 0 ] || { echo "FALHOU: backup sem usuários"; exit 1; }

docker compose exec -T db psql -U "$POSTGRES_USER" -d postgres -c "DROP DATABASE restore_check"
rm -f "/tmp/$latest"
echo "$(date -u +%FT%TZ) restore-test OK: $latest"
