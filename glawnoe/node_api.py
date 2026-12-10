"""
API синхронизации серверов дилеров.

Центральный сервер:
  POST /api/sync/replay/    — выполнить операцию, сделанную на сервере дилера (без дублей)
  GET  /api/sync/snapshot/  — все данные дилера для сервера дилера

Сервер дилера (для панели React):
  GET  /api/node/status/                 — состояние синхронизации
  POST /api/node/sync-now/               — синхронизировать сейчас
  POST /api/node/login/                  — войти в центральный сервер (пароль дилера)
  POST /api/node/journal/<id>/retry/     — повторить отклонённую операцию
  POST /api/node/journal/<id>/discard/   — убрать отклонённую операцию из журнала
"""
import json

from django.conf import settings
from django.db import transaction
from django.urls import Resolver404, resolve
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status as http
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.test import APIRequestFactory, force_authenticate

from . import node_sync
from .api_endpoints import get_dealer_for_user, get_role
from .models import (
    AccountDeposit, AccountWithdrawal, DataVersion, DealerExpense, Delivery, FactoryPayment,
    NodeJournal, NodeState, ReturnDelivery, SalespersonDealerPayment, ShopBalance, ShopDelivery,
    ShopPayment, ShopReturn, SyncReceipt, VehicleDelivery, VehicleReturn,
)

REPLAY_FORBIDDEN = ('/api/token', '/api/sync/', '/api/node/', '/api/users/', '/api/audit-logs/')

# Модель → поле даты операции (ставим время, когда операцию сделали на сервере дилера)
OPERATION_DATE_FIELDS = {
    ShopDelivery: 'sent_at', ShopReturn: 'sent_at', ShopPayment: 'payment_date',
    VehicleDelivery: 'date_sent', VehicleReturn: 'date_returned',
    SalespersonDealerPayment: 'payment_date', Delivery: 'sent_at', ReturnDelivery: 'sent_at',
    FactoryPayment: 'payment_date', DealerExpense: 'expense_date',
    AccountWithdrawal: 'withdrawal_date', AccountDeposit: 'deposit_date',
}


def _jsonable(data):
    return json.loads(JSONRenderer().render(data).decode('utf-8')) if data is not None else None


def _apply_operation_date(model, pk, created_at):
    field = OPERATION_DATE_FIELDS.get(model)
    if not field or not created_at:
        return
    dt = parse_datetime(str(created_at))
    if dt is None:
        return
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt)
    if dt > timezone.now():
        return
    value = timezone.localtime(dt).date() if field == 'date_returned' else dt
    model.objects.filter(pk=pk).update(**{field: value})
    obj = model.objects.filter(pk=pk).first()
    shop = getattr(obj, 'shop', None)
    if shop is not None:
        ShopBalance.refresh_for_shop(shop, dealer=obj.dealer, salesperson=getattr(obj, 'salesperson', None),
                                     on_date=dt)


# ---------------------------------------------------------------- центральный сервер

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def sync_replay(request):
    """Выполнить операцию панели сервера дилера так, как будто она сделана здесь.

    Тот же ViewSet, те же проверки и расчёты. Повтор с тем же uuid возвращает
    сохранённый ответ и ничего не создаёт второй раз.
    """
    if get_role(request.user) not in ('dealer', 'admin'):
        return Response({'detail': 'Только для дилера'}, status=http.HTTP_403_FORBIDDEN)

    uuid = str(request.data.get('uuid') or '')
    method = str(request.data.get('method') or '').upper()
    path = str(request.data.get('path') or '')
    body = request.data.get('body') or {}
    created_at = request.data.get('created_at')

    if not uuid or method not in ('POST', 'PUT', 'PATCH', 'DELETE'):
        return Response({'detail': 'Неверная операция'}, status=http.HTTP_400_BAD_REQUEST)
    if not path.startswith('/api/') or path.startswith(REPLAY_FORBIDDEN):
        return Response({'detail': f'Операция недоступна для синхронизации: {path}'},
                        status=http.HTTP_400_BAD_REQUEST)

    receipt = SyncReceipt.objects.filter(uuid=uuid).first()
    if receipt:
        return Response({'status_code': receipt.status_code, 'data': receipt.response, 'duplicate': True})

    try:
        match = resolve(path)
    except Resolver404:
        return Response({'status_code': 404, 'data': {'detail': 'Не найдено'}})

    factory = APIRequestFactory()
    inner = getattr(factory, method.lower())(path, data=body, format='json')
    force_authenticate(inner, user=request.user)

    with transaction.atomic():
        response = match.func(inner, *match.args, **match.kwargs)
        if hasattr(response, 'render'):
            response.render()
        code = response.status_code
        data = _jsonable(getattr(response, 'data', None))
        if code >= 300:
            transaction.set_rollback(True)

    if method == 'POST' and 200 <= code < 300 and isinstance(data, dict) and data.get('id'):
        view_cls = getattr(match.func, 'cls', None) or getattr(match.func, 'view_class', None)
        ser = getattr(view_cls, 'serializer_class', None)
        model = getattr(getattr(ser, 'Meta', None), 'model', None)
        if model is None:
            model = {'/api/expenses/': DealerExpense, '/api/account-withdrawals/': AccountWithdrawal,
                     '/api/account-deposits/': AccountDeposit}.get(path)
        if model is not None:
            _apply_operation_date(model, data['id'], created_at)

    if code < 500:
        SyncReceipt.objects.create(uuid=uuid, status_code=code, response=data if data is not None else {})
    return Response({'status_code': code, 'data': data})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sync_snapshot(request):
    """Все данные дилера. ?since_version=N — если ничего не менялось, короткий ответ."""
    from .node_snapshot import build_snapshot

    if get_role(request.user) != 'dealer':
        return Response({'detail': 'Только для аккаунта дилера'}, status=http.HTTP_403_FORBIDDEN)
    dealer = get_dealer_for_user(request.user)
    if not dealer:
        return Response({'detail': 'Дилер не найден'}, status=http.HTTP_404_NOT_FOUND)

    version = DataVersion.current()
    since = request.query_params.get('since_version')
    if since not in (None, '') and str(since) == str(version):
        return Response({'unchanged': True, 'version': version})

    groups, objects = build_snapshot(dealer)
    return Response({
        'version': version,
        'server_time': timezone.now().isoformat(),
        'dealer_id': dealer.id,
        'groups': groups,
        'objects': objects,
    })


