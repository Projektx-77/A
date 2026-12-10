"""
Синхронизация мобильного приложения (Flutter) с Django.

Телефон работает оффлайн: каждая операция сохраняется в SQLite с уникальным
UUID и временем, когда её сделали. Когда появляется связь с сервером,
телефон отправляет очередь сюда (/api/sync/push/) и забирает свежие
справочники и остатки (/api/sync/pull/).

Повторная отправка той же операции (обрыв связи после сохранения на сервере)
не создаёт дубль: по client_uuid возвращается уже сохранённая запись.
"""
import datetime
from decimal import Decimal

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import ValidationError as DRFValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from .api_endpoints import (
    ShopDeliveryViewSet, ShopReturnViewSet, ShopPaymentViewSet,
    VehicleDeliveryViewSet, VehicleReturnViewSet, SalespersonDealerPaymentViewSet,
    format_django_validation_error, get_role, get_salesperson_for_user,
    get_driver_for_salesperson, get_dealer_for_user,
)
from . import node_sync
from .models import (
    Category, Product, Shop, ShopShelf, ShopFridge, Salesperson, SyncReceipt,
    Warehouse, WarehouseProduct, VehicleProduct, Vehicle,
    ShopDelivery, ShopReturn, ShopPayment, VehicleDelivery, VehicleReturn,
    SalespersonDealerPayment, SalespersonMoney,
)
from .serializers import (
    CategorySerializer, ProductSerializer, ShopSerializer, ShopShelfSerializer,
    ShopFridgeSerializer, WarehouseSerializer,
    WarehouseProductSerializer, VehicleProductSerializer,
    ShopDeliverySerializer, ShopReturnSerializer, ShopPaymentSerializer,
    VehicleDeliverySerializer, VehicleReturnSerializer, SalespersonDealerPaymentSerializer,
)

SERVER_APP_ID = 'tproekt'

# type -> (ViewSet, Model, поле даты операции, поле только дата?)
OPERATION_TYPES = {
    'shop_delivery': (ShopDeliveryViewSet, ShopDelivery, 'sent_at', False),
    'shop_return': (ShopReturnViewSet, ShopReturn, 'sent_at', False),
    'shop_payment': (ShopPaymentViewSet, ShopPayment, 'payment_date', False),
    'vehicle_delivery': (VehicleDeliveryViewSet, VehicleDelivery, 'date_sent', False),
    'vehicle_return': (VehicleReturnViewSet, VehicleReturn, 'date_returned', True),
    'dealer_payment': (SalespersonDealerPaymentViewSet, SalespersonDealerPayment, 'payment_date', False),
}

# Справочные операции телефона: магазины, полки, холодильники.
# Не «операции» в смысле товара/денег — upsert/delete по client_uuid, идемпотентны.
ENTITY_OPS = {
    'shop_save', 'shop_shelf_save', 'shop_shelf_delete',
    'shop_fridge_save', 'shop_fridge_delete',
}

# type -> (Model, Serializer, «сохранять» или «удалять»)
ENTITY_SAVE = {
    'shop_shelf_save': (ShopShelf, ShopShelfSerializer),
    'shop_fridge_save': (ShopFridge, ShopFridgeSerializer),
}
ENTITY_DELETE = {
    'shop_shelf_delete': ShopShelf,
    'shop_fridge_delete': ShopFridge,
}

ENTITY_TITLES = {
    'shop_save': 'Магазин',
    'shop_shelf_save': 'Полка',
    'shop_shelf_delete': 'Удаление полки',
    'shop_fridge_save': 'Холодильник',
    'shop_fridge_delete': 'Удаление холодильника',
}

# Сколько времени «из будущего» допускаем из-за неточных часов телефона
MAX_CLOCK_SKEW = datetime.timedelta(minutes=10)


@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """Проверка, что по этому адресу работает именно наш сервер."""
    return Response({
        'status': 'ok',
        'app': SERVER_APP_ID,
        'server_time': timezone.now().isoformat(),
    })


def _parse_client_time(value, date_only):
    """Время операции с телефона. Если его нет или оно в будущем — текущее время."""
    now = timezone.now()
    dt = parse_datetime(value) if isinstance(value, str) else None
    if dt is None:
        dt = now
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    if dt > now + MAX_CLOCK_SKEW:
        dt = now
    return timezone.localtime(dt).date() if date_only else dt


