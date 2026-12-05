#!/usr/bin/env bash
# Очищает все БД и заново заполняет только каталог объектов (property seed при старте сервиса).
set -euo pipefail
cd "$(dirname "$0")/.."

if ! docker compose ps --status running property-db -q | grep -q .; then
  echo "Запустите стек: docker compose up -d"
  exit 1
fi

echo "→ Очистка сделок и кэша Deal Service…"
docker compose exec -T deal-db psql -U deal -d deal -c \
  "TRUNCATE deal_history, deals RESTART IDENTITY CASCADE;
   TRUNCATE property_cache RESTART IDENTITY CASCADE;"

echo "→ Очистка уведомлений…"
docker compose exec -T notification-db psql -U notification -d notification -c \
  "TRUNCATE in_app_notifications RESTART IDENTITY CASCADE;"

echo "→ Очистка журнала отчётов…"
docker compose exec -T reporting-db psql -U reporting -d reporting -c \
  "TRUNCATE report_logs RESTART IDENTITY CASCADE;"

echo "→ Очистка пользователей (админ создастся снова при старте Users Service)…"
docker compose exec -T users-db psql -U users -d users -c \
  "TRUNCATE users RESTART IDENTITY CASCADE;"

echo "→ Очистка объектов…"
docker compose exec -T property-db psql -U property -d property -c \
  "TRUNCATE properties RESTART IDENTITY CASCADE;"

echo "→ Перезапуск Property и Users (сид объектов + админ)…"
docker compose restart property_service users_service frontend

echo ""
echo "Готово. В каталоге снова 5 объектов (4 published, 1 draft). Сделок и пользователей (кроме админа) нет."
