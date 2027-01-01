# API учебной платформы на Django REST Framework

Учебный проект на Django REST Framework: пользователи, курсы, уроки, подписки и платежи. Авторизация через JWT, доступ по ролям и владельцам, валидация ссылок и пагинация.

## Возможности

- регистрация и CRUD пользователей;
- JWT-авторизация;
- CRUD курсов через ViewSet;
- CRUD уроков через Generic-классы;
- количество уроков и список уроков внутри курса;
- валидация ссылки на видео — только `youtube.com`;
- подписка пользователя на курс и признак `is_subscribed`;
- пагинация списков курсов и уроков;
- группа модераторов;
- владелец у курса и урока;
- разграничение доступа для обычных пользователей и модераторов;
- список платежей с фильтрацией и сортировкой;
- оплата курсов через Stripe;
- асинхронная отправка писем подписчикам при обновлении курса или урока;
- периодическая блокировка пользователей, не заходивших более месяца;
- документация API через drf-spectacular;
- тесты и отчёт о покрытии.

## Стек

- Python 3.12
- Django 5.2
- Django REST Framework
- djangorestframework-simplejwt
- Poetry
- django-filter
- drf-spectacular
- requests
- coverage (dev)
- PostgreSQL
- psycopg
- Celery
- django-celery-beat
- Redis

## Запуск

1. Установить зависимости:

   ```bash
   poetry install
   ```

2. Создать `.env` по примеру:

   ```bash
   cp .env.example .env
   ```

   В `.env` указать `SECRET_KEY`, параметры подключения к PostgreSQL, Stripe и Redis:

    ```bash
    DB_NAME=drf
    DB_USER=drf
    DB_PASSWORD=drf
    DB_HOST=127.0.0.1
    DB_PORT=5432

    STRIPE_SECRET_KEY=sk_test_...
    STRIPE_API_URL=https://api.stripe.com/v1
    STRIPE_SUCCESS_URL=http://localhost:8000/payment-success/
    STRIPE_CANCEL_URL=http://localhost:8000/payment-cancel/

    CELERY_BROKER_URL=redis://localhost:6379/0
    CELERY_RESULT_BACKEND=redis://localhost:6379/0
    ```

3. Подготовить PostgreSQL. Убедиться, что сервер запущен, и создать роль и базу:

   ```bash
   psql -d postgres -c "CREATE ROLE drf WITH LOGIN PASSWORD 'drf' CREATEDB;"
   psql -d postgres -c "CREATE DATABASE drf OWNER drf;"
   ```
   Для запуска тестов пользователь PostgreSQL должен иметь право создавать базы (`CREATEDB`).
4. Применить миграции:

   ```bash
   poetry run python manage.py migrate
   ```

5. Создать суперпользователя:

   ```bash
   poetry run python manage.py createsuperuser
   ```

6. Загрузить тестовые данные:

   ```bash
   poetry run python manage.py loaddata groups courses_lessons payments
   ```

   `groups.json` создаёт группу `moderators`. Остальные фикстуры рассчитаны на пользователя с `id=1` — на чистой базе это первый суперпользователь из предыдущего шага.

7. Запустить сервер:

   ```bash
   poetry run python manage.py runserver
   ```

8. Для фоновых задач запустить Redis, а затем worker и beat в отдельных терминалах:

   ```bash
   redis-server
   ```

   ```bash
   poetry run celery -A config worker -l INFO
   ```

   ```bash
   poetry run celery -A config beat -l INFO
   ```

## Авторизация

Получение пары токенов:

```text
POST /api/token/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "password"
}
```

Ответ содержит `access` и `refresh`. Время жизни: `access` — 60 минут, `refresh` — 1 день.

Обновление `access`:

```text
POST /api/token/refresh/
Content-Type: application/json
```

```json
{
  "refresh": "..."
}
```

Для защищённых запросов:

```text
Authorization: Bearer <access>
```

## API

- `POST /api/users/` — регистрация, доступна без токена;
- `GET/PUT/PATCH/DELETE /api/users/` и `/api/users/{id}/` — CRUD пользователей, нужен токен;
- `GET/POST /api/courses/` и `GET/PUT/PATCH/DELETE /api/courses/{id}/` — курсы;
- `GET/POST /api/lessons/` и `GET/PUT/PATCH/DELETE /api/lessons/{id}/` — уроки;
- `POST /api/subscribe/` — поставить или снять подписку на курс;
- `GET /api/payments/` — список платежей:
  - фильтры: `paid_course`, `paid_lesson`, `payment_method`;
  - сортировка: `ordering=payment_date` или `ordering=-payment_date`;
