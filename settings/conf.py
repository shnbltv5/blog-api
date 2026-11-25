from decouple import Csv, config

BLOG_ENV_ID: str = config('BLOG_ENV_ID',default='local')

SECRET_KEY: str = config('BLOG_SECRET_KEY')
DEBUG: bool = config('BLOG_DEBUG', default=False, cast=bool)
ALLOWED_HOSTS: list[str] = config('BLOG_ALLOWED_HOSTS', default='', cast=Csv())

DB_NAME: str = config('BLOG_DB_NAME', default='blog_api')
DB_USER: str = config('BLOG_DB_USER', default='blog_api')
DB_PASSWORD: str = config('BLOG_DB_PASSWORD', default='')
DB_HOST: str = config('BLOG_DB_HOST', default='localhost')
DB_PORT: str = config('BLOG_DB_PORT', default='5432')

REDIS_URL: str = config('BLOG_REDIS_URL', default='redis://localhost:6370/0')