def _flatten_errors(detail):
    """DRF/Django ошибки -> {поле: [сообщения]}."""
    if isinstance(detail, dict):
        return {str(k): [str(m) for m in (v if isinstance(v, (list, tuple)) else [v])] for k, v in detail.items()}
    if isinstance(detail, (list, tuple)):
        return {'detail': [str(m) for m in detail]}
    return {'detail': [str(detail)]}


def _existing_result(model, uuid):
    obj = model.objects.filter(client_uuid=uuid).first()
    if not obj:
        return None
    return {
        'uuid': uuid,
        'status': 'duplicate',
        'server_id': obj.pk,
        'total_price': str(getattr(obj, 'total_price', '') or ''),
    }


def _resolve_shop_ref(data):
    """data['shop'] может быть id (int) или client_uuid магазина, созданного
    оффлайн (str). Возвращает (data, ошибка_или_None)."""
    ref = data.get('shop')
    if isinstance(ref, str) and ref:
        shop = Shop.objects.filter(client_uuid=ref).first()
        if shop is None:
            return data, {'shop': ['Магазин не найден на сервере. Дождитесь синхронизации магазина']}
        data = {**data, 'shop': shop.pk}
    return data, None


def _entity_actor(request, data):
    """(salesperson, dealer) для справочной операции.

    Телефон торгового → его Salesperson. Реплей с сервера дилера → аккаунт
    дилера + salesperson из data (record_push его добавляет)."""
    role = get_role(request.user)
    if role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        return sp, (sp.dealer if sp else None)
    dealer = get_dealer_for_user(request.user) if role in ('dealer', 'admin') else None
    sp = None
    sp_id = data.get('salesperson')
    if sp_id not in (None, ''):
        sp = Salesperson.objects.filter(pk=sp_id).first()
    return sp, dealer


def _owns_shop(shop, sp, dealer):
    if sp is not None:
        return shop.salesperson_id == sp.id
    if dealer is not None:
        return shop.dealer_id == dealer.id
    return False


def _entity_result(uuid, result_status, server_id=None, errors=None, extra=None):
    r = {'uuid': uuid, 'status': result_status, 'server_id': server_id, 'total_price': ''}
    if errors:
        r['errors'] = errors
    if extra:
        r['extra'] = extra
    return r


def _entity_dedup(uuid):
    """Эта справочная операция уже выполнялась? Ответ берём из SyncReceipt —
    он общий для sync_push и sync_replay, uuid уникален."""
    receipt = SyncReceipt.objects.filter(uuid=uuid).first()
    if receipt:
        return (receipt.response or {}).get('result')
    return None


def _entity_finish(uuid, result):
    SyncReceipt.objects.create(uuid=uuid, status_code=200, response={'result': result})
    return result


def _find_entity(model, data):
    cu = str(data.get('client_uuid') or '').strip()
    if cu:
        obj = model.objects.filter(client_uuid=cu).first()
        if obj:
            return obj
    if data.get('id') not in (None, ''):
        return model.objects.filter(pk=data.get('id')).first()
    return None


def _process_shop_save(request, op, uuid):
    data = dict(op.get('data') or {})
    sp, dealer = _entity_actor(request, data)
    client_uuid = str(data.get('client_uuid') or '').strip() or None
    shop = _find_entity(Shop, data)

    if shop is not None and not _owns_shop(shop, sp, dealer):
        return _entity_result(uuid, 'rejected',
                              errors={'shop': ['Нет доступа к этому магазину']})

    if shop is None:
        if sp is None:
            return _entity_result(uuid, 'rejected',
                                  errors={'salesperson': ['Не указан торговый представитель']})
        payload = {k: data[k] for k in
                   ('name', 'owner_name', 'phone', 'coa_code', 'location', 'initial_debt') if k in data}
        serializer = ShopSerializer(data=payload)
        try:
            serializer.is_valid(raise_exception=True)
            shop = serializer.save(salesperson=sp, dealer=dealer or sp.dealer,
                                   client_uuid=client_uuid)
        except DRFValidationError as e:
            return _entity_result(uuid, 'rejected', errors=_flatten_errors(e.detail))
        except DjangoValidationError as e:
            return _entity_result(uuid, 'rejected', errors=format_django_validation_error(e))
    else:
        payload = {k: data[k] for k in
                   ('name', 'owner_name', 'phone', 'coa_code', 'location', 'initial_debt')
                   if k in data and data[k] is not None}
        serializer = ShopSerializer(shop, data=payload, partial=True)
        try:
            serializer.is_valid(raise_exception=True)
            shop = serializer.save()
        except DRFValidationError as e:
            return _entity_result(uuid, 'rejected', errors=_flatten_errors(e.detail))
        except DjangoValidationError as e:
            return _entity_result(uuid, 'rejected', errors=format_django_validation_error(e))

    return _entity_result(uuid, 'ok', server_id=shop.pk,
                          extra={'client_uuid': shop.client_uuid, 'coa_code': shop.coa_code})


