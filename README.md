# Контрольная работа №3 — FastAPI

Готовый проект по заданиям из PDF:
- Basic Auth на `GET /login`
- JWT-аутентификация на `POST /login`
- регистрация пользователей `POST /register`
- защита `/docs` и `/openapi.json` в `DEV`, скрытие документации в `PROD`
- RBAC с ролями `admin`, `user`, `guest`
- SQLite без SQLAlchemy
- CRUD для Todo
- rate limiting через `slowapi`

## Стек
- FastAPI
- SQLite (`sqlite3`)
- Passlib + bcrypt
- PyJWT
- SlowAPI

## Структура
```text
kr3_fastapi_project/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── schemas.py
│   └── security.py
├── create_tables.py
├── main.py
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```

## Установка
```bash
python -m venv .venv
source .venv/bin/activate      # Linux / macOS
# .venv\Scripts\activate       # Windows PowerShell
pip install -r requirements.txt
cp .env.example .env
python create_tables.py
uvicorn main:app --reload
```

## Режимы окружения
### DEV
- `/docs` и `/openapi.json` доступны только по Basic Auth
- `/redoc` скрыт

### PROD
- `/docs`, `/openapi.json`, `/redoc` недоступны (404)

## Значения по умолчанию
При старте автоматически создаются:
- `admin / admin123`
- `guest / guest123`

## Примеры запросов
### Регистрация
```bash
curl -X POST http://127.0.0.1:8000/register \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"qwerty123"}'
```

### Basic Auth логин
```bash
curl -u alice:qwerty123 http://127.0.0.1:8000/login
```

### JWT логин
```bash
curl -X POST http://127.0.0.1:8000/login \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","password":"qwerty123"}'
```

### Проверка protected_resource
Сначала получите токен из `POST /login`, затем:
```bash
curl http://127.0.0.1:8000/protected_resource \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Назначить роль (только admin)
```bash
curl -X POST http://127.0.0.1:8000/roles/assign \
  -H "Authorization: Bearer ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"username":"alice","role":"user"}'
```

### Create Todo
```bash
curl -X POST http://127.0.0.1:8000/todos \
  -H "Authorization: Bearer USER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy groceries","description":"Milk, eggs, bread"}'
```

### Read Todo
```bash
curl http://127.0.0.1:8000/todos/1 \
  -H "Authorization: Bearer USER_TOKEN"
```

### Update Todo
```bash
curl -X PUT http://127.0.0.1:8000/todos/1 \
  -H "Authorization: Bearer USER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Buy groceries","description":"Milk, eggs, bread","completed":true}'
```

### Delete Todo (только admin)
```bash
curl -X DELETE http://127.0.0.1:8000/todos/1 \
  -H "Authorization: Bearer ADMIN_TOKEN"
```

### Docs в DEV
```bash
curl -u admin:admin http://127.0.0.1:8000/docs
```

## Что покрыто по пунктам задания
- 6.2 — хеширование паролей, Basic Auth, `WWW-Authenticate`, защита от timing attacks
- 6.3 — `MODE=DEV/PROD`, защищённые docs
- 6.4 — JWT login + protected resource
- 6.5 — register/login + rate limiting
- 7.1 — RBAC
- 8.1 — SQLite users, raw SQL без SQLAlchemy
- 8.2 — CRUD Todo

## Замечание
В одном проекте объединены все шаги контрольной, поэтому часть более поздних требований расширяет ранние. Например, пользователи хранятся в SQLite, а пароль в таблице `users.password` хранится в виде хеша.
