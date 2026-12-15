# API учебной платформы, сделанный на Django REST Framework

Учебный проект на Django REST Framework: курсы и уроки.

## Стек

- Python 3.12
- Django 5.2
- Django REST Framework
- Poetry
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

5. Запустить сервер:

   ```bash
   poetry run python manage.py runserver
   ```

## API

- `GET/POST /api/courses/`
- `GET/PUT/PATCH/DELETE /api/courses/{id}/`
- `GET/POST /api/lessons/`
- `GET/PUT/PATCH/DELETE /api/lessons/{id}/`

Админка: `/admin/`.

Медиа: `/media/`.