def _process_equipment_save(request, op, uuid, model, serializer_cls):
    data = dict(op.get('data') or {})
    data, err = _resolve_shop_ref(data)
    if err:
        return _entity_result(uuid, 'rejected', errors=err)
    sp, dealer = _entity_actor(request, data)
    try:
        shop = Shop.objects.get(pk=data['shop'])
    except (Shop.DoesNotExist, KeyError, ValueError, TypeError):
        return _entity_result(uuid, 'rejected', errors={'shop': ['Магазин не найден']})
    if not _owns_shop(shop, sp, dealer):
        return _entity_result(uuid, 'rejected',
                              errors={'shop': ['Нет доступа к этому магазину']})

    obj = _find_entity(model, data)
    if obj is not None and obj.shop_id != shop.pk:
        return _entity_result(uuid, 'rejected',
                              errors={'shop': ['Объект привязан к другому магазину']})

    fields = ('name', 'quantity', 'description') if model is ShopFridge else ('name', 'quantity')
    payload = {k: data[k] for k in fields if k in data}
    payload['shop'] = shop.pk
    client_uuid = str(data.get('client_uuid') or '').strip() or (obj.client_uuid if obj else None)

    serializer = serializer_cls(obj, data=payload, partial=obj is not None) if obj \
        else serializer_cls(data=payload)
    try:
        serializer.is_valid(raise_exception=True)
        obj = serializer.save(client_uuid=client_uuid)
    except DRFValidationError as e:
        return _entity_result(uuid, 'rejected', errors=_flatten_errors(e.detail))
    except DjangoValidationError as e:
        return _entity_result(uuid, 'rejected', errors=format_django_validation_error(e))

    return _entity_result(uuid, 'ok', server_id=obj.pk,
                          extra={'client_uuid': obj.client_uuid})


def _process_equipment_delete(request, op, uuid, model):
    data = dict(op.get('data') or {})
    obj = _find_entity(model, data)
    if obj is None:
        # Уже удалено (повтор) — считаем успешным
        return _entity_result(uuid, 'ok')
    sp, dealer = _entity_actor(request, data)
    if not _owns_shop(obj.shop, sp, dealer):
        return _entity_result(uuid, 'rejected',
                              errors={'detail': ['Нет доступа к этому магазину']})
    obj.delete()
    return _entity_result(uuid, 'ok')


def _process_entity_op(request, op):
    uuid = str(op.get('uuid') or '').strip()
    op_type = op.get('type')
    if not uuid or len(uuid) > 64:
        return {'uuid': uuid, 'status': 'rejected', 'errors': {'uuid': ['Нет uuid операции']}}

    existing = _entity_dedup(uuid)
    if existing:
        return existing

    if op_type == 'shop_save':
        result = _process_shop_save(request, op, uuid)
    elif op_type in ENTITY_SAVE:
        result = _process_equipment_save(request, op, uuid, *ENTITY_SAVE[op_type])
    elif op_type in ENTITY_DELETE:
        result = _process_equipment_delete(request, op, uuid, ENTITY_DELETE[op_type])
    else:
        return {'uuid': uuid, 'status': 'rejected', 'errors': {'type': [f'Неизвестный тип: {op_type}']}}

    if node_sync.is_local() and result.get('status') == 'ok':
        # сервер дилера: в журнал для центрального (record_push добавит
        # salesperson — на центральном операция выполняется от аккаунта дилера)
        sp, _ = _entity_actor(request, op.get('data') or {})
        node_sync.record_push(op, sp, f'Телефон: {ENTITY_TITLES.get(op_type, op_type)}')
    return _entity_finish(uuid, result)