- `POST /api/payments/` — создать платёж и получить ссылку на оплату;
- `GET /api/payments/{id}/status/` — проверить и синхронизировать статус платежа.

Все эндпоинты, кроме `/api/token/`, `/api/token/refresh/` и регистрации, требуют JWT.

## Документация

Документация API доступна без JWT:

- `/schema/` — OpenAPI-схема;
- `/swagger/` — Swagger UI;
- `/redoc/` — Redoc.

## Валидация ссылок

Ссылка на видео хранится в поле `video_url` урока. Валидатор пропускает только `http`/`https`-ссылки на `youtube.com` или его поддомены, например `www.youtube.com`.

Ссылки на другие ресурсы возвращают `400` с понятной ошибкой:

```text
Ссылка должна вести на youtube.com
```

## Подписка на курс

Модель `Subscription` связывает пользователя и курс. Одна и та же пара пользователь + курс не может быть создана дважды.

Поставить или снять подписку:

```text
POST /api/subscribe/
Content-Type: application/json
Authorization: Bearer <access>
```

```json
{
  "course_id": 1
}
```

Ответ при создании подписки:

```json
{
  "message": "подписка добавлена"
}
```

Повторный запрос удаляет подписку:

```json
{
  "message": "подписка удалена"
}
```

В ответе курса есть поле `is_subscribed`, которое показывает, подписан ли текущий пользователь на этот курс.

## Оплата через Stripe

Платежи создаются через Stripe Checkout. Для этого нужны `STRIPE_SECRET_KEY`, `STRIPE_SUCCESS_URL` и `STRIPE_CANCEL_URL` из `.env`.

Создание платежа:

```text
POST /api/payments/
Content-Type: application/json
Authorization: Bearer <access>
```

```json
{
  "paid_course": 1,
  "amount": "1000.00"
}
```

Сумма указывается в рублях, в Stripe передаётся в копейках. Способ оплаты устанавливается как `card`. Создаются продукт, цена и Checkout Session; их ID и ссылка сохраняются в `Payment`, статус — `pending`.

В ответе возвращаются данные платежа и ссылка:

```json
{
  "id": 1,
  "paid_course": 1,
  "amount": "1000.00",
  "payment_method": "card",
  "payment_link": "https://checkout.stripe.com/...",
  "status": "pending"
}
```

Проверка статуса:

```text
GET /api/payments/{id}/status/
Authorization: Bearer <access>
```

Статус в модели синхронизируется со Stripe: оплаченная сессия получает `paid`, истёкшая — `canceled`.

## Фоновые задачи

Для фоновых задач используется Celery и Redis. Адреса брокера и результата берутся из `.env`.

При обновлении курса или урока подписчикам отправляется письмо через задачу `materials.tasks.send_course_update_email`. В учебном проекте письма выводятся в консоль worker. Уведомление отправляется, только если курс не обновлялся более 4 часов.

Celery Beat раз в сутки запускает `users.tasks.block_inactive_users`. Пользователи, не заходившие более 30 дней, получают `is_active=False`.

Запуск worker и beat описан в шаге 8 раздела «Запуск».

## Пагинация

Списки курсов и уроков возвращаются с пагинацией:

- по умолчанию — 10 элементов;
- параметр запроса: `page_size`;
- максимальный размер страницы — 100.

Пример:

```text
GET /api/courses/?page_size=2
```

Формат ответа:

```json
{
  "count": 10,
  "next": "http://localhost:8000/api/courses/?page=2",
  "previous": null,
  "results": []
}
```

## Права доступа

Обычный пользователь:

- видит в списках только свои курсы и уроки;
- может создать курс или урок — владельцем становится он сам;
- может получать, редактировать и удалять только свои объекты.

Модератор — пользователь из группы `moderators`:

- видит все курсы и уроки;
- может получать и редактировать любые курсы и уроки;
- не может создавать и удалять курсы и уроки.

Модератор назначается через админку: пользователя нужно добавить в группу `moderators`. Суперпользователь не становится модератором автоматически.

## Тесты

Запуск тестов:

```bash
poetry run python manage.py test
```

Проверка покрытия:

```bash
poetry run coverage run --source='.' manage.py test
poetry run coverage report > coverage.txt
```

Тесты проверяют CRUD уроков, валидацию ссылок, права доступа для владельца, другого пользователя, модератора и анонимного пользователя, а также подписку на курс.

Админка: `/admin/`.

Медиа: `/media/`.