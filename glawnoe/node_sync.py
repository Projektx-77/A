"""
Сервер дилера (NODE_ROLE=local): синхронизация с центральным сервером.

Цикл (каждые 20 секунд и по кнопке «Синхронизировать»):
 1. Центральный сервер доступен? (/api/health/)
 2. Отправить журнал: операции панели React и телефонов, сделанные здесь,
    по порядку. ID объектов, созданных без связи, заменяются на ID центрального.
    Повтор безопасен — центральный сервер узнаёт операцию по uuid.
 3. Когда журнал пуст — если на центральном что-то изменилось, получить снимок
    данных дилера и заменить им свою базу (там уже учтено всё: операции этого
    сервера, телефонов, админа).
"""
import json
import logging
import re
import socket
import threading
import urllib.error
import urllib.request
import uuid as uuid_lib

from django.conf import settings
from django.db import close_old_connections
from django.urls import Resolver404, resolve
from django.utils import timezone
from rest_framework import serializers as drf_serializers

from .models import (
    Category, NodeIdMap, NodeJournal, NodeState, Product, Salesperson, Shop,
    ShopFridge, ShopShelf, Warehouse,
)

log = logging.getLogger(__name__)

# Пока сервер дилера заменяет базу снимком, записи ждут (блокировка записи).
write_lock = threading.RLock()

# Один цикл синхронизации за раз (фоновый поток и кнопка «Синхронизировать»)
_cycle_lock = threading.Lock()

_trigger = threading.Event()
_thread = None
_thread_guard = threading.Lock()

MAX_ATTEMPTS = 5
CYCLE_SECONDS = 20

# Состояние для страницы «Синхронизация»
status = {
    'phase': 'idle',          # idle | checking | sending | receiving
    'reachable': False,
    'needs_login': False,
    'last_success': None,
    'last_attempt': None,
    'last_error': None,
}

# Поля операций телефона → модель (для замены ID)
PUSH_FIELD_MODELS = {
    'shop': Shop, 'product': Product, 'warehouse': Warehouse,
    'category': Category, 'salesperson': Salesperson,
}

# Справочные операции телефона: data['id'] — локальный id сущности на
# сервере дилера, перед реплеем меняем на центральный (client_uuid совпадает,
# но id мог быть выдан только на узле).
ENTITY_PUSH_ID_MODELS = {
    'shop_save': Shop,
    'shop_shelf_save': ShopShelf, 'shop_shelf_delete': ShopShelf,
    'shop_fridge_save': ShopFridge, 'shop_fridge_delete': ShopFridge,
}


def is_local():
    return settings.NODE_ROLE == 'local'


# ---------------------------------------------------------------- HTTP к центральному

class CentralError(Exception):
    def __init__(self, message, status_code=None, data=None):
        super().__init__(message)
        self.status_code = status_code
        self.data = data


