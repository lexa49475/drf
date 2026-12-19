# API учебной платформы, сделанный на Django REST Framework

Учебный проект на Django REST Framework: курсы, уроки и платежи.

## Возможности

- CRUD курсов через ViewSet;
- CRUD уроков через Generic-классы;
- количество уроков и список уроков внутри курса;
- список платежей с фильтрацией и сортировкой.

## Стек

- Python 3.12
- Django 5.2
- Django REST Framework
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
   poetry run python manage.py loaddata courses_lessons payments
   ```

   Фикстуры рассчитаны на пользователя с `id=1` — на чистой базе это первый суперпользователь из предыдущего шага. Курсы и уроки загружаются раньше платежей.

6. Запустить сервер:

   ```bash
   poetry run python manage.py runserver
   ```

## API

- `GET/POST /api/courses/`
- `GET/PUT/PATCH/DELETE /api/courses/{id}/`
- `GET/POST /api/lessons/`
- `GET/PUT/PATCH/DELETE /api/lessons/{id}/`
- `GET /api/payments/` — список платежей:
  - фильтры: `paid_course`, `paid_lesson`, `payment_method`;
  - сортировка: `ordering=payment_date` или `ordering=-payment_date`.

Админка: `/admin/`.

Медиа: `/media/`.
