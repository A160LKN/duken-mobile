#!/usr/bin/env bash
# APK подписан именно ключом выпуска. Отпечаток сертификата — открытые данные, он есть в каждом APK.
set -euo pipefail
expected=99ba9158f813fd35f6dfde165f89707fcf4101a99ff03fb439705459e27a17d0
apksigner=$(ls "$ANDROID_HOME"/build-tools/*/apksigner | sort -V | tail -n 1)
certs=$("$apksigner" verify --print-certs "$1")
if ! grep -q "certificate SHA-256 digest: $expected" <<< "$certs"; then
  echo "::error::$1 подписан не ключом выпуска"
  exit 1
fi
echo "$1: подпись верна"
