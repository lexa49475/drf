# API учебной платформы на Django REST Framework

Учебный проект на Django REST Framework: пользователи, курсы, уроки и платежи. Авторизация через JWT, доступ по ролям и владельцам.

## Возможности

- регистрация и CRUD пользователей;
- JWT-авторизация;
- CRUD курсов через ViewSet;
- CRUD уроков через Generic-классы;
- количество уроков и список уроков внутри курса;
- группа модераторов;
- владелец у курса и урока;
- разграничение доступа для обычных пользователей и модераторов;
- список платежей с фильтрацией и сортировкой.

## Стек

- Python 3.12
- Django 5.2
- Django REST Framework
- djangorestframework-simplejwt
- Poetry
- django-filter
- SQLite

## Запуск

1. Установить зависимости:

   ```bash
   poetry install
   ```

2. Создать `.env` по примеру:

   ```bash
   cp .env.example .env
   ```

   В `.env` указать свой `SECRET_KEY`.

3. Применить миграции:

   ```bash
   poetry run python manage.py migrate
   ```

4. Создать суперпользователя:

   ```bash
   poetry run python manage.py createsuperuser
   ```

5. Загрузить тестовые данные:

   ```bash
   poetry run python manage.py loaddata groups courses_lessons payments
   ```

   `groups.json` создаёт группу `moderators`. Остальные фикстуры рассчитаны на пользователя с `id=1` — на чистой базе это первый суперпользователь из предыдущего шага.

6. Запустить сервер:

   ```bash
   poetry run python manage.py runserver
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
- `GET/POST /api/courses/`, `GET/PUT/PATCH/DELETE /api/courses/{id}/`;
- `GET/POST /api/lessons/`, `GET/PUT/PATCH/DELETE /api/lessons/{id}/`;
- `GET /api/payments/` — список платежей:
  - фильтры: `paid_course`, `paid_lesson`, `payment_method`;
  - сортировка: `ordering=payment_date` или `ordering=-payment_date`.

Все эндпоинты, кроме получения токена и регистрации, требуют JWT.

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

Админка: `/admin/`.

Медиа: `/media/`.