def _process_operation(request, op, salesperson):
    uuid = str(op.get('uuid') or '').strip()
    op_type = op.get('type')
    data = dict(op.get('data') or {})

    if op_type in ENTITY_OPS:
        return _process_entity_op(request, op)

    if not uuid or len(uuid) > 64:
        return {'uuid': uuid, 'status': 'rejected', 'errors': {'uuid': ['Нет uuid операции']}}
    if op_type not in OPERATION_TYPES:
        return {'uuid': uuid, 'status': 'rejected', 'errors': {'type': [f'Неизвестный тип: {op_type}']}}

    # Магазин, созданный на телефоне оффлайн, приходит как client_uuid —
    # заменяем на id (на этом сервере он уже есть: операции идут по порядку)
    data, shop_err = _resolve_shop_ref(data)
    if shop_err:
        return {'uuid': uuid, 'status': 'rejected', 'errors': shop_err}

    viewset_cls, model, date_field, date_only = OPERATION_TYPES[op_type]

    existing = _existing_result(model, uuid)
    if existing:
        return existing

    # Торговый может проводить операции только по своим магазинам
    if salesperson and data.get('shop'):
        if not Shop.objects.filter(pk=data.get('shop'), salesperson=salesperson).exists():
            return {'uuid': uuid, 'status': 'rejected',
                    'errors': {'shop': ['Магазин не закреплён за этим торговым']}}

    viewset = viewset_cls(request=request, format_kwarg=None, action='create', kwargs={})
    serializer = viewset.get_serializer(data=data)

    sync_extra = {
        'client_uuid': uuid,
        date_field: _parse_client_time(op.get('created_at'), date_only),
    }
    original_save = serializer.save

    def save_with_sync_fields(**kwargs):
        kwargs.update(sync_extra)
        return original_save(**kwargs)

    serializer.save = save_with_sync_fields

    try:
        with transaction.atomic():
            serializer.is_valid(raise_exception=True)
            viewset.perform_create(serializer)
    except DRFValidationError as e:
        return {'uuid': uuid, 'status': 'rejected', 'errors': _flatten_errors(e.detail)}
    except DjangoValidationError as e:
        return {'uuid': uuid, 'status': 'rejected', 'errors': format_django_validation_error(e)}
    except IntegrityError:
        # Параллельная отправка той же операции — запись уже есть
        existing = _existing_result(model, uuid)
        if existing:
            return existing
        raise

    obj = serializer.instance
    if node_sync.is_local():
        # сервер дилера: переслать на центральный, когда будет интернет
        node_sync.record_push(op, salesperson, f'Телефон: {model._meta.verbose_name} — {obj}')
    return {
        'uuid': uuid,
        'status': 'ok',
        'server_id': obj.pk,
        'total_price': str(getattr(obj, 'total_price', '') or ''),
    }


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def sync_push(request):
    """
    Принимает очередь операций с телефона.

    {"device_id": "...", "operations": [
        {"uuid": "...", "type": "shop_delivery", "created_at": "2026-09-29T10:15:00+05:00",
         "data": {"shop": 1, "product": 2, "units_count": 5, ...}}
    ]}

    Ответ по каждой операции: ok | duplicate (уже была) | rejected (ошибка данных,
    повтор не поможет) | error (временная ошибка сервера, телефон повторит позже).
    """
    operations = request.data.get('operations') or []
    if not isinstance(operations, list):
        return Response({'detail': 'operations должен быть списком'}, status=status.HTTP_400_BAD_REQUEST)

    salesperson = get_salesperson_for_user(request.user) if get_role(request.user) == 'salesperson' else None

    results = []
    for op in operations:
        try:
            results.append(_process_operation(request, op, salesperson))
        except Exception as e:  # временная ошибка — телефон повторит отправку
            results.append({'uuid': str(op.get('uuid') or ''), 'status': 'error', 'errors': {'detail': [str(e)]}})

    return Response({'results': results, 'server_time': timezone.now().isoformat()})


def _shop_balances(shops):
    """Баланс магазина: + долг магазина, − переплата (как ShopBalance.current_balance)."""
    ids = [s.pk for s in shops]

    def by_shop(qs, field):
        return {r['shop_id']: r['s'] or Decimal('0') for r in qs.values('shop_id').annotate(s=Sum(field))}

    deliveries = by_shop(ShopDelivery.objects.filter(shop_id__in=ids), 'total_price')
    returns = by_shop(ShopReturn.objects.filter(shop_id__in=ids), 'total_price')
    payments = by_shop(ShopPayment.objects.filter(shop_id__in=ids), 'amount')
    return {
        s.pk: (s.initial_debt or Decimal('0')) + deliveries.get(s.pk, 0) - returns.get(s.pk, 0) - payments.get(s.pk, 0)
        for s in shops
    }


