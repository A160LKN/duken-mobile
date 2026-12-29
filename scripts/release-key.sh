#!/usr/bin/env bash
# Достаёт ключ подписи из секретов. Без них выпуск останавливается: подписать APK чем-то другим нельзя,
# иначе следующая версия не установится поверх этой.
set -euo pipefail
if [ -z "${KEYSTORE_BASE64:-}" ] || [ -z "${KEYSTORE_PASSWORD:-}" ]; then
  echo "::error::Нет секретов RELEASE_KEYSTORE_BASE64 и RELEASE_KEYSTORE_PASSWORD — выпуск остановлен"
  exit 1
fi
umask 077
printf '%s' "$KEYSTORE_BASE64" | base64 -d > "$1"
