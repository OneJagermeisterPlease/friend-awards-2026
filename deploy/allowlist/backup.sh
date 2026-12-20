#!/bin/bash
# Запускать только в согласованном окне перед обновлением приложения.
set -euo pipefail
umask 077
repo=/opt/awards/repo
archive=/opt/awards/rollback-20261220-allowlist
cd "$repo"
test "$(git rev-parse HEAD)" = ff830f9144e564b8aa016cfc4846ea300f85fa8a
test "$(docker exec awards-postgres-1 psql -At -U awards -d awards -c 'SELECT version_num FROM alembic_version')" = 0009_ranked_votes
test ! -e "$archive"
mkdir -m 700 "$archive"
compose=(docker compose -p awards -f deploy/compose.moscow.yaml)
# Пауза нужна, чтобы снимок БД и снимок медиа соответствовали друг другу.
"${compose[@]}" stop web api bot
/opt/awards/backup.sh
latest=$(find /root/backups/awards -name '*.sql.gz' -printf '%T@ %p\n' | sort -nr | head -1 | cut -d ' ' -f2-)
test -s "$latest"
cp "$latest" "$archive/pre-allowlist.sql.gz"
gzip -t "$archive/pre-allowlist.sql.gz"
cp deploy/compose.moscow.yaml "$archive/compose.moscow.yaml"
git rev-parse HEAD > "$archive/base-commit"
git archive HEAD | gzip > "$archive/source.tar.gz"
# Контейнер уже остановлен, docker cp не выполняет код в приложении.
docker cp awards-api-1:/data/media/. - | gzip > "$archive/media.tar.gz"
gzip -t "$archive/media.tar.gz"
for service in api web; do
 image=$(docker inspect --format '{{.Image}}' "awards-$service-1")
 docker tag "$image" "awards-$service:rollback-20261220-allowlist"
done
printf 'BACKUP_OK %s; приложение остановлено до обновления или отмены окна\n' "$archive"
