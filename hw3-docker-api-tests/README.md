# ДЗ 3: генерация API-автотестов с Ollama в Docker

Генерация функциональных API-автотестов (Python 3 + Pytest + Requests) для сервиса
[JSONPlaceholder](https://jsonplaceholder.typicode.com/) с помощью модели
`qwen2.5-coder:7b`, развёрнутой в Docker-контейнере Ollama.

## Состав

| Файл | Описание |
|------|----------|
| `run_ollama_docker.sh` | скрипт запуска Ollama в Docker (образ `ollama/ollama`, порт 11434, том для моделей) |
| `prompt.md` | промпт для генерации автотестов (системная + пользовательская части) |
| `generate_tests.py` | отправляет промпт в Ollama и сохраняет сгенерированный код |
| `test_jsonplaceholder_api.py` | сгенерированный моделью код автотестов |
| `requirements.txt` | зависимости для запуска тестов (`pytest`, `requests`) |

## Требования

- Docker Desktop (или любой совместимый Docker-рантайм)
- Python 3.8+

## Установка и запуск

### 1. Поднять Ollama в Docker

```bash
./run_ollama_docker.sh
```

Скрипт:
- запускает контейнер `ollama-hw` из образа `ollama/ollama` с пробросом порта `11434`;
- монтирует том `ollama_models`, чтобы модели сохранялись между перезапусками;
- ждёт готовности API и скачивает модель `qwen2.5-coder:7b` (~4.7 ГБ, только при первом запуске).

Остановить контейнер:

```bash
./run_ollama_docker.sh stop
```

Проверить, что API доступно:

```bash
curl http://localhost:11434/api/version
```

### 2. Установить зависимости Python

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Сгенерировать автотесты (опционально)

Код тестов уже сгенерирован и лежит в `test_jsonplaceholder_api.py`.
Чтобы перегенерировать его моделью:

```bash
python3 generate_tests.py
```

Промпт, отправляемый модели, описан в [prompt.md](prompt.md).

### 4. Запустить автотесты

```bash
pytest -v test_jsonplaceholder_api.py
```

Ожидаемый результат — все 3 теста зелёные:

```
test_jsonplaceholder_api.py::test_get_post_by_id PASSED
test_jsonplaceholder_api.py::test_get_posts_by_user_id PASSED
test_jsonplaceholder_api.py::test_create_post PASSED
```

## Покрытие

Три функциональных теста на эндпоинты `/posts`:

1. `test_get_post_by_id` — GET `/posts/1`: код 200, структура и типы полей JSON-объекта.
2. `test_get_posts_by_user_id` — GET `/posts?userId=1`: код 200, ровно 10 постов пользователя.
3. `test_create_post` — POST `/posts`: код 201, эхо переданных полей, присвоен `id = 101`.
