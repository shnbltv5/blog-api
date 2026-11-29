# Blog Api

Django REST API для блога с JWT-аутентификацией.

## Стек

- Python 3.12, Django 5.0.9
- Django REST Framework
- djangorestframework-simplejwt (JWT auth)
- SQLite (local) / PosrgreSQL (prod)
- python-decouple (env variables)
- ruff (linter)

## Структура проекта

    blog-api/
    apps/
        auths/      - кастомная модель User, регистрация, JWT
        blog/       - Category, Tag, Post, Comment
    settings/
        conf.py     - чтение переменных окружения
        base.py     - общие настройки
        env/
            local.py
            prod.py
        urls.py
        wsgi.py
        asgi.py
    docs/
        erd.png     - ER-диаграмма
    requirements/
        base.txt
        dev.txt
        prod.txt
    manage.py

## Установка и запуск

    git clone <repo-url>
    cd blog-api
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements/dev.txt
    cp settings/.env.example settings/.env
    python manage.py migrate
    python manage.py createsuperuser
    python manage.py runserver

## ER-диаграмма

![ERD](docs/erd.png)

## Эндпоинты API

## API

Токен передаётся в заголовке `Authorization: Bearer <access token>`.

### Как получить токен

1. `POST /api/auths/v1/users/login` с `{"email": "...", "password": "..."}`.
2. Токены приходят в заголовках ответа: `X-Access-Token` (15 минут) и `X-Refresh-Token` (1 день).
3. Новый access: `POST /api/auths/v1/token/refresh` с `{"refresh": "..."}`, токен — в `X-Access-Token`.

Сид-пользователи входят с паролем `seedpass123`.

| Метод | URL | Кто | Что делает |
|---|---|---|---|
| POST | `/api/auths/v1/users/register` | все | регистрация |
| POST | `/api/auths/v1/users/login` | все | вход, токены в заголовках |
| POST | `/api/auths/v1/token/refresh` | все | новый access-токен |
| GET | `/api/auths/v1/users/me` | вошедший | свой профиль |
| PATCH | `/api/auths/v1/users/me` | вошедший | изменить имя и фамилию |
| GET | `/api/blog/v1/categories` | все | категории (кэш Redis, 10 мин) |
| GET | `/api/blog/v1/tags` | все | теги (кэш Redis, 10 мин) |
| GET | `/api/blog/v1/posts` | все | опубликованные посты, 10 на страницу, `?page=`, `?category=<slug>` |
| POST | `/api/blog/v1/posts` | вошедший | создать пост |
| GET | `/api/blog/v1/posts/<id>` | все | один пост; черновик — только автору |
| PATCH | `/api/blog/v1/posts/<id>` | автор | изменить пост |
| DELETE | `/api/blog/v1/posts/<id>` | автор или staff | удалить пост |
| GET | `/api/blog/v1/posts/<id>/comments` | все | комментарии опубликованного поста |
| POST | `/api/blog/v1/posts/<id>/comments` | вошедший | комментарий + письмо автору поста (Celery) |

Postman-коллекция: `docs/blog-api.postman_collection.json`.

## Redis и Celery

Redis — кэш категорий и тегов и очередь для Celery. Адрес — `BLOG_REDIS_URL` в `settings/.env`.

    brew install redis
    brew services start redis
    redis-cli ping            # PONG

Celery-воркер — во втором терминале:

    celery -A settings worker --loglevel=info

Письма не отправляются, а печатаются в терминал воркера (console email backend).

### Auth (/api/v1/auth/)

| Метод | Эндпоинт | Описание |
|---|---|---|
| POST | /register/ | Регистрация пользователя |
| POST | /login/ | Получение JWT токенов |
| POST | /refresh/ | Обновление access токена |

### Blog (/api/v1/blog/)

| Метод | Эндпоинт | Описание |
|---|---|---|
| GET/POST | /categories/ | Список / создание категорий |
| GET/POST | /tags/ | Список / создание тегов |
| GET/POST | /posts/ | Список / создание постов |
| GET/PUT/DELETE | /posts/{id}/ | Детали / изменение / удаление поста |
| GET/POST | /comments/ | Список / создание комментариев |

## Модели
- User - кастомная модель пользователя (email вместо username)
- Category - категория поста
- Tag - тег поста
- Post - пост (автор, категория, теги, статус draft/published)
- Comment - комментарий к посту

## Автор

Aidana Shynbulatova, KBTU

## Заполнение базы (seed)

Команда заполняет все модели фейковыми данными (Faker, dev-зависимость):

    python manage.py seed [--users N] [--posts N] [--comments N] [--clear]

| Аргумент     | По умолчанию | Описание                                   |
|--------------|--------------|--------------------------------------------|
| `--users`    | 20           | Сколько пользователей создать              |
| `--posts`    | 100          | Сколько постов создать                     |
| `--comments` | 500          | Сколько комментариев создать               |
| `--clear`    | выкл.        | Удалить старые данные (суперюзеры остаются) |

Пример: `python manage.py seed --clear --users 50 --posts 300 --comments 1500`

У всех сид-пользователей пароль `seedpass123`.

## Админка (Django Unfold)

![Dashboard](docs/screenshots/dashboard.png)
![Список постов с фильтрами](docs/screenshots/post-list-filters.png)
![Редактирование поста](docs/screenshots/post-edit.png)
![Список пользователей](docs/screenshots/user-list.png)

Запуск на пустой базе:

    python manage.py migrate
    python manage.py seed
    python manage.py createsuperuser
    python manage.py runserver

## Использование AI

Claude использовался для объяснения документации Django и Unfold и проверки кода. Весь код написан, проверен и запущен мной.

## Практика 3 — Django ORM

### Реалистичные даты в seed
`python manage.py seed` теперь выставляет `created_at` постов случайно за последние 365 дней.
У ~30% постов `updated_at` позже на 1–30 дней. Комментарий всегда создан после своего поста.
`auto_now_add`/`auto_now` обходятся через `bulk_update` после `bulk_create`.

### Запросы ORM
50 запросов лежат в `apps/blog/queries.py`, одна функция на запрос, словарь `QUERIES` номер → функция.

```bash
python manage.py queries                # все, кроме 40–44 (они меняют данные)
python manage.py queries --number 31    # один запрос
python manage.py queries --number 45 --sql   # плюс SQL