# Деплой на PythonAnywhere (бесплатный хостинг)

Цель: получить постоянный HTTPS-адрес вида `https://<логин>.pythonanywhere.com`,
чтобы телефоны торговых могли синхронизироваться через интернет.

## 0. Что понадобится

- Аккаунт на https://www.pythonanywhere.com (бесплатный тариф)
- Код проекта (папка `tproekt`)
- Python 3.11–3.12 на хостинге выбирается в настройках веб-приложения

## 1. Подготовить архив для загрузки

На своём компьютере упакуйте проект **без** лишнего. Не включайте:

- `venv/` — виртуальное окружение (на сервере своё)
- `frontend/node_modules/`, `frontend/src/` — на сервере только собранная `frontend/dist/`
- `__pycache__/`, `.dart_tool/`, `build/` во Flutter — Flutter на сервер не нужен вообще
- `db_node.sqlite3`, `node_config.json` — это для «сервера дилера», здесь не нужны
- `*.pyc`

Включить обязательно: `manage.py`, `requirements.txt`, `tproekt/`, `glawnoe/`,
`templates/`, `static/`, `media/`, `frontend/dist/`.

`db.sqlite3` — на ваш выбор:
- **с данными**: включите файл — на сервере будут все магазины/товары/долги как сейчас;
- **чистая база**: не включайте — создадите её миграциями и superintendent'ом (шаг 5).

Быстрый способ в PowerShell (из папки проекта):

```powershell
Compress-Archive -Path manage.py,requirements.txt,tproekt,glawnoe,templates,static,media,frontend\dist,db.sqlite3 -DestinationPath deploy.zip
```

## 2. Загрузить на PythonAnywhere

1. Files → Upload files → загрузите `deploy.zip`.
2. В Bash-консоли (`pythonanywhere.com/console`):

```bash
cd ~
unzip deploy.zip -d tproekt_app
cd tproekt_app
```

## 3. Создать веб-приложение

1. Вкладка **Web** → **Add a new web app** → **Manual configuration** → Python 3.11 (или 3.12).
2. В разделе **Virtualenv** создайте virtualenv (например `tproekt-venv`).
3. В **WSGI configuration file** замените содержимое на:

```python
import os
import sys

project_home = '/home/<ВАШ_ЛОГИН>/tproekt_app'

# Переменные окружения для production
os.environ['DJANGO_SETTINGS_MODULE'] = 'tproekt.settings'
os.environ['DEBUG'] = 'False'
os.environ['ALLOWED_HOSTS'] = '<ВАШ_ЛОГИН>.pythonanywhere.com'
os.environ['CSRF_TRUSTED_ORIGINS'] = 'https://<ВАШ_ЛОГИН>.pythonanywhere.com'
os.environ['SECRET_KEY'] = '<СГЕНЕРИРУЙТЕ_ДЛИННЫЙ_СЛУЧАЙНЫЙ_КЛЮЧ>'

sys.path.insert(0, project_home)
os.chdir(project_home)

from django.core.wsgi import get_wsgi_application
application = get_wsgi_application()
```

(`<ВАШ_ЛОГИН>` — ваш логин PythonAnywhere; ключ можно сгенерировать командой
`python -c "import secrets; print(secrets.token_urlsafe(50))"` в консоли.)

4. Установите зависимости — в той же Bash-консоли:

```bash
cd ~/tproekt_app
workon <имя-virtualenv>   # или: source ~/.virtualenvs/<имя-virtualenv>/bin/activate
pip install -r requirements.txt
```

5. Миграции и статика:

```bash
python manage.py migrate
python manage.py collectstatic --noinput
```

Если загружали чистую базу — создайте администратора:

```bash
python manage.py createsuperuser
```

## 4. Раздача файлов

Вкладка **Web** → раздел **Static files** добавьте две строки:

| URL | Directory |
|---|---|
| `/static/` | `/home/<ВАШ_ЛОГИН>/tproekt_app/staticfiles` |
| `/media/` | `/home/<ВАШ_ЛОГИН>/tproekt_app/media` |

(`/media/` — фото товаров; без этой строки фото не будут открываться.)

## 5. Запуск

1. Нажмите зелёную кнопку **Reload** на вкладке Web.
2. Проверьте: `https://<ВАШ_ЛОГИН>.pythonanywhere.com/api/health/` — должно вернуть `{"status":"ok","app":"tproekt",...}`.
3. Панель открывается по адресу `https://<ВАШ_ЛОГИН>.pythonanywhere.com/` (React уже собран в `frontend/dist`).
4. Django admin: `https://<ВАШ_ЛОГИН>.pythonanywhere.com/admin/`.

## 6. Подключить телефон

В Flutter-приложении: **Настройки → Адрес сервера в интернете** →
`https://<ВАШ_ЛОГИН>.pythonanywhere.com` (без слэша на конце).

Приложение само проверит адрес через `/api/health/` и начнёт синхронизацию.

## Нюансы бесплатного тарифа

- Входящие HTTP-запросы к веб-приложению **не расходуют** CPU-секунды — для API этого достаточно.
- Исходящие соединения из консоли ограничены; вашему приложению они не нужны.
- Фоновые задачи (always-on tasks) на бесплатном тарифе ограничены — нашему проекту они не нужны: синхронизация «сервер дилера → центральный» запускается только если центральный = этот сервер, а `node_sync` работает внутри веб-процесса.
- Если планируете держать это как **центральный** сервер постоянно — следите за лимитом 100 CPU-сек/день на фоновые задачи; для проверки хватит.

## Обновление кода позже

```bash
cd ~
# загрузить новый deploy.zip, затем:
cd tproekt_app
unzip -o deploy.zip
workon <venv>
pip install -r requirements.txt   # если менялись зависимости
python manage.py migrate          # если были новые миграции
python manage.py collectstatic --noinput
# Web → Reload
```