# ---------------------------------------------------------------- сервер дилера

def _journal_row(e):
    return {
        'id': e.id, 'title': e.title or e.path, 'kind': e.kind, 'status': e.status,
        'error': e.error, 'created_at': e.created_at.isoformat(), 'username': e.username,
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def node_status(request):
    return Response(_status_payload(request))


def _status_payload(request):
    if not node_sync.is_local():
        return {'role': 'central'}
    node_sync.ensure_started()
    pending = NodeJournal.objects.filter(status__in=['pending', 'error'])
    rejected = NodeJournal.objects.filter(status='rejected').order_by('-id')[:50]
    central_user = NodeState.get('central_user') or {}
    return {
        'role': 'local',
        'central_url': settings.CENTRAL_URL,
        'central_user': central_user.get('username'),
        'port': request.get_port(),
        'lan_addresses': node_sync.lan_addresses(),
        'snapshot_time': NodeState.get('snapshot_time'),
        'pending_count': pending.count(),
        'pending': [_journal_row(e) for e in pending.order_by('id')[:50]],
        'rejected': [_journal_row(e) for e in rejected],
        **node_sync.status,
    }


def _dealer_only(request):
    if not node_sync.is_local():
        return Response({'detail': 'Это не сервер дилера'}, status=http.HTTP_400_BAD_REQUEST)
    if get_role(request.user) not in ('dealer', 'admin'):
        return Response({'detail': 'Только для дилера'}, status=http.HTTP_403_FORBIDDEN)
    return None


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def node_sync_now(request):
    denied = _dealer_only(request)
    if denied:
        return denied
    node_sync.run_cycle(force_snapshot=bool(request.data.get('full')))
    return Response(_status_payload(request))


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def node_login(request):
    denied = _dealer_only(request)
    if denied:
        return denied
    username = request.data.get('username') or (NodeState.get('central_user') or {}).get('username') \
        or settings.NODE_CONFIG.get('username') or request.user.username
    password = request.data.get('password') or ''
    try:
        node_sync.central_login(username, password)
    except node_sync.CentralError as e:
        return Response({'detail': str(e)}, status=http.HTTP_400_BAD_REQUEST)
    node_sync.trigger()
    return Response({'ok': True})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def node_journal_action(request, pk, action):
    denied = _dealer_only(request)
    if denied:
        return denied
    entry = NodeJournal.objects.filter(pk=pk, status='rejected').first()
    if not entry:
        return Response({'detail': 'Не найдено'}, status=http.HTTP_404_NOT_FOUND)
    if action == 'retry':
        entry.status, entry.error, entry.attempts = 'pending', '', 0
        entry.save(update_fields=['status', 'error', 'attempts'])
        node_sync.trigger()
    elif action == 'discard':
        entry.delete()
        node_sync.trigger()
    else:
        return Response({'detail': 'Неизвестное действие'}, status=http.HTTP_400_BAD_REQUEST)
    return Response({'ok': True})
