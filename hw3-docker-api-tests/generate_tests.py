#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генерация API-автотестов (Pytest + Requests) для JSONPlaceholder
с помощью модели Ollama, развёрнутой в Docker-контейнере.

Перед запуском поднимите Ollama в Docker:
    ./run_ollama_docker.sh

Запуск:
    python3 generate_tests.py
"""

import re
import sys

import requests

# Адрес API Ollama, поднятой скриптом run_ollama_docker.sh
OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder:7b"
OUTPUT_FILE = "test_jsonplaceholder_api.py"

SYSTEM_PROMPT = """Ты — senior QA automation engineer. Пишешь автотесты на Python 3
с использованием pytest и requests.

Строгие правила:
1. Выведи ТОЛЬКО готовый Python-код без markdown-разметки, без блоков
   ```python, без пояснений до и после кода.
2. Код должен запускаться командой `pytest -v` без каких-либо правок.
3. Используй requests напрямую внутри тестов (без conftest.py и фикстур).
4. Базовый URL сервиса вынеси в константу BASE_URL в начале файла.
5. Каждая проверка — через assert с понятным сообщением об ошибке.
6. Импорты: только import requests и import pytest (если нужен).
7. Не выдумывай несуществующие библиотеки и методы."""

USER_PROMPT = """Напиши 3 функциональных API-автотеста для сервиса JSONPlaceholder
(бесплатный фейковый REST API для тестирования).

Справка по API:
- Базовый URL: https://jsonplaceholder.typicode.com
- GET /posts/1 — возвращает JSON-объект поста с полями:
  userId (int), id (int), title (str), body (str)
- GET /posts?userId=1 — возвращает массив постов пользователя с userId=1
  (ровно 10 постов)
- POST /posts — принимает JSON {"title": ..., "body": ..., "userId": ...},
  возвращает созданный объект с кодом 201 и присвоенным id = 101

Тесты:
1. Тест 1: GET /posts/1 возвращает код 200, тело — JSON-объект,
   поля userId и id — целые числа, поля title и body — непустые строки.
2. Тест 2: GET /posts?userId=1 возвращает код 200, тело — список ровно
   из 10 объектов, у каждого объекта поле userId == 1.
3. Тест 3: POST /posts с телом {"title": "foo", "body": "bar",
   "userId": 1} возвращает код 201, в ответе echoed title/body/userId
   и поле id == 101.

Имена тестовых функций: test_get_post_by_id, test_get_posts_by_user_id,
test_create_post."""


def generate_code() -> str:
    """Отправляет промпт в Ollama и возвращает сгенерированный Python-код."""
    payload = {
        "model": MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": USER_PROMPT,
        "stream": False,
        "options": {"temperature": 0.2, "num_predict": 2048},
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=600)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        sys.exit(
            "Ошибка: Ollama недоступна на http://localhost:11434.\n"
            "Поднимите её в Docker: ./run_ollama_docker.sh"
        )

    return response.json().get("response", "").strip()


def strip_markdown_fences(code: str) -> str:
    """Если модель всё же обернула код в ```python ... ```, убирает обёртку."""
    match = re.search(r"```(?:python)?\s*\n(.*?)```", code, re.DOTALL)
    if match:
        return match.group(1).strip()
    return code


def main() -> None:
    print(f"Модель: {MODEL} (Ollama в Docker)")
    print("Генерация кода, ожидайте...")

    code = generate_code()
    if not code:
        sys.exit("Ошибка: модель вернула пустой ответ.")

    code = strip_markdown_fences(code) + "\n"

    with open(OUTPUT_FILE, "w", encoding="utf-8") as fh:
        fh.write(code)

    print(f"Готово! Автотесты сохранены в файл: {OUTPUT_FILE}")
    print("Запуск тестов: pytest -v test_jsonplaceholder_api.py")


if __name__ == "__main__":
    main()
