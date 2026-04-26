# Лабораторна робота 8. Аудит та логування подій

## Що реалізовано

У проєкті реалізовано логування таких подій:

1. Вхід користувача.
2. Зміна оцінки.
3. Спроба несанкціонованого доступу.

Логи застосунку зберігаються у таблиці `audit_log`. Додатково є файл `postgres_logging.sql` для увімкнення логування SQL-запитів у PostgreSQL через `ALTER SYSTEM SET log_statement = 'all';`.

## Стек

- Python
- Flask
- PostgreSQL
- psycopg2

## Структура

```text
lab8-audit-logging/
├── app.py
├── requirements.txt
├── .env.example
├── schema.sql
├── seed.sql
├── init_db.sql
├── postgres_logging.sql
├── run_windows.bat
├── setup_windows.ps1
├── test_requests.ps1
└── README.md
```

## Підготовка бази даних PostgreSQL

Зайти в `psql` від користувача postgres і створити БД:

```sql
CREATE DATABASE lab8_audit;
```

Потім підключитися до створеної БД:

```sql
\c lab8_audit
```

Створити таблиці:

```sql
\i schema.sql
```

Додати тестові дані:

```sql
\i seed.sql
```

## Увімкнення логування PostgreSQL

Команди треба виконувати в `psql` під користувачем postgres:

```sql
ALTER SYSTEM SET log_statement = 'all';
SELECT pg_reload_conf();
SHOW log_statement;
```

Або виконати файл:

```sql
\i postgres_logging.sql
```

## Запуск на Windows

Найпростіший варіант:

```bat
run_windows.bat
```

Або вручну:

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py
```

Після запуску API буде доступне за адресою:

```text
http://localhost:5000
```

## Тестові користувачі

| Логін | Пароль | Роль | Token |
|---|---|---|---|
| teacher | admin | teacher | teacher-token |
| student | secret | student | student-token |
| admin | admin | admin | admin-token |

## Тестування через PowerShell

Після запуску сервера можна виконати:

```powershell
.\test_requests.ps1
```

## Приклади запитів

### Вхід викладача

```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:5000/login" -ContentType "application/json" -Body '{"username":"teacher","password":"admin"}'
```

### Зміна оцінки

```powershell
Invoke-RestMethod -Method Put -Uri "http://localhost:5000/grades/1" -Headers @{ Authorization = "Bearer teacher-token" } -ContentType "application/json" -Body '{"grade":95}'
```

### Спроба несанкціонованого доступу

```powershell
Invoke-RestMethod -Method Put -Uri "http://localhost:5000/grades/1" -Headers @{ Authorization = "Bearer student-token" } -ContentType "application/json" -Body '{"grade":70}'
```

### Перегляд audit_log

```powershell
Invoke-RestMethod -Method Get -Uri "http://localhost:5000/audit-log" -Headers @{ Authorization = "Bearer teacher-token" }
```

## Перевірка логів у БД

```sql
SELECT * FROM audit_log ORDER BY created_at DESC;
```

## Які події мають з'явитися

- `USER_LOGIN_SUCCESS` — успішний вхід користувача.
- `USER_LOGIN_FAILED` — невдала спроба входу.
- `GRADE_CHANGED` — зміна оцінки викладачем.
- `UNAUTHORIZED_ACCESS` — спроба доступу без прав або без токена.
