#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Генерация сценариев тестирования формы регистрации пользователя
с помощью LLM-модели через Ollama.

Пример запуска:
    python3 generate_tests.py 5
    python3 generate_tests.py 8 --model qwen2.5:3b --output scenarios.md
"""

import argparse
import sys
from datetime import date

import requests

# Адрес локального сервера Ollama
OLLAMA_URL = "http://localhost:11434/api/generate"

# Описание тестируемой формы
FORM_DESCRIPTION = """Форма регистрации пользователя содержит:
- поле ввода имени пользователя;
- поле ввода пароля;
- поле ввода подтверждения пароля;
- кнопку «Зарегистрировать»."""

# Системный промпт: задаём роль, контекст, точный формат и пример
SYSTEM_PROMPT = """Ты — опытный QA-инженер. Составляешь сценарии тестирования веб-форм.

Строгий формат КАЖДОГО сценария (выводи ровно так, ничего не меняя):

### Сценарий N. <краткое название>
- **Тип:** Позитивный
- **Предусловие:** форма регистрации открыта
- **Шаги:**
  1. <действие>
  2. <действие>
- **Ожидаемый результат:** <что должно произойти>

Тип может быть только «Позитивный» или «Негативный»:
- Позитивный — корректные данные, ожидаем успех (регистрация пройдена).
- Негативный — некорректные данные (пустые поля, пароли не совпадают,
  недопустимые символы, короткий пароль и т.п.), ожидаем ошибку валидации
  и что регистрация НЕ проходит.

Пример готового сценария:

### Сценарий 1. Успешная регистрация с корректными данными
- **Тип:** Позитивный
- **Предусловие:** форма регистрации открыта
- **Шаги:**
  1. Ввести в поле «Имя пользователя»: user_test
  2. Ввести в поле «Пароль»: Qwerty123!
  3. Ввести в поле «Подтверждение пароля»: Qwerty123!
  4. Нажать кнопку «Зарегистрировать»
- **Ожидаемый результат:** появляется сообщение об успешной регистрации, учётная запись создана.

Правила вывода:
1. Только сами сценарии, без вступлений и заключений.
2. Первый сценарий — обязательно позитивный (успешная регистрация).
3. Остальные — смесь позитивных и негативных, негативных не меньше трети.
4. Пиши только на русском языке.
5. Не используй блоки кода (```) и не дублируй символы «###»."""


def build_user_prompt(count: int) -> str:
    """Собирает пользовательский промпт с описанием формы и количеством сценариев."""
    return f"""Составь {count} сценариев тестирования для следующей формы.

{FORM_DESCRIPTION}

Сгенерируй ровно {count} сценариев: часть позитивных, часть негативных.
Если {count} нечётное, допустимо соотношение с перевесом в любую сторону.
Не добавляй вводных фраз и заключений — только сами сценарии."""


def generate_scenarios(model: str, count: int, timeout: int = 300) -> str:
    """Отправляет запрос к Ollama и возвращает сгенерированный Markdown."""
    payload = {
        "model": model,
        "system": SYSTEM_PROMPT,
        "prompt": build_user_prompt(count),
        "stream": False,
        "options": {
            "temperature": 0.7,
            "num_predict": 4096,
        },
    }

    try:
        response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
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

    return response.json().get("response", "").strip()


def cleanup(content: str, count: int) -> str:
    """Лёгкая пост-обработка ответа модели: чинит заголовки и нумерацию."""
    import re

    # Убираем дублирование решёток в заголовках («### ### ...»)
    content = re.sub(r"^#{2,}\s*#{1,}\s*", "### ", content, flags=re.MULTILINE)
    # Перенумеровываем заголовки сценариев по порядку
    scenario_index = 0

    def renumber(match: re.Match) -> str:
        nonlocal scenario_index
        scenario_index += 1
        title = match.group(1).strip()
        # Отрезаем «Сценарий N.», если модель пронумеровала сама
        title = re.sub(r"^(?:Сценарий|сценарий)\s*\d+[.:)]?\s*", "", title)
        return f"### Сценарий {scenario_index}. {title}"

    content = re.sub(r"^###\s+(.+)$", renumber, content, flags=re.MULTILINE)
    # Не оставляем «Сценарий 6.», если модель сгенерировала больше запрошенного
    scenarios = re.split(r"(?=^### )", content, flags=re.MULTILINE)
    scenarios = [s for s in scenarios if s.strip().startswith("###")]
    if len(scenarios) > count:
        content = "\n\n".join(scenarios[:count]).strip()
    return content.strip()


def build_document(count: int, model: str, content: str) -> str:
    """Собирает итоговый Markdown-документ с шапкой."""
    header = (
        "# Сценарии тестирования формы регистрации\n\n"
        f"- **Дата генерации:** {date.today().isoformat()}\n"
        f"- **Модель:** {model} (Ollama)\n"
        f"- **Запрошено сценариев:** {count}\n\n"
        f"## Тестируемая форма\n\n{FORM_DESCRIPTION}\n\n"
        f"## Сгенерированные сценарии\n\n"
    )
    return header + content + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Генерация сценариев тестирования формы регистрации с помощью Ollama."
    )
    parser.add_argument(
        "count",
        type=int,
        help="количество генерируемых сценариев (например, 5)",
    )
    parser.add_argument(
        "--model",
        default="qwen2.5:7b",
        help="модель Ollama (по умолчанию: qwen2.5:7b)",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="имя итогового файла (по умолчанию: scenarios_<count>.md)",
    )
    args = parser.parse_args()

    if args.count <= 0:
        parser.error("количество сценариев должно быть положительным числом")

    output_file = args.output or f"scenarios_{args.count}.md"

    print(f"Модель: {args.model}")
    print(f"Запрошено сценариев: {args.count}")
    print("Генерация может занять пару минут, ожидайте...")

    content = generate_scenarios(args.model, args.count)
    if not content:
        sys.exit("Ошибка: модель вернула пустой ответ.")

    content = cleanup(content, args.count)

    document = build_document(args.count, args.model, content)

    with open(output_file, "w", encoding="utf-8") as fh:
        fh.write(document)

    print(f"Готово! Сценарии сохранены в файл: {output_file}")


if __name__ == "__main__":
    main()
