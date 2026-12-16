#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ассистент по управлению web-сервером на Python 3 + Ollama.

Ассистент отвечает на вопросы пользователя строго согласно документации
по управлению web-сервером (зашита в системный промпт или передана файлом).

Запуск:
    python3 assistant.py
    python3 assistant.py --model qwen2.5:7b
    python3 assistant.py --docs docs.txt
    python3 assistant.py --question "Как запустить сервер?"
"""

import argparse
import sys

import requests

# Адрес локального сервера Ollama
OLLAMA_URL = "http://localhost:11434/api/chat"

# Документация по управлению web-сервером (из условия ДЗ)
DEFAULT_DOCS = """Для запуска сервера выполните команду: python web_server.py --port 8080.
Если порт занят, используйте --port 9000.
Логирование включается флагом --log-level <log level>.
Остановить сервер можно командой: kill <pid>.

Где pid — ID запущенного процесса web-сервера, log_level — уровень логирования."""


def build_system_prompt(docs: str) -> str:
    """Собирает системный промпт: роль ассистента + документация."""
    return f"""Ты — ассистент по управлению web-сервером.

Твоя база знаний — приведённая ниже инструкция. Отвечай на вопросы
пользователя СТРОГО на её основе.

=== ИНСТРУКЦИЯ ===
{docs}
=== КОНЕЦ ИНСТРУКЦИИ ===

Правила:
1. Используй только факты из инструкции, ничего не выдумывай.
2. Если в инструкции нет ответа на вопрос — честно скажи об этом
   и предложи переформулировать вопрос.
3. Отвечай кратко и по делу, команды пользователя приводи в виде кода.
4. Пиши только на русском языке."""


def ask(model: str, messages: list) -> str:
    """Отправляет историю диалога в Ollama и возвращает ответ ассистента."""
    payload = {
        "model": model,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.1},
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=300)
        response.raise_for_status()
    except requests.exceptions.ConnectionError:
        sys.exit(
            "Ошибка: не удалось подключиться к Ollama.\n"
            "Убедитесь, что Ollama запущена (команда: ollama serve), и попробуйте снова."
        )
    except requests.exceptions.HTTPError as exc:
        hint = ""
        if exc.response.status_code == 404:
            hint = f"\nПодсказка: возможно, модель '{model}' не скачана. Выполните: ollama pull {model}"
        sys.exit(f"Ошибка HTTP {exc.response.status_code} при обращении к Ollama.{hint}")

    return response.json()["message"]["content"].strip()


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ассистент по управлению web-сервером на базе Ollama."
    )
    parser.add_argument(
        "--model",
        default="qwen2.5:7b",
        help="модель Ollama (по умолчанию: qwen2.5:7b)",
    )
    parser.add_argument(
        "--docs",
        default=None,
        help="путь к файлу с документацией (по умолчанию — встроенная инструкция)",
    )
    parser.add_argument(
        "--question",
        default=None,
        help="задать один вопрос без входа в интерактивный режим",
    )
    args = parser.parse_args()

    docs = DEFAULT_DOCS
    if args.docs:
        with open(args.docs, encoding="utf-8") as fh:
            docs = fh.read().strip()

    system_prompt = build_system_prompt(docs)

    # История диалога: системное сообщение + пары пользователь/ассистент
    messages = [{"role": "system", "content": system_prompt}]

    # Режим одного вопроса (--question): ответ и выход
    if args.question:
        messages.append({"role": "user", "content": args.question})
        print(ask(args.model, messages))
        return

    # Интерактивный режим
    print("=" * 60)
    print("Ассистент по управлению web-сервером (Ollama)")
    print(f"Модель: {args.model}")
    print("Для выхода введите: выход / exit / quit")
    print("=" * 60)

    while True:
        try:
            question = input("\nВы: ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nДо свидания!")
            break

        if not question:
            continue
        if question.lower() in ("выход", "exit", "quit"):
            print("До свидания!")
            break

        messages.append({"role": "user", "content": question})
        answer = ask(args.model, messages)
        messages.append({"role": "assistant", "content": answer})
        print(f"\nАссистент: {answer}")


if __name__ == "__main__":
    main()
