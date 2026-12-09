#!/usr/bin/env bash
# Backup do Postgres para o S3. Cron diário (crontab -e):
#   0 3 * * * /opt/sportagora/backup.sh >> /opt/sportagora/backup.log 2>&1
# Precisa de uma IAM Role na EC2 com s3:PutObject no bucket (sem chaves no servidor).
set -euo pipefail
cd /opt/sportagora
set -a; source .env; set +a

file="sportagora-$(date -u +%Y%m%dT%H%M%SZ).sql.gz"
docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" | gzip > "/tmp/$file"
aws s3 cp "/tmp/$file" "s3://$BACKUP_BUCKET/$file"
rm -f "/tmp/$file"
echo "$(date -u +%FT%TZ) backup ok: $file"

# Fotos e banners enviados (ficam num volume, fora do banco)
uploads="uploads-$(date -u +%Y%m%dT%H%M%SZ).tar.gz"
docker compose exec -T api tar czf - -C /app/uploads . > "/tmp/$uploads"
aws s3 cp "/tmp/$uploads" "s3://$BACKUP_BUCKET/$uploads"
rm -f "/tmp/$uploads"
echo "$(date -u +%FT%TZ) backup ok: $uploads"
