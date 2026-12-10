"""Одна синхронизация сервера дилера с центральным (для проверки/ручного запуска)."""
import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from glawnoe import node_sync
from glawnoe.models import NodeJournal


class Command(BaseCommand):
    help = 'Синхронизировать сервер дилера с центральным сервером'

    def add_arguments(self, parser):
        parser.add_argument('--login', action='store_true', help='Сначала войти (пароль из NODE_PASSWORD)')
        parser.add_argument('--full', action='store_true', help='Загрузить все данные заново')

    def handle(self, *args, **opts):
        if settings.NODE_ROLE != 'local':
            raise CommandError('Это не сервер дилера (нет node_config.json или NODE_ROLE != local)')
        if opts['login']:
            password = os.environ.get('NODE_PASSWORD')
            if not password:
                import getpass
                password = getpass.getpass('Пароль дилера: ')
            try:
                user = node_sync.central_login(settings.NODE_CONFIG.get('username'), password)
            except node_sync.CentralError as e:
                raise CommandError(str(e))
            self.stdout.write(f'Вход выполнен: {user.get("username")}')

        node_sync.run_cycle(force_snapshot=opts['full'])
        st = node_sync.status
        pending = NodeJournal.objects.filter(status__in=['pending', 'error']).count()
        rejected = NodeJournal.objects.filter(status='rejected').count()
        self.stdout.write(f'Центральный доступен: {st["reachable"]}; ждут отправки: {pending}; отклонено: {rejected}')
        if st['last_error']:
            raise CommandError(st['last_error'])
        self.stdout.write(self.style.SUCCESS('Синхронизация выполнена'))
