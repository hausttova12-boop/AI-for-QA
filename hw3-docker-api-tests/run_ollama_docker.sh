#!/usr/bin/env bash
# Скрипт запуска Ollama в Docker-контейнере.
# Использование:
#   ./run_ollama_docker.sh          — запустить контейнер и скачать модель
#   ./run_ollama_docker.sh stop     — остановить и удалить контейнер
set -euo pipefail

CONTAINER_NAME="ollama-hw"
MODEL="qwen2.5-coder:7b"

case "${1:-start}" in
  stop)
    docker rm -f "$CONTAINER_NAME" >/dev/null 2>&1 || true
    echo "Контейнер $CONTAINER_NAME остановлен и удалён."
    exit 0
    ;;
esac

# 1. Если контейнер уже запущен — ничего не делаем
if docker ps --format '{{.Names}}' | grep -qx "$CONTAINER_NAME"; then
  echo "Контейнер $CONTAINER_NAME уже запущен."
else
  # 2. Запускаем Ollama: порт 11434 наружу, том для сохранения моделей между перезапусками
  echo "Запускаю контейнер $CONTAINER_NAME..."
  docker run -d \
    --name "$CONTAINER_NAME" \
    -p 11434:11434 \
    -v ollama_models:/root/.ollama \
    ollama/ollama
fi

# 3. Ждём готовности API
echo "Ожидаю готовность API Ollama..."
for _ in $(seq 1 30); do
  if curl -sf http://localhost:11434/api/version >/dev/null; then
    echo "API Ollama готово."
    break
  fi
  sleep 1
done

# 4. Скачиваем модель (если ещё не скачана)
echo "Проверяю модель $MODEL (при первом запуске скачивается ~4.7 ГБ)..."
docker exec "$CONTAINER_NAME" ollama pull "$MODEL"

echo
echo "Готово! Ollama доступна по адресу: http://localhost:11434"
echo "Проверка: curl http://localhost:11434/api/version"