def _with_uuid(serializer_cls, qs):
    items = []
    for obj in qs:
        row = serializer_cls(obj).data
        row['client_uuid'] = obj.client_uuid
        items.append(row)
    return items


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def sync_pull(request):
    """Всё, что нужно телефону торгового для работы оффлайн."""
    if get_role(request.user) != 'salesperson':
        return Response({'detail': 'Мобильное приложение доступно только торговым'}, status=status.HTTP_403_FORBIDDEN)

    sp = get_salesperson_for_user(request.user)
    if not sp:
        return Response({'detail': 'Торговый не найден'}, status=status.HTTP_404_NOT_FOUND)

    try:
        days = max(1, min(int(request.query_params.get('days', 7)), 60))
    except ValueError:
        days = 7

    dealer = sp.dealer
    driver = get_driver_for_salesperson(sp)
    vehicle = Vehicle.objects.filter(salesperson=sp).first()

    products = Product.objects.select_related('category').order_by('name')
    product_rows = []
    for p in products:
        row = ProductSerializer(p).data
        row.pop('image', None)
        product_rows.append(row)

    shops = list(Shop.objects.filter(salesperson=sp).order_by('name'))
    balances = _shop_balances(shops)
    shop_rows = []
    for s in shops:
        row = ShopSerializer(s).data
        row['balance'] = str(balances.get(s.pk, Decimal('0')))
        shop_rows.append(row)

    vehicle_stock = VehicleProduct.objects.select_related('product', 'product__category', 'driver', 'salesperson', 'dealer')
    vehicle_stock = vehicle_stock.filter(driver=driver) if driver else vehicle_stock.filter(salesperson=sp)

    warehouse_stock = WarehouseProduct.objects.select_related('product', 'product__category', 'warehouse', 'dealer').filter(dealer=dealer)

    money = SalespersonMoney.objects.filter(salesperson=sp).first()

    since = timezone.now() - datetime.timedelta(days=days)
    since_date = timezone.localdate() - datetime.timedelta(days=days)

    return Response({
        'app': SERVER_APP_ID,
        'server_time': timezone.now().isoformat(),
        'today': timezone.localdate().isoformat(),
        'me': {
            'user_id': request.user.id,
            'username': request.user.username,
            'salesperson': {'id': sp.id, 'name': sp.name, 'phone': sp.phone},
            'dealer': {'id': dealer.id, 'name': dealer.name} if dealer else None,
            'driver': {'id': driver.id, 'name': driver.name} if driver else None,
            'vehicle': {'id': vehicle.id, 'license_plate': vehicle.license_plate} if vehicle else None,
        },
        'money': {
            'cash': str(money.cash_amount if money else 0),
            'card': str(money.card_amount if money else 0),
            'bank': str(money.bank_amount if money else 0),
        },
        'categories': CategorySerializer(Category.objects.order_by('name'), many=True).data,
        'products': product_rows,
        'shops': shop_rows,
        'warehouses': WarehouseSerializer(Warehouse.objects.filter(dealer=dealer), many=True).data,
        'warehouse_stock': WarehouseProductSerializer(warehouse_stock, many=True).data,
        'vehicle_stock': VehicleProductSerializer(vehicle_stock, many=True).data,
        'shop_shelves': ShopShelfSerializer(
            ShopShelf.objects.filter(shop__salesperson=sp).select_related('shop'), many=True).data,
        'shop_fridges': ShopFridgeSerializer(
            ShopFridge.objects.filter(shop__salesperson=sp).select_related('shop'), many=True).data,
        'operations': {
            'shop_delivery': _with_uuid(ShopDeliverySerializer, ShopDelivery.objects.select_related('shop', 'product', 'driver', 'dealer', 'salesperson').filter(salesperson=sp, sent_at__gte=since)),
            'shop_return': _with_uuid(ShopReturnSerializer, ShopReturn.objects.select_related('shop', 'product', 'driver', 'dealer', 'salesperson').filter(salesperson=sp, sent_at__gte=since)),
            'shop_payment': _with_uuid(ShopPaymentSerializer, ShopPayment.objects.select_related('shop', 'dealer', 'salesperson').filter(salesperson=sp, payment_date__gte=since)),
            'vehicle_delivery': _with_uuid(VehicleDeliverySerializer, VehicleDelivery.objects.select_related('warehouse', 'product', 'category', 'driver', 'dealer', 'salesperson', 'vehicle').filter(salesperson=sp, date_sent__gte=since)),
            'vehicle_return': _with_uuid(VehicleReturnSerializer, VehicleReturn.objects.select_related('warehouse', 'product', 'driver', 'dealer', 'salesperson').filter(salesperson=sp, date_returned__gte=since_date)),
            'dealer_payment': _with_uuid(SalespersonDealerPaymentSerializer, SalespersonDealerPayment.objects.select_related('dealer', 'salesperson').filter(salesperson=sp, payment_date__gte=since)),
        },
    })
