"""
Снимок данных одного дилера.

Центральный сервер собирает все данные дилера (справочники, остатки, операции,
деньги, долги, пользователей его команды). Сервер дилера заменяет ими свою базу.
Все остатки/балансы в снимке уже посчитаны центральным сервером той же логикой.
"""
from django.contrib.admin.models import LogEntry
from django.contrib.auth.models import Group, User
from django.core import serializers
from django.db import connection, transaction

from .models import (
    AccountDeposit, AccountWithdrawal, AuditLog, Category, Dealer, DealerBalanceReport,
    DealerBalanceSetting, DealerExpense, DealerMinus, DealerMoney, DealerTradeStatistics,
    Debt, Delivery, Driver, ExpenseType, FactoryDebt, FactoryPayment, PaymentLog, Product,
    ReturnDelivery, Salesperson, SalespersonDealerPayment, SalespersonDebt, SalespersonMoney,
    Security, Shop, ShopBalance, ShopDelivery, ShopFridge, ShopLog, ShopPayment, ShopReturn,
    ShopShelf, Vehicle, VehicleDelivery, VehicleProduct, VehicleReturn, Warehouse, WarehouseProduct,
)

# Модели в порядке загрузки (сначала те, на кого ссылаются)
GLOBAL_MODELS = [Category, ExpenseType, Product]
DEALER_MODELS = [
    DealerBalanceSetting, Salesperson, Driver, Warehouse, Vehicle, Shop,
    Delivery, FactoryDebt, ReturnDelivery, FactoryPayment,
    WarehouseProduct, VehicleProduct, VehicleDelivery, VehicleReturn,
    ShopDelivery, ShopReturn, ShopLog, ShopPayment, SalespersonDealerPayment,
    DealerMoney, SalespersonMoney, Debt, PaymentLog,
    DealerExpense, AccountWithdrawal, AccountDeposit,
    DealerBalanceReport, DealerTradeStatistics, ShopBalance, DealerMinus,
]
SHOP_SCOPED = [ShopShelf, ShopFridge]


def _dealer_querysets(dealer):
    user_ids = {dealer.user_id}
    user_ids |= set(Salesperson.objects.filter(dealer=dealer).values_list('user_id', flat=True))
    user_ids |= set(Driver.objects.filter(dealer=dealer).values_list('user_id', flat=True))
    user_ids.discard(None)

    qs = [
        User.objects.filter(pk__in=user_ids),
        Security.objects.filter(user_id__in=user_ids),
        Dealer.objects.filter(pk=dealer.pk),
    ]
    qs += [m.objects.all() for m in GLOBAL_MODELS]
    qs += [m.objects.filter(dealer=dealer) for m in DEALER_MODELS]
    qs += [m.objects.filter(shop__dealer=dealer) for m in SHOP_SCOPED]
    qs.append(SalespersonDebt.objects.filter(salesperson__dealer=dealer))
    return qs


def build_snapshot(dealer):
    """Центральный сервер: JSON-строки групп и объектов дилера."""
    groups = serializers.serialize(
        'json', Group.objects.all(), use_natural_foreign_keys=True, use_natural_primary_keys=True
    )
    objects = []
    for qs in _dealer_querysets(dealer):
        objects.extend(qs.order_by('pk'))
    data = serializers.serialize('json', objects, use_natural_foreign_keys=True)
    return groups, data


def _tables_to_clear():
    models = [User, Security, Dealer] + GLOBAL_MODELS + DEALER_MODELS + SHOP_SCOPED + [SalespersonDebt]
    tables = [m._meta.db_table for m in models]
    tables += [
        User.groups.through._meta.db_table,
        User.user_permissions.through._meta.db_table,
        Group.permissions.through._meta.db_table,
        Group._meta.db_table,
        LogEntry._meta.db_table,
        AuditLog._meta.db_table,
        'django_session',
    ]
    return tables


def load_snapshot(groups_json, objects_json):
    """Сервер дилера: заменить свои данные снимком центрального сервера.

    Внутри одной транзакции: удалить всё и загрузить заново. Внешние ключи в
    SQLite проверяются при COMMIT, поэтому порядок удаления не важен.
    save() моделей не вызывается (raw) — остатки не пересчитываются повторно.
    """
    with transaction.atomic():
        with connection.cursor() as c:
            for table in _tables_to_clear():
                c.execute(f'DELETE FROM "{table}"')
        for obj in serializers.deserialize('json', groups_json):
            obj.save()
        for obj in serializers.deserialize('json', objects_json, handle_forward_references=True):
            obj.save()
            if obj.deferred_fields:
                obj.save_deferred_fields()
