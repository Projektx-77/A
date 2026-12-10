"""
Установка «сервера дилера» на компьютере дилера.

    python manage.py node_setup --central https://server.example.com --username dealer1

Создаёт node_config.json (роль local), отдельную базу db_node.sqlite3,
входит в центральный сервер аккаунтом дилера и загружает все данные дилера.
Центральная база db.sqlite3 не затрагивается.
"""
import getpass
import json
import os
import subprocess
import sys

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.management.utils import get_random_secret_key


class Command(BaseCommand):
    help = 'Настроить этот компьютер как сервер дилера (оффлайн + синхронизация с центральным)'

    def add_arguments(self, parser):
        parser.add_argument('--central', required=True, help='Адрес центрального сервера, например https://example.com')
        parser.add_argument('--username', required=True, help='Логин дилера на центральном сервере')
        parser.add_argument('--password', help='Пароль (если не указан — будет запрошен)')

    def handle(self, *args, **opts):
        central = opts['central'].strip().rstrip('/')
        if not central.startswith(('http://', 'https://')):
            central = 'http://' + central
        password = opts['password'] or getpass.getpass('Пароль дилера: ')

        cfg_file = settings.NODE_CONFIG_FILE
        cfg = json.loads(cfg_file.read_text(encoding='utf-8')) if cfg_file.exists() else {}
        cfg.update({
            'role': 'local',
            'central_url': central,
            'username': opts['username'],
            'secret_key': cfg.get('secret_key') or get_random_secret_key(),
        })
        cfg_file.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding='utf-8')
        self.stdout.write(self.style.SUCCESS(f'Записан {cfg_file.name}: сервер дилера → {central}'))

        env = {**os.environ, 'NODE_ROLE': 'local', 'NODE_PASSWORD': password, 'PYTHONIOENCODING': 'utf-8'}
        manage = str(settings.BASE_DIR / 'manage.py')
        steps = [
            ([sys.executable, manage, 'migrate', '--noinput'], 'Создание базы сервера дилера'),
            ([sys.executable, manage, 'node_sync', '--login', '--full'], 'Вход и загрузка данных дилера'),
        ]
        for cmd, title in steps:
            self.stdout.write(f'→ {title}…')
            if subprocess.call(cmd, env=env, cwd=str(settings.BASE_DIR)) != 0:
                raise CommandError(f'Не удалось: {title}')
        self.stdout.write(self.style.SUCCESS('Готово. Запускайте run_dealer_node.bat'))
