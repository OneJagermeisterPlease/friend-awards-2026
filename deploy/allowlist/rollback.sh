#!/bin/bash
# Полный откат сохраняет новые голоса, список допуска и привязки отдельным дампом.
set -euo pipefail
umask 077
repo=/opt/awards/repo
archive=/opt/awards/rollback-20261220-allowlist
snapshot="$archive/pre-allowlist.sql.gz"
test -s "$snapshot"
gzip -t "$snapshot"
gzip -t "$archive/media.tar.gz"
test "$(cat "$archive/base-commit")" = ff830f9144e564b8aa016cfc4846ea300f85fa8a
cd "$repo"
compose=(docker compose -p awards -f deploy/compose.moscow.yaml)
"${compose[@]}" stop web api bot
/opt/awards/backup.sh
latest=$(find /root/backups/awards -name '*.sql.gz' -printf '%T@ %p\n' | sort -nr | head -1 | cut -d ' ' -f2-)
cp "$latest" "$archive/before-rollback-$(date +%Y%m%d-%H%M%S).sql.gz"
# Отдельная копия сохраняет также новые загрузки после обновления.
docker cp awards-api-1:/data/media/. - | gzip > "$archive/media-before-rollback-$(date +%Y%m%d-%H%M%S).tar.gz"
docker exec awards-postgres-1 dropdb -U awards --force awards
docker exec awards-postgres-1 createdb -U awards -O awards awards
gzip -dc "$snapshot" | docker exec -i awards-postgres-1 psql -Xq -v ON_ERROR_STOP=1 -U awards -d awards >/dev/null
gzip -dc "$archive/media.tar.gz" | docker cp - awards-api-1:/data/media/
git switch --detach "$(cat "$archive/base-commit")"
cp "$archive/compose.moscow.yaml" deploy/compose.moscow.yaml
for service in api web; do
 docker tag "awards-$service:rollback-20261220-allowlist" "awards-$service:latest"
done
"${compose[@]}" up -d --no-deps --no-build --wait --wait-timeout 180 api bot web
for path in / /api/health /admin/login; do
 test "$(curl -sS --max-time 15 -o /dev/null -w '%{http_code}' "https://awards.songoku.ru$path")" = 200
done
systemctl is-active xray nginx awg-quick@relay awg-quick@relay2
printf 'ROLLBACK_OK; новые данные сохранены в %s/before-rollback-*.sql.gz\n' "$archive"