def _http(method, path, body=None, token=None, timeout=30):
    url = f'{settings.CENTRAL_URL}{path}'
    data = None if body is None else json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header('Content-Type', 'application/json')
    req.add_header('Accept', 'application/json')
    if token:
        req.add_header('Authorization', f'Bearer {token}')
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
            return r.status, (json.loads(raw.decode('utf-8')) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            payload = json.loads(raw.decode('utf-8')) if raw else None
        except ValueError:
            payload = None
        return e.code, payload
    except (urllib.error.URLError, socket.timeout, TimeoutError, ConnectionError, OSError) as e:
        raise CentralError(f'Нет связи с центральным сервером: {getattr(e, "reason", e)}')


def central_login(username, password):
    code, data = _http('POST', '/api/token/', {'username': username, 'password': password}, timeout=20)
    if code != 200:
        raise CentralError('Неверный логин или пароль центрального сервера', code, data)
    user = (data or {}).get('user') or {}
    if user.get('role') != 'dealer':
        raise CentralError(f'Сервер дилера подключается только аккаунтом дилера (сейчас: {user.get("role")})')
    NodeState.put('tokens', {'access': data['access'], 'refresh': data['refresh']})
    NodeState.put('central_user', user)
    status['needs_login'] = False
    return user


def _refresh():
    tokens = NodeState.get('tokens') or {}
    if not tokens.get('refresh'):
        return False
    code, data = _http('POST', '/api/token/refresh/', {'refresh': tokens['refresh']}, timeout=20)
    if code != 200:
        return False
    NodeState.put('tokens', {'access': data['access'], 'refresh': data.get('refresh') or tokens['refresh']})
    return True


def _api(method, path, body=None, timeout=60):
    """Запрос к центральному с токеном дилера и автообновлением токена."""
    tokens = NodeState.get('tokens') or {}
    if not tokens.get('refresh'):
        status['needs_login'] = True
        raise CentralError('Нужно войти в центральный сервер (Синхронизация → Войти)')
    code, data = _http(method, path, body, tokens.get('access'), timeout)
    if code == 401:
        if not _refresh():
            status['needs_login'] = True
            raise CentralError('Сессия центрального сервера истекла. Войдите снова (Синхронизация → Войти)')
        code, data = _http(method, path, body, (NodeState.get('tokens') or {}).get('access'), timeout)
    return code, data


# ---------------------------------------------------------------- журнал

def _serializer_for(path):
    """(match, model, serializer_class) для пути API."""
    from .serializers import (
        AccountDepositSerializer, AccountWithdrawalSerializer, DealerExpenseSerializer,
    )
    try:
        match = resolve(path)
    except Resolver404:
        return None, None, None
    view_cls = getattr(match.func, 'cls', None) or getattr(match.func, 'view_class', None)
    ser = getattr(view_cls, 'serializer_class', None)
    if ser is None:
        by_path = {
            '/api/expenses/': DealerExpenseSerializer,
            '/api/account-withdrawals/': AccountWithdrawalSerializer,
            '/api/account-deposits/': AccountDepositSerializer,
        }
        for prefix, s in by_path.items():
            if path.startswith(prefix):
                ser = s
                break
    model = getattr(getattr(ser, 'Meta', None), 'model', None)
    return match, model, ser


def _title(method, model, path):
    action = {'POST': 'Создание', 'PUT': 'Изменение', 'PATCH': 'Изменение', 'DELETE': 'Удаление'}.get(method, method)
    name = model._meta.verbose_name if model else path
    return f'{action}: {name}'


def record_api(request, user, body, response):
    """Записать успешный запрос панели в журнал (вызывается из middleware)."""
    path = request.path
    match, model, ser = _serializer_for(path)
    created_id = None
    if request.method == 'POST':
        try:
            created_id = json.loads(response.content.decode('utf-8')).get('id')
        except (ValueError, AttributeError):
            created_id = None

    # Торговый работает в панели — на центральном операция выполнится от
    # аккаунта дилера, поэтому явно указываем торгового
    sp = Salesperson.objects.filter(user=user).first() if user else None
    if sp and isinstance(body, dict) and ser and 'salesperson' in ser().fields and not body.get('salesperson'):
        body = {**body, 'salesperson': sp.id}

    NodeJournal.objects.create(
        uuid=str(uuid_lib.uuid4()),
        kind='api',
        method=request.method,
        path=path,
        body=body if isinstance(body, dict) else {},
        title=_title(request.method, model, path),
        model_label=model._meta.label if (model and created_id) else '',
        local_id=created_id,
        username=getattr(user, 'username', '') or '',
    )
    if model and created_id:
        NodeIdMap.objects.update_or_create(
            model_label=model._meta.label, local_id=created_id, defaults={'central_id': None}
        )
    trigger()


def record_push(op, salesperson, title):
    """Операция телефона принята сервером дилера → в журнал для центрального."""
    data = dict(op.get('data') or {})
    if salesperson and not data.get('salesperson'):
        data['salesperson'] = salesperson.id
    NodeJournal.objects.create(
        uuid=str(op['uuid']),
        kind='push',
        body={'uuid': op['uuid'], 'type': op['type'], 'created_at': op.get('created_at'), 'data': data},
        title=title,
        username=getattr(getattr(salesperson, 'user', None), 'username', '') or '',
    )
    trigger()


class _Pending(Exception):
    """Зависит от объекта, который ещё не создан на центральном."""


class _DependsOnRejected(Exception):
    pass


def _map_id(model, value):
    if value in (None, ''):
        return value
    try:
        local_id = int(value)
    except (TypeError, ValueError):
        return value
    row = NodeIdMap.objects.filter(model_label=model._meta.label, local_id=local_id).first()
    if row is None:
        return value  # объект пришёл с центрального — ID совпадает
    if row.central_id is None:
        creator = NodeJournal.objects.filter(
            model_label=model._meta.label, local_id=local_id, method='POST').first()
        if creator and creator.status == 'rejected':
            raise _DependsOnRejected(f'{model._meta.verbose_name} #{local_id} не был создан на центральном сервере')
        raise _Pending()
    return row.central_id


def _translate_api(entry):
    match, model, ser = _serializer_for(entry.path)
    path = entry.path
    pk = match.kwargs.get('pk') if match else None
    if pk is not None and model is not None:
        new_pk = _map_id(model, pk)
        path = re.sub(rf'/{pk}/', f'/{new_pk}/', path, count=1)

    body = dict(entry.body or {})
    if ser is not None:
        for name, field in ser().fields.items():
            if name not in body or body[name] in (None, ''):
                continue
            if isinstance(field, drf_serializers.PrimaryKeyRelatedField):
                body[name] = _map_id(field.queryset.model, body[name])
            elif isinstance(field, drf_serializers.ManyRelatedField):
                rel_model = field.child_relation.queryset.model
                body[name] = [_map_id(rel_model, v) for v in (body[name] or [])]
    return path, body


def _translate_push(entry):
    op = json.loads(json.dumps(entry.body))
    data = op.get('data') or {}
    for name, model in PUSH_FIELD_MODELS.items():
        if data.get(name) not in (None, ''):
            data[name] = _map_id(model, data[name])
    entity_model = ENTITY_PUSH_ID_MODELS.get(op.get('type'))
    if entity_model is not None and data.get('id') not in (None, ''):
        data['id'] = _map_id(entity_model, data['id'])
    op['data'] = data
    return op


def _error_text(data):
    if isinstance(data, dict):
        parts = []
        for v in data.values():
            if isinstance(v, (list, tuple)):
                parts.extend(str(x) for x in v)
            elif isinstance(v, dict):
                parts.append(_error_text(v))
            else:
                parts.append(str(v))
        return '; '.join(p for p in parts if p) or 'Ошибка'
    if isinstance(data, list):
        return '; '.join(str(x) for x in data)
    return str(data or 'Ошибка')


def _mark(entry, state, error=''):
    entry.status = state
    entry.error = error
    if state == 'error':
        entry.attempts += 1
        if entry.attempts >= MAX_ATTEMPTS:
            entry.status = 'rejected'
            entry.error = f'{error} (после {MAX_ATTEMPTS} попыток)'
    entry.save(update_fields=['status', 'error', 'attempts'])


def _send_entry(entry):
    """True — можно продолжать, False — остановить отправку (нет связи/ошибка сервера)."""
    try:
        if entry.kind == 'push':
            op = _translate_push(entry)
            code, data = _api('POST', '/api/sync/push/', {'operations': [op]})
            if code >= 500 or not isinstance(data, dict):
                _mark(entry, 'error', f'Ошибка центрального сервера ({code})')
                return False
            if code >= 400:
                _mark(entry, 'rejected', _error_text(data))
                return True
            res = (data.get('results') or [{}])[0]
            st = res.get('status')
            if st in ('ok', 'duplicate'):
                _mark(entry, 'done')
            elif st == 'rejected':
                _mark(entry, 'rejected', _error_text(res.get('errors')))
            else:
                _mark(entry, 'error', _error_text(res.get('errors')))
                return False
            return True

        path, body = _translate_api(entry)
        code, data = _api('POST', '/api/sync/replay/', {
            'uuid': entry.uuid,
            'method': entry.method,
            'path': path,
            'body': body,
            'created_at': entry.created_at.isoformat(),
        })
        if code >= 500 or not isinstance(data, dict):
            _mark(entry, 'error', f'Ошибка центрального сервера ({code})')
            return False
        if code >= 400:
            _mark(entry, 'rejected', _error_text(data))
            return True
        inner = data.get('status_code') or 500
        payload = data.get('data')
        if 200 <= inner < 300 or (entry.method == 'DELETE' and inner == 404):
            if entry.method == 'POST' and entry.model_label and entry.local_id and isinstance(payload, dict):
                NodeIdMap.objects.filter(model_label=entry.model_label, local_id=entry.local_id) \
                    .update(central_id=payload.get('id'))
            _mark(entry, 'done')
            return True
        if inner >= 500:
            _mark(entry, 'error', _error_text(payload) or f'Ошибка центрального сервера ({inner})')
            return False
        _mark(entry, 'rejected', _error_text(payload))
        return True
    except _Pending:
        return False
    except _DependsOnRejected as e:
        _mark(entry, 'rejected', str(e))
        return True


def push_journal():
    for entry in NodeJournal.objects.filter(status__in=['pending', 'error']).order_by('id'):
        if not _send_entry(entry):
            return False
    return True


def pull_snapshot(force=False):
    from .node_snapshot import load_snapshot

    since = None if force else NodeState.get('version')
    path = '/api/sync/snapshot/' + (f'?since_version={since}' if since is not None else '')
    code, data = _api('GET', path, timeout=180)
    if code != 200 or not isinstance(data, dict):
        raise CentralError(f'Не удалось получить данные с центрального ({code}): {_error_text(data)}')
    if data.get('unchanged'):
        return False

    with write_lock:
        # За время загрузки в панели/с телефона могли появиться новые операции —
        # тогда сначала отправим их, а снимок возьмём в следующий раз
        if NodeJournal.objects.filter(status__in=['pending', 'error']).exists():
            return False
        load_snapshot(data['groups'], data['objects'])
        NodeState.put('version', data['version'])
        NodeState.put('snapshot_time', data.get('server_time'))
        NodeIdMap.objects.all().delete()
        NodeJournal.objects.filter(status='done').delete()
    return True


# ---------------------------------------------------------------- цикл

def run_cycle(force_snapshot=False):
    if not is_local():
        return
    if not _cycle_lock.acquire(timeout=180):
        return
    try:
        _run_cycle(force_snapshot)
    finally:
        _cycle_lock.release()


def _run_cycle(force_snapshot):
    status['last_attempt'] = timezone.now().isoformat()
    try:
        status['phase'] = 'checking'
        if not settings.CENTRAL_URL:
            raise CentralError('Не указан адрес центрального сервера (node_setup)')
        code, data = _http('GET', '/api/health/', timeout=8)
        if code != 200 or (data or {}).get('app') != 'tproekt':
            raise CentralError('По адресу центрального сервера отвечает не сервер приложения')
        status['reachable'] = True

        status['phase'] = 'sending'
        all_sent = push_journal()

        if all_sent:
            status['phase'] = 'receiving'
            pull_snapshot(force=force_snapshot)
            status['last_success'] = timezone.now().isoformat()
            status['last_error'] = None
    except CentralError as e:
        if 'Нет связи' in str(e):
            status['reachable'] = False
        status['last_error'] = str(e)
    except Exception as e:  # не останавливаем фоновый поток
        log.exception('Ошибка синхронизации сервера дилера')
        status['last_error'] = f'Ошибка синхронизации: {e}'
    finally:
        status['phase'] = 'idle'
        close_old_connections()


def _loop():
    while True:
        run_cycle()
        _trigger.wait(CYCLE_SECONDS)
        _trigger.clear()


def ensure_started():
    global _thread
    if not is_local() or (_thread and _thread.is_alive()):
        return
    with _thread_guard:
        if _thread and _thread.is_alive():
            return
        _thread = threading.Thread(target=_loop, name='dealer-node-sync', daemon=True)
        _thread.start()


def trigger():
    _trigger.set()


def lan_addresses():
    ips = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if not ip.startswith('127.'):
                ips.add(ip)
    except OSError:
        pass
    try:  # адрес, через который компьютер выходит в сеть
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith('127.'))
