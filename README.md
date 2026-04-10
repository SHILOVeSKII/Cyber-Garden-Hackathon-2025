# Waste Sorting API

Backend API для интеллектуальной системы сортировки и утилизации отходов.

[![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688?logo=fastapi)](https://fastapi.tiangolo.com/)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?logo=python)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-336791?logo=postgresql)](https://www.postgresql.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)](https://www.docker.com/)

## Описание

Waste Sorting API — это backend-сервис на FastAPI, построенный по принципам SOLID-архитектуры. Помогает пользователям правильно сортировать и утилизировать отходы с помощью искусственного интеллекта.

- **Анализ изображений** — загрузите фото отходов и получите детальный анализ компонентов и инструкции по утилизации
- **Распознавание штрих-кодов** — сканируйте штрих-коды товаров для получения информации о правильной утилизации
- **Голосовой AI-агент** — общайтесь с умным помощником через голосовые сообщения
- **История запросов** — сохраняйте историю всех ваших запросов для удобного доступа

## Архитектура

Проект следует принципам **SOLID** с чётким разделением на слои:

- **Routers** — тонкие контроллеры, только HTTP-логика
- **Services** — бизнес-логика, определённая через абстрактные интерфейсы
- **Repositories** — доступ к данным (паттерн Repository)
- **Infrastructure** — внешние зависимости (OpenAI, rate limiter, barcode parser) за абстракциями
- **Dependencies** — централизованная DI через FastAPI `Depends()`
- **Middleware** — сквозная функциональность (JWT-авторизация, rate limiting)

Rate limiting и авторизация реализованы как глобальные `Depends()` — подключаются к роутам одинаковым образом.

## Технологический стек

- **FastAPI** — веб-фреймворк
- **PostgreSQL + SQLAlchemy (asyncio)** — ORM и БД
- **Alembic** — миграции
- **OpenAI API** — анализ изображений, web search, голосовой агент (Whisper)
- **Pydantic** — валидация и сериализация
- **Docker & Docker Compose** — контейнеризация
- **Pytest** — тестирование

## Установка

### Требования

- Python 3.11+
- PostgreSQL 16
- Docker и Docker Compose (опционально)
- OpenAI API ключ

### Быстрый старт с Docker

1. Клонируйте репозиторий:

```bash
git clone https://github.com/yourusername/hackaton2025.git
cd hackaton2025
```

2. Создайте файл `.env` на основе `.env.example`:

```bash
cp .env.example .env
```

3. Заполните переменные окружения в `.env`:

```env
OPENAI_API_KEY=your_openai_api_key_here
SECRET_KEY=your_secret_key_min_32_characters
DATABASE_URL=postgresql+asyncpg://postgres:postgres@db:5432/fastapi_db
```

4. Запустите все сервисы:

```bash
docker-compose up -d
```

API будет доступен по адресу `http://localhost:8000`

### Локальная установка

1. Установите зависимости:

```bash
pip install -r requirements.txt
```

2. Настройте PostgreSQL и создайте базу данных

3. Настройте переменные окружения в `.env`

4. Примените миграции:

```bash
alembic upgrade head
```

5. Запустите сервер:

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

## Использование API

### Документация

После запуска сервера доступна интерактивная документация:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### Основные эндпоинты

#### Анализ изображения мусора

```http
POST /analyze_waste
Content-Type: multipart/form-data

file: [изображение]
```

#### Распознавание штрих-кода на изображении

```http
POST /detect_barcode
Content-Type: multipart/form-data

file: [изображение]
```

#### Поиск товара по штрих-коду

```http
GET /parse_barcode/{barcode}
GET /parse_barcode_llm/{barcode}
```

#### Анализ отходов по описанию

```http
POST /parse_waste
Content-Type: application/json

{"product_desc": "Пластиковая бутылка из-под воды"}
```

#### Инструкции по утилизации

```http
POST /disposal_instructions
Content-Type: application/json

{
  "name": "Пластиковая бутылка",
  "params": {"material": "PET", "has_label": "true"}
}
```

#### Голосовой агент — транскрибация

```http
POST /voice_agent/transcribe
Content-Type: multipart/form-data

file: [аудио файл]
```

#### Голосовой агент — чат (SSE)

```http
POST /voice_agent/chat
Content-Type: application/json

{
  "messages": [
    {"role": "user", "content": "Как утилизировать пластиковую бутылку?"}
  ]
}
```

## Структура проекта

```
hackaton2025/
├── backend/
│   ├── main.py                     # Точка входа FastAPI
│   ├── config.py                   # Конфигурация (Settings)
│   ├── database.py                 # SQLAlchemy engine + session
│   ├── dependencies.py             # Центральный DI (Depends)
│   ├── init_db.py                  # Инициализация БД
│   ├── core/                       # Утилиты ядра
│   │   ├── security.py             #   JWT, хеширование паролей
│   │   ├── client_ip.py            #   Извлечение IP клиента
│   │   └── cache.py                #   Async in-memory кеш
│   ├── infrastructure/             # Внешние зависимости
│   │   ├── openai/                 #   OpenAI клиент + интерфейс
│   │   ├── rate_limiter/           #   Sliding window rate limiter
│   │   └── barcode_parser/         #   Web-парсер штрих-кодов
│   ├── models/                     # SQLAlchemy модели
│   │   ├── user.py
│   │   ├── history.py
│   │   └── refresh_token.py
│   ├── schemas/                    # Pydantic схемы
│   │   ├── auth.py
│   │   ├── barcode.py
│   │   └── voice_agent.py
│   ├── repositories/               # Слой доступа к данным
│   │   ├── user_repository.py
│   │   ├── token_repository.py
│   │   └── history_repository.py
│   ├── services/                   # Бизнес-логика
│   │   ├── interfaces.py           #   Абстрактные интерфейсы
│   │   ├── auth_service.py
│   │   ├── barcode_service.py
│   │   ├── image_service.py
│   │   ├── voice_agent_service.py
│   │   └── history_service.py
│   ├── routers/                    # Тонкие контроллеры
│   │   ├── auth.py
│   │   ├── barcode.py
│   │   ├── image.py
│   │   ├── voice_agent.py
│   │   ├── history.py
│   │   └── main.py
│   ├── middleware/                  # Middleware / глобальные Depends
│   │   ├── auth.py                 #   JWT-авторизация
│   │   └── rate_limit.py           #   Rate limiting
│   └── prompts/                    # LLM-промпты
│       ├── waste_analysis.py
│       ├── disposal_instructions.py
│       └── voice_agent.py
├── client/                         # React веб-клиент
├── mobile/                         # Мобильный клиент
├── tests/                          # Pytest тесты
├── alembic/                        # Миграции БД
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Разработка

### Запуск в режиме разработки

```bash
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

### Миграции базы данных

```bash
alembic upgrade head
```

### Тестирование

```bash
pytest tests/ -v
```

## Переменные окружения

Основные переменные окружения (см. `.env.example`):

- `OPENAI_API_KEY` — ключ API OpenAI (обязательно)
- `SECRET_KEY` — секретный ключ для JWT (минимум 32 символа)
- `DATABASE_URL` — URL подключения к PostgreSQL
- `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` — настройки БД
- `ACCESS_TOKEN_EXPIRE_MINUTES` — время жизни access token (по умолчанию 30)
- `REFRESH_TOKEN_EXPIRE_DAYS` — время жизни refresh token (по умолчанию 7)

## Лицензия

MIT License

## Авторы

Проект разработан для хакатона 2025.
