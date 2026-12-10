from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from decimal import Decimal
from django.db.models import Sum, DateField
from datetime import date, timedelta
from django.utils import timezone
from .models import (
    Dealer, Salesperson, Driver, Warehouse, Product, Shop,
    Delivery, Vehicle, VehicleDelivery, ShopDelivery,
    VehicleReturn,FactoryDebt,
    WarehouseProduct, VehicleProduct,Category,ReturnDelivery,
    ShopReturn,ShopLog,Security,DealerMoney,SalespersonMoney,SalespersonDealerPayment,DealerBalanceSetting,DealerBalanceReport,Debt, PaymentLog, SalespersonDebt,ShopPayment,FactoryPayment,
    DealerTradeStatistics,ShopBalance,DealerMinus,
    ShopShelf, ShopFridge,
    ExpenseType,DealerExpense,AccountWithdrawal,AccountDeposit,
    AuditLog,
)


# Миксин для ограничения доступа на основе роли пользователя
class RoleBasedAccessMixin:
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        
        if not request.user.is_authenticated:
            return qs
            
        # Если пользователь - суперпользователь или админ, показываем всё
        if request.user.is_superuser:
            return qs
            
        # Проверяем роль пользователя
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            # Роль admin имеет полные права
            if role == 'admin':
                return qs
            
            # Диллер видит только свои данные
            if role == 'dealer':
                # Проверяем, есть ли у дилера связанный объект Dealer
                if hasattr(request.user, 'dealer'):
                    dealer = request.user.dealer

                    # Для User - показываем только себя и своих сотрудников (проверяем первым, т.к. hasattr(User, 'dealer') всегда True из-за reverse relation)
                    if self.model.__name__ == 'User':
                        from django.contrib.auth.models import User as AuthUser
                        dealer_users = AuthUser.objects.filter(
                            id=request.user.id
                        ) | AuthUser.objects.filter(
                            dealer__id=dealer.id
                        ) | AuthUser.objects.filter(
                            salesperson__dealer__id=dealer.id
                        ) | AuthUser.objects.filter(
                            driver__dealer__id=dealer.id
                        )
                        qs = dealer_users
                    # Фильтруем по дилеру для всех моделей, где есть поле dealer
                    elif hasattr(self.model, 'dealer'):
                        qs = qs.filter(dealer=dealer)
                    # Для Shops
                    elif hasattr(self.model, 'name') and self.model.__name__ == 'Shop':
                        qs = qs.filter(dealer=dealer)
                    # Для Salesperson и Driver - показываем только тех, что связаны с этим дилером
                    elif self.model.__name__ in ['Salesperson', 'Driver']:
                        qs = qs.filter(dealer=dealer)
                    # Для Warehouse - показываем только склады дилера
                    elif self.model.__name__ == 'Warehouse':
                        qs = qs.filter(dealer=dealer)
                    # Для Dealer - показываем только себя
                    elif self.model.__name__ == 'Dealer':
                        qs = qs.filter(id=dealer.id)
                    # Для моделей с shop полем - фильтруем по магазинам дилера
                    elif hasattr(self.model, 'shop'):
                        qs = qs.filter(shop__dealer=dealer)
                    # Для SalespersonDebt - фильтруем по торговым дилера
                    elif self.model.__name__ == 'SalespersonDebt':
                        qs = qs.filter(salesperson__dealer=dealer)
                    # Для ShopBalance - фильтруем по магазинам дилера
                    elif self.model.__name__ == 'ShopBalance':
                        qs = qs.filter(shop__dealer=dealer)
                    # Для ShopShelf и ShopFridge - фильтруем по магазинам дилера
                    elif self.model.__name__ in ['ShopShelf', 'ShopFridge']:
                        qs = qs.filter(shop__dealer=dealer)
                    # Для AccountWithdrawal и AccountDeposit - фильтруем по дилеру
                    elif self.model.__name__ in ['AccountWithdrawal', 'AccountDeposit']:
                        qs = qs.filter(dealer=dealer)
                    # Category, Product, ExpenseType - глобальные данные, не фильтруем
                    elif self.model.__name__ in ['Category', 'Product', 'ExpenseType']:
                        pass
                    # Для остальных моделей без dealer поля - показываем пустой queryset
                    else:
                        qs = qs.none()
                else:
                    qs = qs.none()
            
            # Торговый видит только свои данные
            elif role == 'salesperson':
                if hasattr(request.user, 'salesperson'):
                    salesperson = request.user.salesperson

                    # Для User - показываем только себя (проверяем первым, т.к. hasattr(User, 'dealer') всегда True из-за reverse relation)
                    if self.model.__name__ == 'User':
                        from django.contrib.auth.models import User as AuthUser
                        qs = AuthUser.objects.filter(id=request.user.id)
                    # Показываем только магазины этого торгового
                    elif self.model.__name__ == 'Shop':
                        qs = qs.filter(salesperson=salesperson)
                    # Показываем только доставки этого торгового
                    elif hasattr(self.model, 'salesperson'):
                        qs = qs.filter(salesperson=salesperson)
                    # Для других моделей показываем только то, что связано с дилером этого торгового
                    elif hasattr(self.model, 'dealer') and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(dealer=salesperson.dealer)
                    # Для Salesperson - показываем только себя
                    elif self.model.__name__ == 'Salesperson':
                        qs = qs.filter(id=salesperson.id)
                    # Для моделей с shop полем - фильтруем по своим магазинам
                    elif hasattr(self.model, 'shop'):
                        qs = qs.filter(shop__salesperson=salesperson)
                    # Для SalespersonDebt - показываем только свои долги
                    elif self.model.__name__ == 'SalespersonDebt':
                        qs = qs.filter(salesperson=salesperson)
                    # Для ShopBalance - фильтруем по своим магазинам
                    elif self.model.__name__ == 'ShopBalance':
                        qs = qs.filter(shop__salesperson=salesperson)
                    # Для ShopShelf и ShopFridge - фильтруем по своим магазинам
                    elif self.model.__name__ in ['ShopShelf', 'ShopFridge']:
                        qs = qs.filter(shop__salesperson=salesperson)
                    # Для WarehouseProduct - показываем остатки на складах дилера
                    elif self.model.__name__ == 'WarehouseProduct' and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(warehouse__dealer=salesperson.dealer)
                    # Для VehicleProduct - показываем остатки в машинах дилера
                    elif self.model.__name__ == 'VehicleProduct' and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(vehicle__dealer=salesperson.dealer)
                    # Для Vehicle - показываем машины дилера
                    elif self.model.__name__ == 'Vehicle' and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(dealer=salesperson.dealer)
                    # Для VehicleReturn - показываем возвраты дилера торгового
                    elif self.model.__name__ == 'VehicleReturn' and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(dealer=salesperson.dealer)
                    # Для Warehouse - показываем склады дилера
                    elif self.model.__name__ == 'Warehouse' and hasattr(salesperson, 'dealer'):
                        qs = qs.filter(dealer=salesperson.dealer)
                    # Category, Product, ExpenseType - глобальные данные, не фильтруем
                    elif self.model.__name__ in ['Category', 'Product', 'ExpenseType']:
                        pass
                    # Для остальных моделей без явной связи - показываем пустой queryset
                    else:
                        qs = qs.none()
                else:
                    qs = qs.none()
        
        return qs
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Ограничиваем выпадающие списки по роли пользователя
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            if role == 'dealer' and hasattr(request.user, 'dealer'):
                dealer = request.user.dealer
                
                # Фильтруем дилеров
                if db_field.name == 'dealer':
                    kwargs['queryset'] = Dealer.objects.filter(id=dealer.id)
                
                # Фильтруем торговых и водителей
                elif db_field.name in ['salesperson', 'driver']:
                    kwargs['queryset'] = db_field.related_model.objects.filter(dealer=dealer)
                
                # Фильтруем магазины
                elif db_field.name == 'shop':
                    kwargs['queryset'] = Shop.objects.filter(dealer=dealer)
                
                # Фильтруем склады
                elif db_field.name == 'warehouse':
                    kwargs['queryset'] = Warehouse.objects.filter(dealer=dealer)
                
                # Фильтруем машины
                elif db_field.name == 'vehicle':
                    from .models import Vehicle
                    kwargs['queryset'] = Vehicle.objects.filter(dealer=dealer)
                
                # Category, Product - глобальные данные, не фильтруем
                elif db_field.name in ['category', 'product', 'expense_type']:
                    pass
            
            elif role == 'salesperson' and hasattr(request.user, 'salesperson'):
                salesperson = request.user.salesperson
                
                # Фильтруем дилеров - только своего
                if db_field.name == 'dealer' and hasattr(salesperson, 'dealer'):
                    kwargs['queryset'] = Dealer.objects.filter(id=salesperson.dealer.id)
                
                # Фильтруем торговых - только себя
                elif db_field.name == 'salesperson':
                    kwargs['queryset'] = Salesperson.objects.filter(id=salesperson.id)
                
                # Фильтруем магазины - только свои
                elif db_field.name == 'shop':
                    kwargs['queryset'] = Shop.objects.filter(salesperson=salesperson)
                
                # Фильтруем склады - только своего дилера
                elif db_field.name == 'warehouse' and hasattr(salesperson, 'dealer'):
                    kwargs['queryset'] = Warehouse.objects.filter(dealer=salesperson.dealer)
                
                # Фильтруем машины - только своего дилера
                elif db_field.name == 'vehicle' and hasattr(salesperson, 'dealer'):
                    from .models import Vehicle
                    kwargs['queryset'] = Vehicle.objects.filter(dealer=salesperson.dealer)
                
                # Фильтруем водителей - только своего дилера
                elif db_field.name == 'driver' and hasattr(salesperson, 'dealer'):
                    from .models import Driver
                    kwargs['queryset'] = Driver.objects.filter(dealer=salesperson.dealer)
                
                # Category, Product, ExpenseType - глобальные данные, не фильтруем
                elif db_field.name in ['category', 'product', 'expense_type']:
                    pass
        
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    
    def has_change_permission(self, request, obj=None):
        # Суперпользователь имеет все права
        if request.user.is_superuser:
            return True
            
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            # Роль admin имеет все права
            if role == 'admin':
                return True
            
            # Диллер может изменять только свои данные
            if role == 'dealer':
                if obj:
                    if hasattr(obj, 'dealer') and hasattr(request.user, 'dealer'):
                        return obj.dealer == request.user.dealer
                    if obj.__class__.__name__ == 'Dealer' and hasattr(request.user, 'dealer'):
                        return obj == request.user.dealer
                    # Для моделей с shop полем
                    if hasattr(obj, 'shop') and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для SalespersonDebt
                    if obj.__class__.__name__ == 'SalespersonDebt' and hasattr(request.user, 'dealer'):
                        return obj.salesperson.dealer == request.user.dealer
                    # Для ShopBalance
                    if obj.__class__.__name__ == 'ShopBalance' and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для ShopShelf и ShopFridge - дилер может редактировать полки и холодильники своих магазинов
                    if obj.__class__.__name__ in ['ShopShelf', 'ShopFridge'] and hasattr(request.user, 'dealer'):
                        if hasattr(obj, 'shop'):
                            return obj.shop.dealer == request.user.dealer
                    # Для AccountWithdrawal и AccountDeposit - дилер может редактировать свои операции
                    if obj.__class__.__name__ in ['AccountWithdrawal', 'AccountDeposit'] and hasattr(request.user, 'dealer'):
                        if hasattr(obj, 'dealer'):
                            return obj.dealer == request.user.dealer
                    # Для остальных моделей без явной связи - запрещаем
                    return False
                else:
                    # Если obj=None, проверяем имеет ли пользователь право на изменение вообще
                    return hasattr(request.user, 'dealer')
            
            # Торговый может изменять только свои данные
            if role == 'salesperson':
                if obj:
                    if hasattr(obj, 'salesperson') and hasattr(request.user, 'salesperson'):
                        return obj.salesperson == request.user.salesperson
                    if hasattr(obj, 'dealer') and hasattr(request.user, 'salesperson'):
                        return obj.dealer == request.user.salesperson.dealer
                    # Для моделей с shop полем
                    if hasattr(obj, 'shop') and hasattr(request.user, 'salesperson'):
                        return obj.shop.salesperson == request.user.salesperson
                    # Для SalespersonDebt
                    if obj.__class__.__name__ == 'SalespersonDebt' and hasattr(request.user, 'salesperson'):
                        return obj.salesperson == request.user.salesperson
                    # Для ShopBalance
                    if obj.__class__.__name__ == 'ShopBalance' and hasattr(request.user, 'salesperson'):
                        return obj.shop.salesperson == request.user.salesperson
                    # Для WarehouseProduct и VehicleProduct - проверяем дилера
                    if obj.__class__.__name__ in ['WarehouseProduct', 'VehicleProduct'] and hasattr(request.user, 'salesperson'):
                        if hasattr(obj, 'warehouse'):
                            return obj.warehouse.dealer == request.user.salesperson.dealer
                        if hasattr(obj, 'vehicle'):
                            return obj.vehicle.dealer == request.user.salesperson.dealer
                    # Для ShopShelf и ShopFridge - проверяем магазин торгового
                    if obj.__class__.__name__ in ['ShopShelf', 'ShopFridge'] and hasattr(request.user, 'salesperson'):
                        if hasattr(obj, 'shop'):
                            return obj.shop.salesperson == request.user.salesperson
                    # Для остальных моделей без явной связи - запрещаем
                    return False
                else:
                    # Если obj=None, проверяем имеет ли пользователь право на изменение вообще
                    # Разрешаем изменение для моделей из allowed_models
                    allowed_models = [
                        'ShopDelivery', 'ShopReturn', 'ShopPayment',
                        'SalespersonDealerPayment', 'VehicleReturn',
                        'SalespersonMoney', 'ShopLog',
                        'ShopShelf', 'ShopFridge'  # Торговый может редактировать полки и холодильники
                    ]
                    return hasattr(request.user, 'salesperson') and self.model.__name__ in allowed_models
        
        return super().has_change_permission(request, obj)
    
    def has_delete_permission(self, request, obj=None):
        # Суперпользователь имеет все права
        if request.user.is_superuser:
            return True
            
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            # Роль admin имеет все права
            if role == 'admin':
                return True
            
            # Диллер может удалять только свои данные
            if role == 'dealer':
                if obj:
                    if hasattr(obj, 'dealer') and hasattr(request.user, 'dealer'):
                        return obj.dealer == request.user.dealer
                    if obj.__class__.__name__ == 'Dealer' and hasattr(request.user, 'dealer'):
                        return obj == request.user.dealer
                    # Для моделей с shop полем
                    if hasattr(obj, 'shop') and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для SalespersonDebt
                    if obj.__class__.__name__ == 'SalespersonDebt' and hasattr(request.user, 'dealer'):
                        return obj.salesperson.dealer == request.user.dealer
                    # Для ShopBalance
                    if obj.__class__.__name__ == 'ShopBalance' and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для ShopShelf и ShopFridge - дилер может удалять полки и холодильники своих магазинов
                    if obj.__class__.__name__ in ['ShopShelf', 'ShopFridge'] and hasattr(request.user, 'dealer'):
                        if hasattr(obj, 'shop'):
                            return obj.shop.dealer == request.user.dealer
                    # Для AccountWithdrawal и AccountDeposit - дилер может удалять свои операции
                    if obj.__class__.__name__ in ['AccountWithdrawal', 'AccountDeposit'] and hasattr(request.user, 'dealer'):
                        if hasattr(obj, 'dealer'):
                            return obj.dealer == request.user.dealer
                    # Для остальных моделей без явной связи - запрещаем
                    return False
                else:
                    # Если obj=None, проверяем имеет ли пользователь право на удаление вообще
                    return hasattr(request.user, 'dealer')
            
            # Торговый не может удалять данные
            if role == 'salesperson':
                return False
        
        return super().has_delete_permission(request, obj)
    
    def has_add_permission(self, request):
        # Суперпользователь имеет все права
        if request.user.is_superuser:
            return True
            
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            # Роль admin имеет все права
            if role == 'admin':
                return True
            
            # Дилер может добавлять данные только для своего диллерства
            if role == 'dealer':
                return True
            
            # Торговый имеет ограниченные права на добавление
            if role == 'salesperson':
                # Разрешаем добавлять определенные типы данных согласно требованиям
                allowed_models = [
                    'ShopDelivery',     # Отправка товара к магазину
                    'ShopReturn',       # Получение возврата от магазина
                    'ShopPayment',      # Получение оплаты от магазинов
                    'SalespersonDealerPayment',  # Выдача денег дилеру (наличные, карта, счет)
                    'VehicleReturn',     # Возврат от машины к складу
                    'SalespersonMoney',  # Работа с деньгами торгового
                    'ShopLog',          # Лог операций магазина
                    'ShopShelf',        # Полки магазинов (торговый может давать полки магазинам)
                    'ShopFridge',       # Холодильники магазинов (торговый может давать холодильники магазинам)
                ]
                return self.model.__name__ in allowed_models
        
        return super().has_add_permission(request)
    
    def has_view_permission(self, request, obj=None):
        # Суперпользователь имеет все права
        if request.user.is_superuser:
            return True

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            # Роль admin имеет все права
            if role == 'admin':
                return True

            # Диллер может просматривать только свои данные
            if role == 'dealer':
                if obj:
                    if hasattr(obj, 'dealer') and hasattr(request.user, 'dealer'):
                        return obj.dealer == request.user.dealer
                    if obj.__class__.__name__ == 'Dealer' and hasattr(request.user, 'dealer'):
                        return obj == request.user.dealer
                    # Для моделей с shop полем
                    if hasattr(obj, 'shop') and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для SalespersonDebt
                    if obj.__class__.__name__ == 'SalespersonDebt' and hasattr(request.user, 'dealer'):
                        return obj.salesperson.dealer == request.user.dealer
                    # Для ShopBalance
                    if obj.__class__.__name__ == 'ShopBalance' and hasattr(request.user, 'dealer'):
                        return obj.shop.dealer == request.user.dealer
                    # Для ShopShelf и ShopFridge - дилер может просматривать полки и холодильники своих магазинов
                    if obj.__class__.__name__ in ['ShopShelf', 'ShopFridge'] and hasattr(request.user, 'dealer'):
                        if hasattr(obj, 'shop'):
                            return obj.shop.dealer == request.user.dealer
                    # Для остальных моделей без явной связи - запрещаем
                    return False
                else:
                    # Если obj=None, проверяем имеет ли пользователь право на просмотр вообще
                    return hasattr(request.user, 'dealer')

            # Торговый может просматривать только свои данные
            if role == 'salesperson':
                if obj:
                    if hasattr(obj, 'salesperson') and hasattr(request.user, 'salesperson'):
                        return obj.salesperson == request.user.salesperson
                    if hasattr(obj, 'dealer') and hasattr(request.user, 'salesperson'):
                        return obj.dealer == request.user.salesperson.dealer
                    # Для моделей с shop полем
                    if hasattr(obj, 'shop') and hasattr(request.user, 'salesperson'):
                        return obj.shop.salesperson == request.user.salesperson
                    # Для SalespersonDebt
                    if obj.__class__.__name__ == 'SalespersonDebt' and hasattr(request.user, 'salesperson'):
                        return obj.salesperson == request.user.salesperson
                    # Для ShopBalance
                    if obj.__class__.__name__ == 'ShopBalance' and hasattr(request.user, 'salesperson'):
                        return obj.shop.salesperson == request.user.salesperson
                    # Для ShopShelf и ShopFridge - проверяем магазин торгового
                    if obj.__class__.__name__ in ['ShopShelf', 'ShopFridge'] and hasattr(request.user, 'salesperson'):
                        if hasattr(obj, 'shop'):
                            return obj.shop.salesperson == request.user.salesperson
                    # Для WarehouseProduct и VehicleProduct - проверяем дилера
                    if obj.__class__.__name__ in ['WarehouseProduct', 'VehicleProduct'] and hasattr(request.user, 'salesperson'):
                        if hasattr(obj, 'warehouse'):
                            return obj.warehouse.dealer == request.user.salesperson.dealer
                        if hasattr(obj, 'vehicle'):
                            return obj.vehicle.dealer == request.user.salesperson.dealer
                    # Для остальных моделей без явной связи - запрещаем
                    return False
                else:
                    # Если obj=None, проверяем имеет ли пользователь право на просмотр вообще
                    # Разрешаем просмотр для всех моделей, которые торговый может видеть согласно queryset
                    return hasattr(request.user, 'salesperson')

        return super().has_view_permission(request, obj)


class TodayDateFilterMixin:
    """Mixin that filters queryset by today's date by default when no date filter is applied."""
    default_date_field = None  # Set this to the date/datetime field name in the model

    def get_queryset(self, request):
        qs = super().get_queryset(request)

        if not self.default_date_field:
            return qs

        # Check if any date filter parameter is present in the URL
        date_filter_params = [
            f'{self.default_date_field}__date__gte',
            f'{self.default_date_field}__date__lte',
            f'{self.default_date_field}__gte',
            f'{self.default_date_field}__lte',
            f'{self.default_date_field}__year',
            f'{self.default_date_field}__month',
            f'{self.default_date_field}__day',
            # DateRangeFilter parameters
            f'{self.default_date_field}__range__gte',
            f'{self.default_date_field}__range__lte',
        ]
        has_date_filter = any(p in request.GET for p in date_filter_params)

        if not has_date_filter:
            today = timezone.now().date()
            # Check if the field is a DateField or DateTimeField
            field = self.model._meta.get_field(self.default_date_field)
            if isinstance(field, DateField):
                qs = qs.filter(**{self.default_date_field: today})
            else:
                qs = qs.filter(**{f'{self.default_date_field}__date': today})

        return qs


from .forms import WarehouseProductForm, DeliveryForm, VehicleDeliveryForm, ShopDeliveryForm, ShopReturnForm, ReturnDeliveryForm, VehicleReturnForm, ShopPaymentForm
from django.contrib import messages
from django.db import transaction
from decimal import Decimal
from django.contrib.auth.models import User
from .forms import DealerForm,SalespersonForm,DriverForm
from rangefilter.filters import DateRangeFilter as BaseDateRangeFilter

class DateRangeFilter(BaseDateRangeFilter):
    """Fixed DateRangeFilter that handles list values from QueryDict correctly."""
    def get_form(self, _request):
        form_class = self._get_form_class()
        data = {}
        for key, value in (self.used_parameters or {}).items():
            if isinstance(value, list):
                value = value[0] if value else None
            data[key] = value
        return form_class(data or None)
from import_export.widgets import ForeignKeyWidget, DateTimeWidget

from django.utils.safestring import mark_safe
from . import views
from django.http import JsonResponse
from django.urls import path






from django.db.models.signals import post_save
from django.utils import timezone
from django.shortcuts import get_object_or_404





#######ekzel
import openpyxl
from django import forms

from django.shortcuts import render, redirect
from django.urls import path

from import_export.admin import ExportMixin


from import_export import resources, fields
from import_export.widgets import ForeignKeyWidget

from .admin_statistics import (
    DealerDailyStatisticsMixin,
    DealerStockStatisticsMixin,
    DealerPaymentStatisticsMixin,
    get_dealer_id_from_request,
)









class DealerResource(resources.ModelResource):
    name = fields.Field(
        column_name='Название дилера',
        attribute='name'
    )
    city = fields.Field(
        column_name='Город',
        attribute='city'
    )
    phone = fields.Field(
        column_name='Телефон',
        attribute='phone'
    )
    percentage = fields.Field(
        column_name='Процент',
        attribute='percentage'
    )

    class Meta:
        model = Dealer
        fields = ('name', 'city', 'phone', 'percentage')
        export_order = fields


@admin.register(Dealer)
class DealerAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = DealerResource
    form = DealerForm
    list_display = ('user','id', 'name', 'percentage')
    search_fields = ('name',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        
        if not request.user.is_authenticated:
            return qs
            
        if request.user.is_superuser:
            return qs
            
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            if role == 'dealer' and hasattr(request.user, 'dealer'):
                # Диллер видит только себя
                return qs.filter(id=request.user.dealer.id)
            
            elif role == 'salesperson' and hasattr(request.user, 'salesperson'):
                # Торговый видит только своего дилера
                if hasattr(request.user.salesperson, 'dealer'):
                    return qs.filter(id=request.user.salesperson.dealer.id)
        
        return qs

    def save_model(self, request, obj, form, change):
        # Создаём User, если ещё нет
        if not obj.user:
            user = User.objects.create_user(username=obj.name, password='defaultpassword')  # Здесь можно создать пользователя с нужными параметрами
            obj.user = user
        obj.save()




@admin.register(Security)
class SecurityAdmin(admin.ModelAdmin):
    list_display = ('user', 'role')  # Показываем пользователя и его роль
    search_fields = ('user__username',)
    list_filter = ('role',)
    
    def has_add_permission(self, request):
        # Только суперюзер или админ могут создавать роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def has_change_permission(self, request, obj=None):
        # Только суперюзер или админ могут редактировать роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Только суперюзер или админ могут удалять роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def has_view_permission(self, request, obj=None):
        # Только суперюзер или админ могут просматривать роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False


# Inline для добавления роли при создании пользователя
class SecurityInline(admin.StackedInline):
    model = Security
    can_delete = False
    verbose_name_plural = 'Роль пользователя'
    fields = ('role',)  # Явно указываем поля для отображения

    def has_change_permission(self, request, obj=None):
        # Только суперюзер или админ могут менять роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False

    def has_add_permission(self, request, obj=None):
        # Только суперюзер или админ могут добавлять роли
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False


# Вспомогательная функция для создания связанных объектов (используется в разных местах)
def create_related_objects_for_user(user, role):
    """Создает или обновляет связанные объекты в зависимости от роли пользователя"""
    if role == 'dealer':
        # Создаем объект Dealer для пользователя
        if not hasattr(user, 'dealer'):
            Dealer.objects.create(
                user=user,
                name=user.username,
                percentage=Decimal('0.00')
            )
        else:
            # Обновляем имя дилера если изменилось имя пользователя
            user.dealer.name = user.username
            user.dealer.save()
    elif role == 'salesperson':
        # Создаем объект Salesperson для пользователя
        if not hasattr(user, 'salesperson'):
            # Если пользователь был дилером, используем его дилерство
            dealer = None
            if hasattr(user, 'dealer'):
                dealer = user.dealer
            else:
                # Иначе используем первого доступного дилера или создаем временный
                dealer = Dealer.objects.first()
                if not dealer:
                    # Создаем временный дилер если нет ни одного
                    dealer = Dealer.objects.create(
                        user=None,  # временный дилер без пользователя
                        name=f"Временный дилер для {user.username}",
                        percentage=Decimal('0.00')
                    )
            
            Salesperson.objects.create(
                user=user,
                name=user.username,
                dealer=dealer
            )
        else:
            # Обновляем имя торгового если изменилось имя пользователя
            user.salesperson.name = user.username
            user.salesperson.save()


# Расширяем стандартный UserAdmin
class UserAdmin(RoleBasedAccessMixin, BaseUserAdmin):
    inlines = (SecurityInline,)
    list_display = ('username', 'email', 'first_name', 'last_name', 'get_role', 'is_staff')
    list_filter = ('is_staff', 'is_superuser', 'is_active', 'groups')
    
    def get_role(self, obj):
        if hasattr(obj, 'security'):
            return obj.security.get_role_display()
        return 'Не назначена'
    get_role.short_description = 'Роль'
    
    def get_inline_instances(self, request, obj=None):
        # Показываем inline и при создании нового пользователя
        return super().get_inline_instances(request, obj)
    
    def has_add_permission(self, request):
        # Только суперюзер или админ могут создавать пользователей
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def has_change_permission(self, request, obj=None):
        # Только суперюзер или админ могут редактировать пользователей
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        # Пользователи могут редактировать только свой профиль
        if obj and obj == request.user:
            return True
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Только суперюзер или админ могут удалять пользователей
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

    def save_formset(self, request, form, formset, change):
        super().save_formset(request, form, formset, change)

        # После сохранения inline формы (Security) — создаём связанные объекты
        if formset.model == Security:
            for inline_form in formset.forms:
                if not inline_form.cleaned_data.get('role'):
                    continue
                user = inline_form.instance.user
                role = inline_form.cleaned_data['role']

                # Даём доступ к админке для всех ролей
                user.is_staff = True
                user.save()

                # Создаём связанные объекты в зависимости от роли
                create_related_objects_for_user(user, role)


# Отменяем стандартную регистрацию User и регистрируем свой UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)







class CalculationAdminMixin(admin.ModelAdmin):
    readonly_fields = ['units', 'kg', 'total_price', 'box_price', 'box_price_by_weight',
                       'block_price', 'block_price_by_weight', 'units_per_box', 'weight_per_box']

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        return form

    def get_fieldsets(self, request, obj=None):
        model_name = self.model.__name__
        is_delivery = model_name == "Delivery"

        common_fields = [
            ('Цены', {'fields': ('price_per_unit', 'price_per_kg')}),
            ('Упаковка', {'fields': ('units_in_block', 'weight_per_block_kg', 'blocks_in_box')}),
            ('Ручной ввод коробки', {'fields': ('manual_units_per_box', 'manual_weight_per_box')}),
            ('Расчёт упаковки и цен', {
                'fields': (
                    'units_per_box', 'weight_per_box',
                    'block_price', 'block_price_by_weight',
                    'box_price', 'box_price_by_weight',
                )
            }),
        ]

        if is_delivery:
            calc_fields = ('box_count', 'block_count', 'box_weight_count', 'block_weight_count')
        else:
            calc_fields = ('boxes', 'opened_blocks', 'opened_units_in_block')

        delivery_fields = [
            ('Количество и вес', {'fields': calc_fields}),
            ('Результаты', {'fields': ('units', 'kg', 'total_price')}),
        ]

        extra = [('Дополнительно', {'fields': ('dealer_percentage',)})]

        return common_fields + delivery_fields + extra










class CalculationModelAdmin(admin.ModelAdmin):
    def save_model(self, request, obj, form, change):
        if hasattr(obj, 'calculate_fields'):
            obj.calculate_fields()
        super().save_model(request, obj, form, change)






class SalespersonResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    name = fields.Field(
        column_name='Имя торгового представителя',
        attribute='name'
    )

    class Meta:
        model = Salesperson
        fields = ('dealer', 'name')
        export_order = fields


@admin.register(Salesperson)
class SalespersonAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = SalespersonResource
    form = SalespersonForm
    list_display = ('user','id', 'name', 'dealer')
    list_filter = ('dealer',)
    search_fields = ('name',)
    
    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)
        
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            if role == 'dealer':
                # Убираем фильтр по дилеру, так как дилер видит только своих
                return []
        
        return list_filter

    def save_model(self, request, obj, form, change):
        # Создаём нового пользователя, если его нет
        if not obj.user:
            user = User.objects.create_user(username=obj.name, password='defaultpassword')  # Создаем пользователя с паролем по умолчанию
            obj.user = user
        obj.save()








class DriverResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    name = fields.Field(
        column_name='Имя водителя',
        attribute='name'
    )

    class Meta:
        model = Driver
        fields = ('dealer', 'name')
        export_order = fields


@admin.register(Driver)
class DriverAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = DriverResource
    form = DriverForm
    list_display = ('user','id', 'name', 'dealer')
    list_filter = ('dealer',)
    search_fields = ('name',)
    
    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)
        
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            if role == 'dealer':
                # Убираем фильтр по дилеру, так как дилер видит только своих
                return []
        
        return list_filter







class CategoryResource(resources.ModelResource):
    name = fields.Field(
        column_name='Название категории',
        attribute='name'
    )

    class Meta:
        model = Category
        fields = ('name',)
        export_order = fields


@admin.register(Category)
class CategoryAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = CategoryResource
    list_display = ['name']
    search_fields = ['name']







class WarehouseResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    location = fields.Field(
        column_name='Местоположение',
        attribute='location'
    )

    class Meta:
        model = Warehouse
        fields = ('dealer', 'location')
        export_order = fields


@admin.register(Warehouse)
class WarehouseAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = WarehouseResource
    form = WarehouseProductForm
    list_display = ('id', 'dealer', 'location')
    list_filter = ('dealer',)
    search_fields = ('location',)

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру, так как дилер видит только свои
                return []

        return list_filter

class ProductResource(resources.ModelResource):
    category = fields.Field(
        column_name='Категория',
        attribute='category',
        widget=ForeignKeyWidget(Category, 'name')
    )
    name = fields.Field(
        column_name='Название продукта',
        attribute='name'
    )
    coa_code = fields.Field(
        column_name='Код КОА',
        attribute='coa_code'
    )
    price_per_unit = fields.Field(
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )
    units_in_block = fields.Field(
        column_name='Штук в блоке',
        attribute='units_in_block'
    )
    weight_per_block_kg = fields.Field(
        column_name='Кг в блоке',
        attribute='weight_per_block_kg'
    )
    blocks_in_box = fields.Field(
        column_name='Блоков в коробке',
        attribute='blocks_in_box'
    )

    class Meta:
        model = Product
        fields = ('category', 'name', 'coa_code', 'price_per_unit', 'price_per_kg',
                  'units_in_block', 'weight_per_block_kg', 'blocks_in_box')
        export_order = fields


@admin.register(Product)
class ProductAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = ProductResource
    search_fields = ["name"]
    list_filter = ['category']
    fieldsets = [
        (None, {
            'fields': [
                'name',              # Название продукта
                'image',             # Фото
                'coa_code',
                'category',                   # Код КОА
            ]
        }),
        ("Цены", {
            'fields': [
                'price_per_unit',
                'price_per_kg',
            ]
        }),
        ("Упаковка (ввод)", {
            'fields': [
                'units_in_block',
                'weight_per_block_kg',
                'blocks_in_box',
                #'weight_blocks_in_box',
                'manual_units_per_box',
                'manual_weight_per_box',
            ]
        }),
        ("Упаковка (расчёт)", {
            'fields': [
                'units_per_box',
                'weight_per_box',
            ]
        }),
        ("Цены по упаковке", {
            'fields': [
                'block_price',
                'block_price_by_weight',
                'box_price',
                'box_price_by_weight',
                'box_price_kg_blocks',

            ]
        }),
        #("Итоги", {
        #    'fields': [
         #       'units',
          #      'kg',
          #      'total_price',
          #  ]
        #}),
    ]

    readonly_fields = [
        'units_per_box',
        'weight_per_box',
        'block_price',
        'block_price_by_weight',
        'box_price',
        'box_price_kg_blocks',
        'box_price_by_weight',
        'units',
        'kg',
        'total_price',
    ]


    # 🔁 При сохранении — обновим расчёты через миксин
    def save_model(self, request, obj, form, change):
        obj.calculate_fields()  # ← Важно!
        super().save_model(request, obj, form, change)








class ShopDeliveryResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    coa_code = fields.Field(
        column_name='Код',
        attribute="coa_code"
    )
    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    units_count = fields.Field(
        column_name='Штук',
        attribute='units_count'
    )
    kg_count = fields.Field(
        column_name='Кг',
        attribute='kg_count'
    )
    block_count = fields.Field(
        column_name='Блоков',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок',
        attribute='box_count'
    )
    # ЗАМЕНИТЕ это поле:
    total_price = fields.Field(
        column_name='Сумма c скидкой',
        attribute='total_price'
    )
    discount_percentage = fields.Field(
        column_name='Скидка %',
        attribute='discount_percentage'
    )
    sent_at = fields.Field(
        column_name='Время действия',
        attribute='sent_at'
    )

    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_total_price(self, obj):
        """Пересчитывает сумму со скидкой для экспорта"""
        # Пересчитываем сумму, чтобы убедиться, что скидка учтена
        obj.calculate_total_price()
        return float(obj.total_price or 0)

    def dehydrate_discount_percentage(self, obj):
        return float(obj.discount_percentage or 0)

    class Meta:
        model = ShopDelivery
        fields = (
            'dealer', 'salesperson', 'driver', 'shop', 'coa_code', 'product',
            'units_count', 'kg_count', 'block_count', 'box_count', 
            'total_price', 'discount_percentage', 'sent_at'
        )
        export_order = fields








@admin.register(ShopDelivery)
class ShopDeliveryAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика доставок в магазин'
    statistics_date_field = 'sent_at'
    default_date_field = 'sent_at'
    resource_class = ShopDeliveryResource
    form = ShopDeliveryForm
    class Media:
        js = (
            'https://ajax.googleapis.com/ajax/libs/jquery/2.2.0/jquery.min.js',
            'admin/js/shopdelivery_autofill.js',
        )

    list_display = ("dealer", "shop", "driver", "coa_code", "product","display_discounted_price",
                   "discount_percentage", "units_count", "block_count", "box_count", "kg_count")
    list_filter = ('dealer', 'salesperson', 'product__category', 'shop', 'driver', 'product', ('sent_at', DateRangeFilter), 'discount_percentage')
    search_fields = ("product__name", "driver__name", "dealer__name", "coa_code")

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    readonly_fields = (
        "price_per_unit", "price_per_kg",
        "units_in_block", "weight_per_block_kg",
        "blocks_in_box", "units_per_box",
        "weight_per_box",
        "box_price", "box_price_by_weight",
        "total_price"
    )

    fieldsets = (
        ("Основное", {
            "fields": ("dealer", "salesperson", "shop", "coa_code", "driver", 
                      "category", "product", "discount_percentage", "sent_at")
        }),
        ("Характеристики товара", {
            "classes": ("collapse",),
            "fields": (
                ("price_per_unit", "price_per_kg"),
                ("units_in_block", "weight_per_block_kg"),
                ("blocks_in_box",),
                ("units_per_box", "weight_per_box"),
                ("box_price", "box_price_by_weight"),
            )
        }),
        ("Количество товара", {
            "fields": (
                ("units_count", "block_count", "box_count"),
                ("kg_count"),
            )
        }),
        ("Итог", {
            "fields": ("total_price",)
        }),
    )

    def get_readonly_fields(self, request, obj=None):
        return super().get_readonly_fields(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "dealer":
            kwargs["queryset"] = Dealer.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_dbfield(self, db_field, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        if db_field.name == 'coa_code':
            formfield.widget.attrs['readonly'] = True
        return formfield
            
    def display_discounted_price(self, obj):
        """Просто отображает сумму со скидкой из базы"""
        return f"{obj.total_price:.2f} " if obj.total_price else "0.00 "
    display_discounted_price.short_description = "Сумма со скидкой"










class ShopReturnResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )

    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )

    coa_code = fields.Field(
        column_name='Код',
        attribute="coa_code"
    )

    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )

    units_count = fields.Field(
        column_name='Штук',
        attribute='units_count'
    )

    kg_count = fields.Field(
        column_name='Кг',
        attribute='kg_count'
    )

    block_count = fields.Field(
        column_name='Блоков',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок',
        attribute='box_count'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )

    sent_at = fields.Field(
        column_name='Время действии',
        attribute='sent_at'
    )





    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)


    class Meta:
        model = ShopReturn
        fields = (
            'dealer', 'salesperson', 'driver','shop','coa_code','product',
            'units_count','kg_count','block_count', 'box_count','total_price','sent_at'
            
        )
        export_order = fields











@admin.register(ShopReturn)
class ShopReturnAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика возвратов из магазина'
    statistics_date_field = 'sent_at'
    default_date_field = 'sent_at'
    resource_class = ShopReturnResource
    form = ShopReturnForm
    class Media:
        js = (
            'https://ajax.googleapis.com/ajax/libs/jquery/2.2.0/jquery.min.js',
            'admin/js/shopreturn_autofill.js',
        )

    list_display = ( "dealer","driver", "shop", "coa_code","product", "display_discounted_price","discount_percentage","total_units", "block_count", "box_count", "kg_total")
    list_filter = ('dealer', 'salesperson', 'product__category', 'shop', 'driver', 'product',('sent_at', DateRangeFilter),'discount_percentage')
    search_fields = ("product__name", "driver__name", "dealer__name","coa_code")

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    readonly_fields = (
        "price_per_unit", "price_per_kg",
        "units_in_block", "weight_per_block_kg",
        "blocks_in_box", "units_per_box", "weight_per_box",
        "box_price", "box_price_by_weight",
        "total_price", "total_units", "kg_total","sent_at"
    )

    fieldsets = (
        ("Основное", {
            "fields": ("dealer", "salesperson", "driver", "shop","coa_code" , "category", "product","discount_percentage","sent_at")
        }),
        ("Характеристики товара", {
            "classes": ("collapse",),
            "fields": (
                ("price_per_unit", "price_per_kg"),
                ("units_in_block", "weight_per_block_kg"),
                ("blocks_in_box",),
                ("units_per_box", "weight_per_box"),
                ("box_price", "box_price_by_weight"),
            )
        }),
        ("Количество товара", {
            "fields": (
                ("units_count", "block_count", "box_count"),
                ("kg_count"),
            )
        }),
        ("Итог", {
            "fields": ("total_units", "kg_total", "total_price",)
        }),
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "dealer":
            kwargs["queryset"] = Dealer.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    def formfield_for_dbfield(self, db_field, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        if db_field.name == 'coa_code':
            formfield.widget.attrs['readonly'] = True
        return formfield
            

    def display_discounted_price(self, obj):
        """Отображает сумму возврата со скидкой"""
        # Пытаемся использовать сохраненное значение
        if obj.total_price and obj.total_price > 0:
            return f"{obj.total_price:.2f}"
        
        # Если total_price = 0, пересчитываем для отображения
        price = Decimal("0.00")
        
        if obj.product:
            # Используем цены из продукта если они не заполнены в возврате
            price_per_unit = obj.price_per_unit or getattr(obj.product, 'price_per_unit', 0)
            price_per_kg = obj.price_per_kg or getattr(obj.product, 'price_per_kg', 0)
            price_per_block = obj.price_per_block or getattr(obj.product, 'price_per_block', 0)
            box_price = obj.box_price or getattr(obj.product, 'box_price', 0)
            
            if price_per_unit and obj.units_count:
                price += Decimal(price_per_unit) * Decimal(obj.units_count)
            if price_per_kg and obj.kg_count:
                price += Decimal(price_per_kg) * Decimal(obj.kg_count)
            if price_per_block and obj.block_count:
                price += Decimal(price_per_block) * Decimal(obj.block_count)
            if box_price and obj.box_count:
                price += Decimal(box_price) * Decimal(obj.box_count)
            
            # Применяем скидку
            if obj.discount_percentage > 0:
                discount_amount = price * (obj.discount_percentage / Decimal('100'))
                price -= discount_amount
        
        return f"{price:.2f} "












class DeliveryResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )

    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )

    price_per_unit = fields.Field(
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )

    kg_count = fields.Field(
        column_name='Кг отправлено',
        attribute='kg_count'
    )
    units_count = fields.Field(
        column_name='Штук отправлено',
        attribute='units_count'
    )
    block_count = fields.Field(
        column_name='Блоков отправлено',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок отправлено',
        attribute='box_count'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )


    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)




    class Meta:
        model = Delivery
        fields = ('dealer',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg','total_price',
        )
        export_order = fields











@admin.register(Delivery)
class DeliveryAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика поставок на склад'
    statistics_date_field = 'sent_at'
    default_date_field = 'sent_at'
    resource_class = DeliveryResource  #ekzel
    form = DeliveryForm             #ekzel

    list_filter = ('dealer','product__category', 'warehouse', 'product', ('sent_at', DateRangeFilter),)

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    def delete_queryset(self, request, queryset):
        with transaction.atomic():
            affected_keys = set(
                (d.dealer_id, d.warehouse_id, d.product_id)
                for d in queryset
            )

            # Удаляем связанные долги
            FactoryDebt.objects.filter(delivery__in=queryset).delete()

            # Удаляем поставки
            count = queryset.count()
            queryset.delete()

            for dealer_id, warehouse_id, product_id in affected_keys:
                deliveries = Delivery.objects.filter(
                    dealer_id=dealer_id,
                    warehouse_id=warehouse_id,
                    product_id=product_id
                )

                aggregated = deliveries.aggregate(
                    units=Sum('units'),
                    kg=Sum('kg'),
                    block_count=Sum('block_count'),
                    block_weight_count=Sum('block_weight_count'),
                    box_count=Sum('box_count'),
                    box_weight_count=Sum('box_weight_count'),
                    units_count=Sum('units_count'),
                    kg_count=Sum('kg_count'),
                )

                # Защита от None
                for key in aggregated:
                    if aggregated[key] is None:
                        if 'count' in key or 'units' in key or 'block' in key or 'box' in key:
                            aggregated[key] = 0
                        else:
                            aggregated[key] = Decimal('0.000')

                wp, created = WarehouseProduct.objects.get_or_create(
                    dealer_id=dealer_id,
                    warehouse_id=warehouse_id,
                    product_id=product_id,
                    defaults={
                        'price_per_unit': 0,
                        'price_per_kg': 0,
                        'units_in_block': 0,
                        'weight_per_block_kg': 0,
                        'blocks_in_box': 0,
                    }
                )

                wp.units = aggregated['units']
                wp.kg = aggregated['kg']
                wp.block_count = aggregated['block_count']
                wp.block_weight_count = aggregated['block_weight_count']
                wp.box_count = aggregated['box_count']
                wp.box_weight_count = aggregated['box_weight_count']
                wp.units_count = aggregated['units_count']
                wp.kg_count = aggregated['kg_count']

                wp.save()

        self.message_user(
            request,
            f"Удалено {count} поставок. Остатки на складе пересчитаны.",
            messages.SUCCESS
        )





    #############gozleg(v1)  search_fields = ['product', 'warehouse', 'dealer', 'id']

    list_display = (
                'id', 'dealer', 'warehouse', 'product', 'sent_at',
                'units', 'kg','units_count','kg_count', 'block_count', 'box_count',

                'price_per_unit', 'price_per_kg',
                'units_in_block', 'weight_per_block_kg', 'blocks_in_box',
                'box_price', 'box_price_by_weight', 'total_price'
            )

            # Указываем все не редактируемые поля в readonly_fields
    readonly_fields = (
                'price_per_unit', 
                'units_in_block', 
                'units_per_box',    
                'blocks_in_box', 
                'block_price',
                'box_price',
                'price_per_kg',
                'weight_per_block_kg',
                'weight_per_box',
                'block_price_by_weight',
                'box_price_by_weight',
                'total_price', 'dealer_percentage',
                'sent_at'
            )

    fieldsets = (
                (None, {
                    'fields': ('dealer', 'warehouse','category','product')
                }),
                ('Количество', {
                    'fields': (
                        'units_count',
                        'kg_count',
                    'block_count', 'box_count', #----- HOKMAN GEREK SUL
                    # 'block_weight_count', 'box_weight_count', poka gerekdal  
                        'units', 'kg',
                        'total_price',
                        'sent_at'
                    )
                }),
                ('Цены и упаковка (только для чтения)', {
                    'fields': (
                'price_per_unit', 
                'units_in_block', 
                'units_per_box',
                'blocks_in_box', 
                'block_price',
                'box_price',
                'price_per_kg',
                'weight_per_block_kg',
            # 'weight_blocks_in_box',
                'weight_per_box',
                'block_price_by_weight',
                'box_price_by_weight',
                'dealer_percentage'
                    ),
                    'classes': ('collapse',),
                    
                }),
            
            )
    class Media:
                js = (
                    'admin/js/jquery.init.js',
                    
                    'admin/js/delivery_auto_fill.js'   # твой JS-скрипт, путь относительно STATIC_URL
                )
    def get_urls(self):
            urls = super().get_urls()
            custom_urls = [
                path(
                    'get-warehouses/',
                    self.admin_site.admin_view(self.get_warehouses_ajax),
                    name='delivery_get_warehouses'
                ),
            ]
            return custom_urls + urls

    def get_warehouses_ajax(self, request):
        dealer_id = request.GET.get('dealer_id')
        warehouses = []

        if dealer_id:
            qs = Warehouse.objects.filter(dealer_id=dealer_id).values('id', 'location')
            warehouses = [{'id': w['id'], 'name': w['location']} for w in qs]

        return JsonResponse({'warehouses': warehouses})











class VehicleResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )
    license_plate = fields.Field(
        column_name='Номерной знак',
        attribute='license_plate'
    )

    class Meta:
        model = Vehicle
        fields = ('dealer', 'salesperson', 'driver', 'license_plate')
        export_order = fields


@admin.register(Vehicle)
class VehicleAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = VehicleResource
    list_display = ('id', 'dealer','salesperson','driver','license_plate',)
    list_filter = ('dealer', 'salesperson')
    search_fields = ('license_plate','salesperson__name','dealer__name')

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter













class VehicleDeliveryResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )
    units_count = fields.Field(
        column_name='Штук',
        attribute='units_count'
    )
    kg_count = fields.Field(
        column_name='Кг',
        attribute='kg_count'
    )
    block_count = fields.Field(
        column_name='Блоков',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок',
        attribute='box_count'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )



    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)


    class Meta:
        model = VehicleDelivery
        fields = (
            'dealer', 'salesperson', 'product', 'driver',
            'units_count','kg_count' ,'block_count', 'box_count','total_price'

        )
        export_order = fields



@admin.register(VehicleDelivery)
class VehicleDeliveryAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика доставок в машину'
    statistics_date_field = 'date_sent'
    default_date_field = 'date_sent'
    resource_class = VehicleDeliveryResource
    form = VehicleDeliveryForm
    class Media:
        js = (
            'https://ajax.googleapis.com/ajax/libs/jquery/2.2.0/jquery.min.js',
            'admin/js/vehicledelivery_autofill.js',
        )

    list_display = ( "dealer","salesperson","driver", "warehouse","product", "total_price","units","units_count","block_count","box_count","kg","kg_count")
    list_filter = ('dealer', 'salesperson', 'product__category','warehouse', 'driver', 'product',('date_sent', DateRangeFilter),)
    search_fields = ("product__name", "driver__name","dealer_name")

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    readonly_fields = (
        "price_per_unit", "price_per_kg",
        "units_in_block", "weight_per_block_kg",
        "blocks_in_box", "units_per_box",
        "weight_per_box",
        "box_price", "box_price_by_weight",
        "total_price"
    )

    fieldsets = (
        ("Основное", {
            "fields": ("dealer", "salesperson", "warehouse", "driver","category", "product", "date_sent")
        }),
        ("Характеристики товара", {
            "classes": ("collapse",),
            "fields": (
                ("price_per_unit", "price_per_kg"),
                ("units_in_block", "weight_per_block_kg"),
                ("blocks_in_box",),
                ("units_per_box", "weight_per_box"),
                ("box_price", "box_price_by_weight"),
            )
        }),
        ("Количество товара ", {
            "fields": (
                ( "units_count", "block_count","box_count"),
                ("kg_count"),
            )
        }),
        ("Итог", {
            "fields": ("units", "kg", "total_price",)
        }),
    )

    change_list_template = "admin/vehicledelivery_changelist.html"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path("import-filtered/", self.import_filtered, name="vehicledelivery_import_filtered"),
        ]
        return custom_urls + urls

    def import_filtered(self, request):
        if request.method == "POST":
            form = VehicleDeliveryImportForm(request.POST, request.FILES)
            if form.is_valid():
                dealer = form.cleaned_data["dealer"]
                salesperson = form.cleaned_data["salesperson"]
                driver = form.cleaned_data["driver"]
                shop = form.cleaned_data["shop"]
                excel_file = form.cleaned_data["excel_file"]

                wb = openpyxl.load_workbook(excel_file)
                sheet = wb.active

                count = 0
                for row in sheet.iter_rows(min_row=2, values_only=True):
                    product_id, kg_count, units_count, block_count, box_count, price_per_kg, price_per_unit, price_per_block, box_price = row

                    obj = VehicleDelivery(
                        dealer=dealer,
                        salesperson=salesperson,
                        driver=driver,
                        shop=shop,
                        product_id=product_id,
                        kg_count=kg_count or 0,
                        units_count=units_count or 0,
                        block_count=block_count or 0,
                        box_count=box_count or 0,
                        price_per_kg=price_per_kg or 0,
                        price_per_unit=price_per_unit or 0,
                        price_per_block=price_per_block or 0,
                        box_price=box_price or 0,
                    )
                    obj.calculate_fields()  # твой CalculationMixin
                    obj.save()
                    count += 1

                messages.success(request, f"Импортировано {count} записей с фильтрами.")
                return redirect("..")
        else:
            form = VehicleDeliveryImportForm()

        return render(request, "admin/vehicledelivery_import.html", {"form": form})


    def get_readonly_fields(self, request, obj=None):
        return super().get_readonly_fields(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "dealer":
            kwargs["queryset"] = Dealer.objects.all()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)

    






class VehicleProductResource(resources.ModelResource):

    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver,'name')
    )
    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    kg_count = fields.Field(
        column_name='Кг на складе',
        attribute='kg_count'
    )
    units_count = fields.Field(
        column_name='Штук на складе',
        attribute='units_count'
    )
    block_count = fields.Field(
        column_name='Блоков на складе',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок на складе',
        attribute='box_count'
    )
    price_per_unit = fields.Field(
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )


    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)



    class Meta:
        model = VehicleProduct
        fields = ('dealer','driver',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg','total_price',
        )
        export_order = fields












@admin.register(VehicleProduct)
class VehicleProductAdmin(RoleBasedAccessMixin, DealerStockStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Остатки в машине'
    resource_class = VehicleProductResource
    list_display = (
        "dealer",
        "driver","salesperson" ,"product",
        "units", "kg",
        "units_count", "kg_count",
        "block_count", "box_count",
        "total_price",         # Сумма одного товара
        "driver_total_sum",    # Сумма всех товаров у этого водителя
    )

    list_filter = ('product__category','dealer', 'salesperson', 'driver','product',('sent_at', DateRangeFilter),)
    search_fields = ("driver__name", "product__name")

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    readonly_fields = (
        "driver", "product",
        "units", "kg",
        "block_count", "box_count",
        "units_count", "kg_count",
        "total_price", "driver_total_sum","sent_at",
    )

    fieldsets = (
        ("Основное", {
            "fields": ("driver", "product","sent_at",)
        }),
        ("Остатки", {
            "fields": (
                ("units_count", "kg_count"),
                ("block_count"),
                ("box_count"),
                ("units", "kg"),
            )
        }),
        ("Суммы", {
            "fields": ("total_price", "driver_total_sum")
        }),
    )

    def driver_total_sum(self, obj):
        total = VehicleProduct.objects.filter(
            driver=obj.driver,
            dealer=obj.dealer,
        ).aggregate(total=Sum('total_price'))['total']
        return total or 0
    driver_total_sum.short_description = "Общая сумма в машине"


    def has_add_permission(self, request):
        # Добавление только через VehicleDelivery, вручную нельзя
        return True #False etsen gosup ya pozup bolmayan etyara

    def has_delete_permission(self, request, obj=None):
        # Удаление запрещено — лучше обновлять через возвраты
        return True #False etsen gosup ya pozup bolmayan etyara



















class VehicleReturnResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )

    warehouse = fields.Field(
        column_name='Склад',
        attribute='warehouse',
        widget=ForeignKeyWidget(Warehouse, 'name')
    )

    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )

    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )

    kg_count = fields.Field(
        column_name='Кг на возврат',
        attribute='kg_count'
    )
    units_count = fields.Field(
        column_name='Штук на возврат',
        attribute='units_count'
    )
    block_count = fields.Field(
        column_name='Блоков на возврат',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок на возврат',
        attribute='box_count'
    )
    price_per_unit = fields.Field(
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )
    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )

    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)
    
    def dehydrate_warehouse(self, obj):
        try:
            return obj.warehouse.name
        except AttributeError:
            return ''

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)

    class Meta:
        model = VehicleReturn
        fields = (
            'dealer', 'warehouse', 'driver',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg', 'total_price',
        )
        export_order = (
            'dealer', 'warehouse', 'driver',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg', 'total_price',
        )





















@admin.register(VehicleReturn)
class VehicleReturnAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика возвратов из машины'
    statistics_date_field = 'date_returned'
    default_date_field = 'date_returned'
    statistics_use_date_only = True
    resource_class = VehicleReturnResource
    form = VehicleReturnForm
    list_display = ("product", "warehouse", "driver", "date_returned", "total_price", "units", "units_count", "block_count", "box_count", "kg", "kg_count")
    list_filter = ('dealer', 'salesperson', 'product__category', 'warehouse', 'driver', 'product', ('date_returned', DateRangeFilter),)
    search_fields = ("product__name", "driver__name")

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    readonly_fields = (
        "units", "kg", "total_price","date_returned",
    )

    fieldsets = (
        ("Основное", {
            "fields": ("dealer","salesperson","warehouse", "driver","category", "product", "date_returned")
        }),
        ("Количество товара", {
            "fields": (
                ("units_count", "block_count", "box_count"),
                "kg_count",
            )
        }),
        ("Результаты", {
            "fields": ("units", "kg", "total_price")
        }),
    )











class WarehouseProductResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )

    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    kg_count = fields.Field(
        column_name='Кг на складе',
        attribute='kg_count'
    )
    units_count = fields.Field(
        column_name='Штук на складе',
        attribute='units_count'
    )
    block_count = fields.Field(
        column_name='Блоков на складе',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок на складе',
        attribute='box_count'
    )
    price_per_unit = fields.Field(    
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )

    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)




    class Meta:
        model = WarehouseProduct
        fields = ('dealer',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg','total_price',
        )
        export_order = fields





@admin.register(WarehouseProduct)
class WarehouseProductAdmin(RoleBasedAccessMixin, DealerStockStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Остатки на складе'
    resource_class = WarehouseProductResource
    list_display = (
        'warehouse', 'product', 'dealer',
        'units_count','kg_count',
        'block_count',
        'box_count',
        'units', 'kg',
        'total_price',
        'warehouse_dealer_total',  # Добавили новое поле
    )
    list_filter = ('product__category','dealer', 'warehouse', 'product',('sent_at', DateRangeFilter),)

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    readonly_fields = (
        'warehouse_dealer_total','sent_at', 
        'weight_per_block_kg', 'blocks_in_box',"units_count", "kg_count","block_count","box_count","units", "kg","total_price", # добавляем readonly_fields
    )
    fieldsets = (
            ("Основное", {
                "fields": ("dealer", "product","sent_at",)
            }),
            ("Остатки", {
                "fields": (
                    ("units_count", "kg_count"),
                    ("block_count"),
                    ("box_count"),
                    ("units", "kg"),
                )
            }),
            ("Суммы", {
                "fields": ("total_price", "warehouse_dealer_total")
            }),
        )

    def warehouse_dealer_total(self, obj):
        # Суммируем total_price для всех товаров на этом складе и у этого дилера
        total = WarehouseProduct.objects.filter(
            warehouse=obj.warehouse,
            dealer=obj.dealer
        ).aggregate(total_sum=Sum('total_price'))['total_sum']
        return total or 0
    warehouse_dealer_total.short_description = "Сумма всех товаров в складе"





class FactoryDebtResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    amount_due = fields.Field(
        column_name='Сумма долга',
        attribute='amount_due'
    )
    date_created = fields.Field(
        column_name='Дата создания',
        attribute='date_created'
    )

    class Meta:
        model = FactoryDebt
        fields = ('dealer', 'amount_due', 'date_created')
        export_order = fields


@admin.register(FactoryDebt)
class FactoryDebtAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, CalculationModelAdmin):
    default_date_field = 'date_created'
    resource_class = FactoryDebtResource
    list_display = ('id', 'dealer', 'amount_due','dealer_total_debt','date_created')
    readonly_fields = ('amount_due', 'date_created')
    list_filter = ('dealer',('date_created', DateRangeFilter),)

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter









class ReturnDeliveryResource(resources.ModelResource):



    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )



    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    kg_count = fields.Field(
        column_name='Кг на Возврат',
        attribute='kg_count'
    )
    units_count = fields.Field(
        column_name='Штук на Возврат',
        attribute='units_count'
    )
    block_count = fields.Field(
        column_name='Блоков на Возврат',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок на Возврат',
        attribute='box_count'
    )
    price_per_unit = fields.Field(    
        column_name='Цена за штуку',
        attribute='price_per_unit'
    )
    price_per_kg = fields.Field(
        column_name='Цена за кг',
        attribute='price_per_kg'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )




    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)




    class Meta:
        model = ReturnDelivery
        fields = ('dealer',
            'product', 'kg_count', 'units_count', 'block_count', 'box_count',
            'price_per_unit', 'price_per_kg','total_price',
        )
        export_order = fields












@admin.register(ReturnDelivery)
class ReturnDeliveryAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerDailyStatisticsMixin, ExportMixin, admin.ModelAdmin):
    statistics_title = 'Статистика возвратов на завод'
    statistics_date_field = 'sent_at'
    default_date_field = 'sent_at'
    resource_class = ReturnDeliveryResource
    form = ReturnDeliveryForm
    list_display = ("dealer", "product", "warehouse", "total_price", "debt_reduction")
    readonly_fields = ("total_price","sent_at")
    fields = (
        "dealer", "warehouse","category" ,"product",
        "units_count", "kg_count", "block_count", "box_count",
        "debt_reduction",
        "total_price","sent_at"
    )
    list_filter = ('dealer','product__category',('sent_at', DateRangeFilter),)

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter












class ShopLogResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    driver = fields.Field(
        column_name='Водитель',
        attribute='driver',
        widget=ForeignKeyWidget(Driver, 'name')
    )

    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )

    coa_code = fields.Field(
        column_name='Код',
        attribute="coa_code"
    )

    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    change_type = fields.Field(
        column_name='Тип изменения',
        attribute='change_type',
    )
    units_count = fields.Field(
        column_name='Штук',
        attribute='units_count'
    )

    kg_count = fields.Field(
        column_name='Кг',
        attribute='kg_count'
    )


    block_count = fields.Field(
        column_name='Блоков',
        attribute='block_count'
    )
    box_count = fields.Field(
        column_name='Коробок',
        attribute='box_count'
    )

    total_price = fields.Field(
        column_name='Сумма',
        attribute='total_price'
    )

    sent_at = fields.Field(
        column_name='Время действии',
        attribute='sent_at'
    )





    def dehydrate_kg_count(self, obj):
        return float(obj.kg_count or 0)

    def dehydrate_units_count(self, obj):
        return int(obj.units_count or 0)

    def dehydrate_block_count(self, obj):
        return int(obj.block_count or 0)

    def dehydrate_box_count(self, obj):
        return int(obj.box_count or 0)

    def dehydrate_price_per_unit(self, obj):
        return float(obj.price_per_unit or 0)

    def dehydrate_price_per_kg(self, obj):
        return float(obj.price_per_kg or 0)

    def dehydrate_total_price(self, obj):
        return float(obj.total_price or 0)


    class Meta:
        model = ShopLog
        fields = (
            'dealer', 'salesperson', 'driver','shop','coa_code','product',
            'units_count', 'kg_count' ,'block_count', 'box_count','total_price','change_type', 'sent_at'
        )
        export_order = fields








@admin.register(ShopLog)
class ShopLogAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin,admin.ModelAdmin):
    default_date_field = 'sent_at'
    resource_class = ShopLogResource
    list_display = ["dealer","salesperson","driver","shop","coa_code","product","change_type","units", "kg", "total_price","units_count","kg_count","block_count","box_count"]
    list_filter = [ "shop", "dealer", "salesperson", "driver", "change_type",('sent_at', DateRangeFilter),]
    search_fields = ["product__name", "shop__name", "dealer__name", "salesperson__name", "driver__name","coa_code"]
    readonly_fields = [field.name for field in ShopLog._meta.fields]

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
























# Форма для выбора фильтров и файла
class VehicleDeliveryImportForm(forms.Form):
    dealer = forms.ModelChoiceField(queryset=Dealer.objects.all(), label="Дилер")
    salesperson = forms.ModelChoiceField(queryset=Salesperson.objects.all(), label="Торговый", required=False)
    driver = forms.ModelChoiceField(queryset=Driver.objects.all(), label="Водитель", required=False)
    shop = forms.ModelChoiceField(queryset=Shop.objects.all(), label="Магазин", required=False)
    excel_file = forms.FileField(label="Excel файл")


















##############PPPPPPULLL


class DealerMoneyResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    
    cash_amount = fields.Field(
        column_name='Наличные',
        attribute='cash_amount'
    )
    
    bank_amount = fields.Field(
        column_name='Банковские счета',
        attribute='bank_amount'
    )
    
    card_amount = fields.Field(
        column_name='Банковские карты',
        attribute='card_amount'
    )
    
    total_amount = fields.Field(
        column_name='Общая сумма',
        attribute='total_amount'
    )
    
    sent_at = fields.Field(
        column_name='Дата обновления',
        attribute='sent_at',
       # widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )
    

    def dehydrate_cash_amount(self, obj):
        return float(obj.cash_amount or 0)
    
    def dehydrate_bank_amount(self, obj):
        return float(obj.bank_amount or 0)
    
    def dehydrate_card_amount(self, obj):
        return float(obj.card_amount or 0)
    
    def dehydrate_total_amount(self, obj):
        return float(obj.total_amount() or 0)
    

    class Meta:
        model = DealerMoney
        fields = (
            'dealer', 'cash_amount', 'bank_amount', 'card_amount', 
            'total_amount','sent_at'
        )
        export_order = fields















@admin.register(DealerMoney)
class DealerMoneyAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin,admin.ModelAdmin):
    default_date_field = 'sent_at'
    resource_class = DealerMoneyResource
    list_display = ['dealer', 'cash_amount', 'bank_amount', 'card_amount', 'trading_pool', 'total_amount', 'sent_at']
    list_filter = ['dealer']
    readonly_fields = ['sent_at']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    
    fieldsets = (
        (None, {
            'fields': ('dealer', 'cash_amount', 'bank_amount', 'card_amount', 'trading_pool')
        }),
    )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('process-payment/', self.admin_site.admin_view(self.process_payment), name='process-payment'),
        ]
        return custom_urls + urls
    
    def process_payment(self, request):
        if request.method == 'POST':
            # Здесь будет логика обработки платежа
            dealer_id = request.POST.get('dealer_id')
            shop_id = request.POST.get('shop_id')
            payment_method = request.POST.get('payment_method')
            amount = request.POST.get('amount')
            
            # Простая реализация для примера
            return JsonResponse({'status': 'success', 'message': 'Платеж обработан'})
        return JsonResponse({'status': 'error', 'message': 'Неверный метод запроса'})
    

    

@admin.register(DealerBalanceSetting)
class DealerBalanceSettingAdmin(RoleBasedAccessMixin, admin.ModelAdmin):
    list_display = ['dealer', 'salesperson_percentage', 'dealer_percentage']
    list_filter = ['dealer']
    search_fields = ['dealer__name']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter


@admin.register(DealerBalanceReport)
class DealerBalanceReportAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, admin.ModelAdmin):
    default_date_field = 'report_date'
    list_display = [
        'dealer', 'report_date', 'result_amount', 'previous_result_amount',
        'difference_from_previous', 'factory_debt_e3', 'shop_balance_f3',
        'warehouse_balance_h3', 'vehicle_balance_i3', 'dealer_cash_j3',
        'dealer_bank_k3', 'daily_shopdelivery_m3',
    ]
    list_filter = ['dealer', ('report_date', DateRangeFilter)]
    search_fields = ['dealer__name']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    readonly_fields = [
        'factory_debt_e3', 'shop_balance_f3', 'warehouse_balance_h3',
        'vehicle_balance_i3', 'dealer_cash_j3', 'dealer_bank_k3', 'dealer_card',
        'daily_shopdelivery_m3', 'salesperson_percentage', 'dealer_percentage',
        'salesperson_percent_amount_f4', 'warehouse_percent_amount_h4',
        'vehicle_percent_amount_i4', 'formula_display', 'result_amount',
        'previous_result_amount', 'difference_from_previous', 'calculated_at',
    ]

    fieldsets = (
        ('Расчет', {
            'fields': ('dealer', 'report_date')
        }),
        ('Excel ячейки', {
            'fields': (
                ('factory_debt_e3', 'shop_balance_f3'),
                ('warehouse_balance_h3', 'vehicle_balance_i3'),
                ('dealer_cash_j3', 'dealer_bank_k3', 'dealer_card'),
                'daily_shopdelivery_m3',
            )
        }),
        ('Проценты', {
            'fields': (
                ('salesperson_percentage', 'dealer_percentage'),
                ('salesperson_percent_amount_f4', 'warehouse_percent_amount_h4', 'vehicle_percent_amount_i4'),
            )
        }),
        ('Итог', {
            'fields': (
                'formula_display', 'result_amount',
                'previous_result_amount', 'difference_from_previous',
                'calculated_at',
            )
        }),
    )

    def formula_display(self, obj):
        if not obj:
            return "Сохраните расчет, чтобы увидеть формулу"
        return (
            f"{obj.shop_balance_f3} - {obj.salesperson_percent_amount_f4} + "
            f"{obj.warehouse_balance_h3} - {obj.warehouse_percent_amount_h4} + "
            f"{obj.vehicle_balance_i3} - {obj.vehicle_percent_amount_i4} + "
            f"{obj.dealer_cash_j3} + {obj.dealer_bank_k3} - {obj.factory_debt_e3} = "
            f"{obj.result_amount}"
        )

    formula_display.short_description = "Формула"

    def save_model(self, request, obj, form, change):
        obj.calculate()
        super().save_model(request, obj, form, change)


class SalespersonMoneyResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    cash_amount = fields.Field(column_name='Наличные', attribute='cash_amount')
    bank_amount = fields.Field(column_name='Счет', attribute='bank_amount')
    card_amount = fields.Field(column_name='Карта', attribute='card_amount')
    total_amount = fields.Field(column_name='Общая сумма', attribute='total_amount')
    sent_at = fields.Field(column_name='Дата создания', attribute='sent_at')

    def dehydrate_cash_amount(self, obj):
        return float(obj.cash_amount or 0)

    def dehydrate_bank_amount(self, obj):
        return float(obj.bank_amount or 0)

    def dehydrate_card_amount(self, obj):
        return float(obj.card_amount or 0)

    def dehydrate_total_amount(self, obj):
        return float(obj.total_amount() or 0)

    class Meta:
        model = SalespersonMoney
        fields = ('dealer', 'salesperson', 'cash_amount', 'bank_amount', 'card_amount', 'total_amount', 'sent_at')
        export_order = fields


@admin.register(SalespersonMoney)
class SalespersonMoneyAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'sent_at'
    resource_class = SalespersonMoneyResource
    list_display = ['salesperson', 'dealer', 'cash_amount', 'bank_amount', 'card_amount', 'total_amount', 'sent_at']
    list_filter = ['dealer', 'salesperson']
    search_fields = ['salesperson__name', 'dealer__name']
    readonly_fields = ['sent_at']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter


class SalespersonDealerPaymentResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    payment_method = fields.Field(column_name='Способ оплаты', attribute='payment_method')
    payment_method_display = fields.Field(column_name='Способ оплаты (текст)', attribute='get_payment_method_display')
    amount = fields.Field(column_name='Сумма', attribute='amount')
    description = fields.Field(column_name='Описание', attribute='description')
    payment_date = fields.Field(
        column_name='Дата оплаты',
        attribute='payment_date',
        widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )
    processed_date = fields.Field(
        column_name='Дата обработки',
        attribute='processed_date',
        widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )

    def dehydrate_amount(self, obj):
        return float(obj.amount or 0)

    def dehydrate_payment_method_display(self, obj):
        return obj.get_payment_method_display()

    class Meta:
        model = SalespersonDealerPayment
        fields = (
            'dealer', 'salesperson', 'payment_method', 'payment_method_display',
            'amount', 'description', 'payment_date', 'processed_date',
        )
        export_order = fields


@admin.register(SalespersonDealerPayment)
class SalespersonDealerPaymentAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'payment_date'
    resource_class = SalespersonDealerPaymentResource
    list_display = ['salesperson', 'dealer', 'amount', 'payment_method', 'card_destination', 'is_processed', 'payment_date', 'processed_date']
    list_filter = ['dealer', 'salesperson', 'payment_method', 'card_destination', 'is_processed', ('payment_date', DateRangeFilter)]
    search_fields = ['salesperson__name', 'dealer__name']
    readonly_fields = ['is_processed', 'processed_date', 'payment_date', 'available_funds_display']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    class Media:
        js = ('admin/js/salesperson_dealer_payment.js',)

    fieldsets = (
        ('Доступные деньги торгового', {
            'fields': ['available_funds_display'],
        }),
        (None, {
            'fields': ('dealer', 'salesperson', 'amount', 'payment_method', 'card_destination', 'description')
        }),
        ('Статус', {
            'fields': ('is_processed', 'processed_date', 'payment_date'),
            'classes': ('collapse',)
        }),
    )

    def format_money_amount(self, amount):
        return str(amount or Decimal('0.00')).replace('.', ',')

    def format_funds(self, money):
        return (
            f"наличные {self.format_money_amount(money.cash_amount)} "
            f"карта {self.format_money_amount(money.card_amount)} "
            f"счет {self.format_money_amount(money.bank_amount)}"
        )

    def available_funds_display(self, obj):
        if obj and obj.salesperson:
            try:
                return self.format_funds(obj.salesperson.money)
            except SalespersonMoney.DoesNotExist:
                return "У торгового пока нет денежного счета"
        return "Выберите торгового"

    available_funds_display.short_description = "Доступные средства"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                'salesperson-funds/<int:salesperson_id>/',
                self.admin_site.admin_view(self.get_salesperson_funds),
                name='salesperson-dealer-payment-funds',
            ),
        ]
        return custom_urls + urls

    def get_salesperson_funds(self, request, salesperson_id):
        try:
            money = SalespersonMoney.objects.get(salesperson_id=salesperson_id)
        except SalespersonMoney.DoesNotExist:
            return JsonResponse({
                'success': False,
                'display': 'У торгового пока нет денежного счета',
            })

        return JsonResponse({
            'success': True,
            'display': self.format_funds(money),
            'cash': self.format_money_amount(money.cash_amount),
            'card': self.format_money_amount(money.card_amount),
            'bank': self.format_money_amount(money.bank_amount),
        })

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.is_processed:
            return [
                'dealer', 'salesperson', 'amount', 'payment_method', 'description',
                'is_processed', 'processed_date', 'payment_date', 'available_funds_display'
            ]
        return super().get_readonly_fields(request, obj)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "salesperson":
            kwargs["queryset"] = Salesperson.objects.filter(money__isnull=False)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class DebtResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )



    amount = fields.Field(
        column_name='Сумма',
        attribute='amount'
    )

    sent_at = fields.Field(
        column_name='Время действии',
        attribute='sent_at'
    )



    def dehydrate_amount(self, obj):
        return float(obj.amount or 0)


    class Meta:
        model = Debt
        fields = (
            'dealer', 'salesperson','shop',
            'amount','sent_at'
        )
        export_order = fields






@admin.register(Debt)
class DebtAdmin(RoleBasedAccessMixin, ExportMixin,admin.ModelAdmin):
    resource_class = DebtResource
    list_display = ['dealer','salesperson','shop', 'amount', 'description', 'sent_at']
    list_filter = ['shop__dealer','shop__salesperson',('sent_at', DateRangeFilter),]
    search_fields = ['shop__name', 'shop__dealer__name', 'shop__salesperson__name']
    readonly_fields = ['sent_at',]

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if 'dealer' not in str(f) and not (isinstance(f, tuple) and 'dealer' in str(f[0]))]

        return list_filter










#targowy magazyna bergisi
@admin.register(SalespersonDebt)
class SalespersonDebtAdmin(RoleBasedAccessMixin, admin.ModelAdmin):
    list_display = ['salesperson', 'shop', 'amount', 'description', 'created_at', 'updated_at']
    list_filter = ['salesperson__dealer', 'created_at', 'salesperson']
    search_fields = ['salesperson__name', 'shop__name', 'salesperson__dealer__name']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['repay_debt_action']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if 'dealer' not in str(f) and not (isinstance(f, tuple) and 'dealer' in str(f[0]))]

        return list_filter
    
    def repay_debt_action(self, request, queryset):
        """Action для погашения долга"""
        amount = Decimal(request.POST.get('repayment_amount', '0'))
        description = request.POST.get('description', '')
        
        if amount <= 0:
            self.message_user(request, "Сумма должна быть больше 0", level='error')
            return
            
        repaid_count = 0
        for debt in queryset:
            if debt.repay_debt(amount, description):
                repaid_count += 1
                
        self.message_user(request, f"Погашено долгов: {repaid_count}")
    
    repay_debt_action.short_description = "Погасить часть долга"








class DebtInline(admin.TabularInline):
    model = Debt
    extra = 1


class SalespersonDebtInline(admin.TabularInline):
    model = SalespersonDebt
    extra = 1

class ShopShelfInline(admin.TabularInline):
    """Инлайн для полок магазина в форме создания магазина"""
    model = ShopShelf
    extra = 1
    fields = ('name', 'quantity')


class ShopFridgeInline(admin.TabularInline):
    """Инлайн для холодильника магазина в форме создания магазина"""
    model = ShopFridge
    extra = 1
    fields = ('quantity', 'description')

class PaymentLogInline(admin.TabularInline):
    model = PaymentLog
    extra = 0
    readonly_fields = ['created_at']
    can_delete = False


    def total_debt_to_shop(self, obj):
        return obj.total_debt_to_shop()
    total_debt_to_shop.short_description = 'Долг магазину'


@admin.register(PaymentLog)
class PaymentLogAdmin(RoleBasedAccessMixin, admin.ModelAdmin):
    list_display = ['dealer', 'shop', 'salesperson', 'payment_method', 'amount', 'created_at']
    list_filter = ['payment_method', 'created_at', 'dealer']
    readonly_fields = ['created_at']
    search_fields = ['dealer__name', 'shop__name', 'salesperson__name']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter











class ShopResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    name = fields.Field(
        column_name='Название магазина',
        attribute='name'
    )
    owner_name = fields.Field(
        column_name='Владелец',
        attribute='owner_name'
    )
    phone = fields.Field(
        column_name='Телефон',
        attribute='phone'
    )
    location = fields.Field(
        column_name='Адрес',
        attribute='location'
    )
    coa_code = fields.Field(
        column_name='Код магазина',
        attribute='coa_code'
    )
    initial_debt = fields.Field(
        column_name='Начальный долг',
        attribute='initial_debt'
    )

    class Meta:
        model = Shop
        fields = ('dealer', 'salesperson', 'name', 'owner_name', 'phone', 'location', 'coa_code', 'initial_debt')
        export_order = fields


@admin.register(Shop)
class ShopAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = ShopResource
    class Media:
        js = ('admin/js/shop_autocode.js',)

    list_display = ('id', 'name', 'dealer', 'salesperson', 'total_debt', 'coa_code', 'initial_debt', 'has_shelf_display', 'has_fridge_display')
    list_filter = ('dealer', 'salesperson')
    search_fields = ('name', 'coa_code')
    readonly_fields = ['generate_code_button']
    inlines = [DebtInline, SalespersonDebtInline, ShopShelfInline, ShopFridgeInline]

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    fieldsets = (
        (None, {
            'fields': (
                'dealer',
                'salesperson',
                'name',
                'owner_name',
                'phone',
                'location',
                'initial_debt',
                'coa_code',
                'generate_code_button',
            )
        }),
    )

    def has_shelf_display(self, obj):
        """Отображает наличие полок"""
        shelves = obj.shelves.all()
        if shelves.exists():
            return f"Да ({shelves.count()})"
        return "Нет"
    has_shelf_display.short_description = "Полки"

    def has_fridge_display(self, obj):
        """Отображает наличие холодильника"""
        fridges = obj.fridges.all()
        if fridges.exists():
            total_quantity = sum(fridge.quantity for fridge in fridges)
            return f"Да ({total_quantity})"
        return "Нет"
    has_fridge_display.short_description = "Холодильник"

    def generate_code_button(self, obj):
        return mark_safe('<button type="button" class="button" id="generate-code-btn">Сгенерировать код</button>')
    generate_code_button.short_description = "Генерация кода"

    def total_debt(self, obj):
        return obj.total_debt()
    total_debt.short_description = 'Общий долг'

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('get-next-shop-code/',
                self.admin_site.admin_view(self.generate_shop_code),
                name='get_next_shop_code'),
        ]
        return custom_urls + urls

    def generate_shop_code(self, request):
        next_code = Shop().generate_new_code()
        return JsonResponse({'coa_code': next_code})

    def get_shop_info(self, request, shop_id):
        shop = get_object_or_404(Shop, id=shop_id)
        data = {
            'id': shop.id,
            'name': shop.name,
            'coa_code': shop.coa_code,
            'dealer': shop.dealer.name,
            'total_debt': float(shop.total_debt()),
        }
        return JsonResponse(data)

    def formfield_for_dbfield(self, db_field, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        if db_field.name == 'coa_code':
            formfield.widget.attrs['readonly'] = True
        return formfield


class ShopShelfResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='shop',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    name = fields.Field(
        column_name='Название полки',
        attribute='name'
    )
    quantity = fields.Field(
        column_name='Количество',
        attribute='quantity'
    )

    class Meta:
        model = ShopShelf
        fields = ('dealer', 'shop', 'name', 'quantity')
        export_order = fields


class ShopFridgeResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='shop',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    quantity = fields.Field(
        column_name='Количество',
        attribute='quantity'
    )
    description = fields.Field(
        column_name='Описание',
        attribute='description'
    )

    class Meta:
        model = ShopFridge
        fields = ('dealer', 'shop', 'quantity', 'description')
        export_order = fields


@admin.register(ShopShelf)
class ShopShelfAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = ShopShelfResource
    list_display = ('shop', 'name', 'quantity')
    list_filter = ('shop__dealer', 'shop')
    search_fields = ('name', 'shop__name', 'shop__dealer__name')

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if 'dealer' not in str(f) and not (isinstance(f, tuple) and 'dealer' in str(f[0]))]

        return list_filter


@admin.register(ShopFridge)
class ShopFridgeAdmin(RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    resource_class = ShopFridgeResource
    list_display = ('shop', 'quantity', 'description')
    list_filter = ('shop__dealer', 'shop')
    search_fields = ('shop__name', 'shop__dealer__name', 'description')

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if 'dealer' not in str(f) and not (isinstance(f, tuple) and 'dealer' in str(f[0]))]

        return list_filter











class ShopPaymentResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    
    shop_code = fields.Field(
        column_name='Код магазина',
        attribute='shop_code'
    )
    
    current_debt = fields.Field(
        column_name='Текущий долг',
        attribute='current_debt'
    )
    
    payment_method = fields.Field(
        column_name='Способ оплаты',
        attribute='payment_method'
    )
    
    payment_method_display = fields.Field(
        column_name='Способ оплаты (текст)',
        attribute='get_payment_method_display'
    )
    
    amount = fields.Field(
        column_name='Сумма оплаты',
        attribute='amount'
    )
    
    description = fields.Field(
        column_name='Описание',
        attribute='description'
    )
    
    payment_date = fields.Field(
        column_name='Дата оплаты',
        attribute='payment_date',
        widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )

    def dehydrate_current_debt(self, obj):
        return float(obj.current_debt or 0)
    
    def dehydrate_amount(self, obj):
        return float(obj.amount or 0)
    
    def dehydrate_payment_method_display(self, obj):
        return obj.get_payment_method_display()
    
    def dehydrate_shop_info(self, obj):
        """Дополнительная информация о магазине"""
        if obj.shop:
            return f"{obj.shop.name} ({obj.shop.coa_code}) - {obj.shop.owner_name}"
        return ""

    class Meta:
        model = ShopPayment
        fields = (
            'dealer', 'salesperson', 'shop', 'shop_code', 
            'current_debt', 'payment_method', 'payment_method_display',
            'amount', 'description', 'payment_date'
        )
        export_order = fields



#targowy magazyndan pul alyar

@admin.register(ShopPayment)
class ShopPaymentAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, DealerPaymentStatisticsMixin, ExportMixin,admin.ModelAdmin):
    default_date_field = 'payment_date'
    resource_class = ShopPaymentResource
    form = ShopPaymentForm

    list_display = ['shop', 'dealer', 'salesperson', 'amount', 'payment_method', 'payment_date',]
    list_filter = ['payment_method', 'payment_date', 'dealer', 'salesperson', ('payment_date',DateRangeFilter),]
    readonly_fields = ['payment_date']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    class Media:
        js = ('js/shop_payment.js',
            'js/shop_payment_confirm.js',
            )

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('get_shop_info/<int:shop_id>/', self.admin_site.admin_view(self.get_shop_info), name='shoppayment_get_shop_info'),
        ]
        return custom_urls + urls

    def get_shop_info(self, request, shop_id):
        """AJAX view для получения информации о магазине (долг и код)"""
        from django.http import JsonResponse
        try:
            shop = Shop.objects.get(id=shop_id)
            debt_amount = shop.total_debt()

            return JsonResponse({
                'success': True,
                'debt': str(debt_amount),
                'shop_code': shop.coa_code or '',
                'shop_name': shop.name
            })
        except Shop.DoesNotExist:
            return JsonResponse({
                'success': False,
                'error': 'Магазин не найден'
            })

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ['dealer', 'salesperson', 'shop',
                   'payment_method', 'amount', 'description', 'payment_date',
                   'current_debt', 'shop_code']
        return ['payment_date']
    
    def save_model(self, request, obj, form, change):
        # Вызываем clean для автоматического заполнения полей перед сохранением
        obj.clean()
        super().save_model(request, obj, form, change)
    
    def has_change_permission(self, request, obj=None):
        # Запрещаем редактирование после создания
        if obj:
            return False
        return super().has_change_permission(request, obj)
    





class FactoryPaymentResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    
    amount = fields.Field(
        column_name='Сумма платежа',
        attribute='amount'
    )
    
    payment_method = fields.Field(
        column_name='Способ оплаты',
        attribute='payment_method'
    )
    
    payment_method_display = fields.Field(
        column_name='Способ оплаты (текст)',
        attribute='get_payment_method_display'
    )
    
    description = fields.Field(
        column_name='Описание',
        attribute='description'
    )
    
    payment_date = fields.Field(
        column_name='Дата платежа',
        attribute='payment_date',
        widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )
    
    processed_date = fields.Field(
        column_name='Дата обработки',
        attribute='processed_date',
        widget=DateTimeWidget(format='%d.%m.%Y %H:%M:%S')
    )
    


    def dehydrate_amount(self, obj):
        return float(obj.amount or 0)
    
    def dehydrate_payment_method_display(self, obj):
        return obj.get_payment_method_display()

    class Meta:
        model = FactoryPayment
        fields = (
            'dealer', 'amount', 'payment_method', 'payment_method_display',
            'description', 'payment_date', 'processed_date', 
            
        )
        export_order = fields





















##Diler zawoda pul ugratyar



@admin.register(FactoryPayment)
class FactoryPaymentAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin,admin.ModelAdmin):
    default_date_field = 'payment_date'

    resource_class = FactoryPaymentResource
    list_display = ['dealer', 'amount', 'payment_method', 'is_processed', 'payment_date', 'processed_date']
    list_filter = ['dealer', 'payment_method', 'is_processed', ('payment_date', DateRangeFilter)]
    readonly_fields = ['is_processed', 'processed_date', 'payment_date', 'available_funds_display']
    actions = ['process_selected_payments']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    
    fieldsets = (
        ('Информация о средствах', {
            'fields': ['available_funds_display'],
            'classes': ['collapse']
        }),
        (None, {
            'fields': ('dealer', 'amount', 'payment_method', 'description')
        }),
        ('Статус', {
            'fields': ('is_processed', 'processed_date', 'payment_date'),
            'classes': ('collapse',)
        }),
    )
    
    def available_funds_display(self, obj):
        """Отображение доступных средств"""
        if obj and obj.dealer:
            funds_info = obj.get_available_funds_info()
            return (
                f"Наличные: {funds_info['cash']} | "
                f"Банк: {funds_info['bank']} | "
                f"Карта: {funds_info['card']} | "
                f"Всего: {funds_info['total']}"
            )
        return "Не указан дилер"
    available_funds_display.short_description = "Доступные средства"
    
    def get_readonly_fields(self, request, obj=None):
        if obj and obj.is_processed:
            # Если платеж уже обработан, все поля только для чтения
            return ['dealer', 'amount', 'payment_method', 'description', 
                   'is_processed', 'processed_date', 'payment_date', 'available_funds_display']
        return super().get_readonly_fields(request, obj)
    
    def add_view(self, request, form_url='', extra_context=None):
        """Добавляем информацию о средствах при создании"""
        extra_context = extra_context or {}
        if 'dealer' in request.GET:
            try:
                dealer = Dealer.objects.get(pk=request.GET['dealer'])
                dealer_money = DealerMoney.objects.get(dealer=dealer)
                extra_context['available_funds'] = dealer_money.get_available_funds_display()
            except (Dealer.DoesNotExist, DealerMoney.DoesNotExist):
                pass
        return super().add_view(request, form_url, extra_context)
    
    def change_view(self, request, object_id, form_url='', extra_context=None):
        """Добавляем информацию о средствах при изменении"""
        extra_context = extra_context or {}
        try:
            payment = FactoryPayment.objects.get(pk=object_id)
            extra_context['available_funds'] = payment.get_available_funds_info()
        except FactoryPayment.DoesNotExist:
            pass
        return super().change_view(request, object_id, form_url, extra_context)
    
    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        """Фильтрация дилеров у которых есть денежный счет"""
        if db_field.name == "dealer":
            # Только дилеры с созданным денежным счетом
            dealers_with_money = Dealer.objects.filter(money__isnull=False)
            kwargs["queryset"] = dealers_with_money
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
    


@admin.register(ExpenseType)
class ExpenseTypeAdmin(RoleBasedAccessMixin, admin.ModelAdmin):
    list_display = ['name', 'is_system']
    search_fields = ['name']
    readonly_fields = ['is_system']

    def has_delete_permission(self, request, obj=None):
        if obj and obj.is_system:
            return False
        return super().has_delete_permission(request, obj)


@admin.register(DealerExpense)
class DealerExpenseAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'expense_date'
    list_display = [
        'dealer', 'expense_type', 'category', 'amount', 'source',
        'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
        'is_processed', 'is_auto_record', 'expense_date',
    ]
    list_filter = [
        'dealer', 'expense_type', 'category', 'source', 'is_processed',
        'is_auto_record', ('expense_date', DateRangeFilter),
    ]
    search_fields = ['dealer__name', 'description', 'expense_type__name']
    readonly_fields = [
        'is_processed', 'processed_date', 'expense_date', 'is_auto_record',
        'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
        'deduction_preview_display',
    ]

    fieldsets = (
        ('Предпросмотр списания', {
            'fields': ['deduction_preview_display'],
        }),
        (None, {
            'fields': (
                'dealer', 'expense_type', 'category', 'salesperson',
                'amount', 'source', 'description',
            ),
        }),
        ('Результат', {
            'fields': (
                'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
                'is_processed', 'processed_date', 'expense_date', 'is_auto_record',
            ),
            'classes': ('collapse',),
        }),
    )

    def deduction_preview_display(self, obj):
        if not obj or not obj.dealer_id or not obj.amount:
            return "Заполните дилера и сумму"
        preview = obj.get_deduction_preview()
        return (
            f"Доступно от торговых: {preview['trading_pool_available']} | "
            f"Списание: торговые {preview['from_trading']}, "
            f"наличные {preview['from_cash']}, счёт {preview['from_account']}"
        )

    deduction_preview_display.short_description = "Предпросмотр списания"

    def save_model(self, request, obj, form, change):
        # Проверка баланса денег дилера перед сохранением
        if obj.dealer and obj.amount:
            try:
                money = DealerMoney.objects.get(dealer=obj.dealer)
                current_total = money.total_amount()
                if obj.amount > current_total:
                    deficit = obj.amount - current_total
                    messages.warning(
                        request,
                        f"⚠️ ВНИМАНИЕ: Сумма расхода ({obj.amount} TMT) превышает общие доступные средства дилера ({current_total} TMT). "
                        f"Баланс уйдёт в минус на -{deficit} TMT! (Наличные: {money.cash_amount}, Счёт: {money.bank_amount}, Карта: {money.card_amount})"
                    )
            except DealerMoney.DoesNotExist:
                messages.warning(
                    request,
                    f"⚠️ ВНИМАНИЕ: У дилера {obj.dealer.name} нет созданного денежного счёта! Баланс уйдёт в минус на -{obj.amount} TMT!"
                )
        super().save_model(request, obj, form, change)

    def get_readonly_fields(self, request, obj=None):
        if obj and (obj.is_processed or obj.is_auto_record):
            return [
                'dealer', 'expense_type', 'category', 'salesperson',
                'amount', 'source', 'description',
                'is_processed', 'processed_date', 'expense_date', 'is_auto_record',
                'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
                'deduction_preview_display',
            ]
        return super().get_readonly_fields(request, obj)


@admin.register(AccountWithdrawal)
class AccountWithdrawalAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'withdrawal_date'
    list_display = [
        'dealer', 'amount', 'bank_commission_percent', 'bank_commission_amount',
        'net_cash_amount', 'bank_balance_after', 'is_processed', 'withdrawal_date',
    ]
    list_filter = ['dealer', 'is_processed', ('withdrawal_date', DateRangeFilter)]
    search_fields = ['dealer__name', 'description']
    readonly_fields = [
        'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
        'expense', 'is_processed', 'processed_date', 'withdrawal_date',
        'preview_display', 'available_funds_display',
    ]

    fieldsets = (
        ('Средства дилера', {
            'fields': ['available_funds_display'],
        }),
        ('Предпросмотр', {
            'fields': ['preview_display'],
        }),
        (None, {
            'fields': ('dealer', 'amount', 'bank_commission_percent', 'description'),
        }),
        ('Результат', {
            'fields': (
                'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
                'expense', 'is_processed', 'processed_date', 'withdrawal_date',
            ),
            'classes': ('collapse',),
        }),
    )

    def available_funds_display(self, obj):
        if obj and obj.dealer:
            try:
                money = obj.dealer.money
                return (
                    f"Счёт: {money.bank_amount} | Наличные: {money.cash_amount} | "
                    f"От торговых: {money.trading_pool}"
                )
            except DealerMoney.DoesNotExist:
                return "Нет денежного счёта"
        return "Выберите дилера"

    available_funds_display.short_description = "Деньги дилера"

    def preview_display(self, obj):
        if not obj or not obj.amount:
            return "Заполните сумму вывода"
        commission = obj.calculate_commission() if obj.amount else Decimal('0.00')
        net = obj.calculate_net_cash() if obj.amount else Decimal('0.00')
        try:
            bank = obj.dealer.money.bank_amount if obj.dealer_id else Decimal('0.00')
        except DealerMoney.DoesNotExist:
            bank = Decimal('0.00')
        after = bank - (obj.amount or Decimal('0.00'))
        return (
            f"Комиссия: {commission} | На наличные: {net} | "
            f"Остаток на счёте после вывода: {after}"
        )

    preview_display.short_description = "Предпросмотр вывода"

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.is_processed:
            return [
                'dealer', 'amount', 'bank_commission_percent', 'description',
                'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
                'expense', 'is_processed', 'processed_date', 'withdrawal_date',
                'preview_display', 'available_funds_display',
            ]
        return super().get_readonly_fields(request, obj)


@admin.register(AccountDeposit)
class AccountDepositAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'deposit_date'
    list_display = [
        'dealer', 'cash_amount', 'bank_commission_percent', 'bank_commission_amount',
        'net_bank_amount', 'cash_balance_after', 'is_processed', 'deposit_date',
    ]
    list_filter = ['dealer', 'is_processed', ('deposit_date', DateRangeFilter)]
    search_fields = ['dealer__name', 'description']
    readonly_fields = [
        'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
        'expense', 'is_processed', 'processed_date', 'deposit_date',
        'preview_display', 'available_funds_display',
    ]

    fieldsets = (
        ('Средства дилера', {
            'fields': ['available_funds_display'],
        }),
        ('Предпросмотр', {
            'fields': ['preview_display'],
        }),
        (None, {
            'fields': ('dealer', 'cash_amount', 'bank_commission_percent', 'description'),
        }),
        ('Результат', {
            'fields': (
                'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
                'expense', 'is_processed', 'processed_date', 'deposit_date',
            ),
            'classes': ('collapse',),
        }),
    )

    def available_funds_display(self, obj):
        if obj and obj.dealer:
            try:
                money = obj.dealer.money
                return (
                    f"Счёт: {money.bank_amount} | Наличные: {money.cash_amount} | "
                    f"От торговых: {money.trading_pool}"
                )
            except DealerMoney.DoesNotExist:
                return "Нет денежного счёта"
        return "Выберите дилера"

    available_funds_display.short_description = "Деньги дилера"

    def preview_display(self, obj):
        if not obj or not obj.cash_amount:
            return "Заполните сумму наличных"
        commission = obj.calculate_commission() if obj.cash_amount else Decimal('0.00')
        net = obj.calculate_net_bank() if obj.cash_amount else Decimal('0.00')
        try:
            cash = obj.dealer.money.cash_amount if obj.dealer_id else Decimal('0.00')
        except DealerMoney.DoesNotExist:
            cash = Decimal('0.00')
        after = cash - (obj.cash_amount or Decimal('0.00'))
        return (
            f"Комиссия: {commission} | На счёт: {net} | "
            f"Остаток наличных после внесения: {after}"
        )

    preview_display.short_description = "Предпросмотр внесения"

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.is_processed:
            return [
                'dealer', 'cash_amount', 'bank_commission_percent', 'description',
                'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
                'expense', 'is_processed', 'processed_date', 'deposit_date',
                'preview_display', 'available_funds_display',
            ]
        return super().get_readonly_fields(request, obj)


@admin.register(DealerTradeStatistics)
class DealerTradeStatisticsAdmin(RoleBasedAccessMixin, admin.ModelAdmin):
    """Админ-интерфейс для статистики торговли дилеров"""
    change_list_template = 'admin/dealertradestatistics_changelist.html'

    list_display = [
        'dealer', 'report_date',
        'today_trade_total_display',
        'yesterday_trade_total_display',
        'calculated_at'
    ]
    list_filter = [
        'dealer',
        ('report_date', DateRangeFilter),
    ]
    search_fields = ['dealer__name']

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]
            elif role == 'salesperson':
                # Убираем фильтр по дилеру для торгового
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        
        # Получаем ID дилера из роли или фильтра
        dealer_id = get_dealer_id_from_request(request)
        
        if dealer_id:
            # Если дилер выбран (автоматически или через фильтр)
            today = date.today()
            yesterday = today - timedelta(days=1)
            
            # Получаем статистику за сегодня
            today_stats = self.model.objects.filter(
                dealer_id=dealer_id,
                report_date=today
            ).first()
            
            # Получаем статистику за вчера
            yesterday_stats = self.model.objects.filter(
                dealer_id=dealer_id,
                report_date=yesterday
            ).first()
            
            # Формируем данные для шаблона
            extra_context.update({
                'dealer_selected': True,
                'today_delivery': today_stats.today_delivery_total if today_stats else Decimal('0.00'),
                'today_return': today_stats.today_return_total if today_stats else Decimal('0.00'),
                'today_trade': today_stats.today_trade_total if today_stats else Decimal('0.00'),
                'yesterday_trade': yesterday_stats.yesterday_trade_total if yesterday_stats else Decimal('0.00'),
            })
        else:
            # Если дилер не выбран
            extra_context.update({
                'dealer_selected': False,
                'today_delivery': Decimal('0.00'),
                'today_return': Decimal('0.00'),
                'today_trade': Decimal('0.00'),
                'yesterday_trade': Decimal('0.00'),
            })
        
        return super().changelist_view(request, extra_context)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        
        if not request.user.is_authenticated:
            return qs
            
        if request.user.is_superuser:
            return qs
            
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            
            # Роль admin имеет полные права
            if role == 'admin':
                return qs
            
            # Диллер видит только свои данные
            if role == 'dealer' and hasattr(request.user, 'dealer'):
                return qs.filter(dealer=request.user.dealer)
            
            # Торговый видит данные своего дилера
            if role == 'salesperson' and hasattr(request.user, 'salesperson'):
                if hasattr(request.user.salesperson, 'dealer'):
                    return qs.filter(dealer=request.user.salesperson.dealer)
        
        return qs
    readonly_fields = [
        'dealer', 'report_date',
        'today_delivery_total', 'today_return_total', 'today_trade_total',
        'yesterday_delivery_total', 'yesterday_return_total', 'yesterday_trade_total',
        'calculated_at'
    ]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('dealer', 'report_date', 'calculated_at')
        }),
        ('Сегодняшняя торговля', {
            'fields': (
                'today_delivery_total',
                'today_return_total',
                'today_trade_total'
            )
        }),
        ('Вчерашняя торговля', {
            'fields': (
                'yesterday_delivery_total',
                'yesterday_return_total',
                'yesterday_trade_total'
            )
        }),
    )
    
    actions = ['recalculate_selected']
    
    def today_trade_total_display(self, obj):
        """Отображение сегодняшней торговли с цветовой индикацией"""
        value = obj.today_trade_total
        if value > 0:
            return f"{value:.2f} ✓"
        elif value < 0:
            return f"{value:.2f} ✗"
        return f"{value:.2f}"
    today_trade_total_display.short_description = "Сегодня (доставки - возвраты)"
    
    def yesterday_trade_total_display(self, obj):
        """Отображение вчерашней торговли с цветовой индикацией"""
        value = obj.yesterday_trade_total
        if value > 0:
            return f"{value:.2f} ✓"
        elif value < 0:
            return f"{value:.2f} ✗"
        return f"{value:.2f}"
    yesterday_trade_total_display.short_description = "Вчера (доставки - возвраты)"
    
    def recalculate_selected(self, request, queryset):
        """Пересчет выбранной статистики"""
        count = 0
        for stat in queryset:
            stat.calculate()
            stat.save()
            count += 1
        self.message_user(request, f"Пересчитано {count} записей статистики.")
    recalculate_selected.short_description = "Пересчитать выбранную статистику"

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        from datetime import date

        dealer_id = get_dealer_id_from_request(request)
        extra_context['dealer_selected'] = bool(dealer_id)

        if dealer_id:
            today = date.today()
            stat = DealerTradeStatistics.objects.filter(
                dealer_id=dealer_id,
                report_date=today,
            ).first()
            if stat:
                extra_context['today_delivery'] = stat.today_delivery_total
                extra_context['today_return'] = stat.today_return_total
                extra_context['today_trade'] = stat.today_trade_total
                extra_context['yesterday_trade'] = stat.yesterday_trade_total
            else:
                extra_context['today_delivery'] = Decimal('0.00')
                extra_context['today_return'] = Decimal('0.00')
                extra_context['today_trade'] = Decimal('0.00')
                extra_context['yesterday_trade'] = Decimal('0.00')

        return super().changelist_view(request, extra_context=extra_context)
    
    def has_add_permission(self, request):
        """Запрещаем ручное добавление - статистика создается автоматически"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Разрешаем только пересчет через actions"""
        return True
    
    def has_delete_permission(self, request, obj=None):
        """Запрещаем удаление"""
        return False


class ShopBalanceResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    balance_date = fields.Field(
        column_name='Дата остатка',
        attribute='balance_date'
    )
    debt_amount = fields.Field(
        column_name='Долг магазина (нам)',
        attribute='debt_amount'
    )
    credit_amount = fields.Field(
        column_name='Переплата (мы должны магазину)',
        attribute='credit_amount'
    )
    current_balance = fields.Field(
        column_name='Текущий остаток',
        attribute='current_balance'
    )
    deliveries_total = fields.Field(
        column_name='Доставки за день',
        attribute='deliveries_total'
    )
    returns_total = fields.Field(
        column_name='Возвраты за день',
        attribute='returns_total'
    )
    payments_total = fields.Field(
        column_name='Платежи за день',
        attribute='payments_total'
    )
    
    def dehydrate_debt_amount(self, obj):
        return float(obj.debt_amount or 0)
    
    def dehydrate_credit_amount(self, obj):
        return float(obj.credit_amount or 0)
    
    def dehydrate_current_balance(self, obj):
        return float(obj.current_balance or 0)
    
    def dehydrate_deliveries_total(self, obj):
        return float(obj.deliveries_total or 0)
    
    def dehydrate_returns_total(self, obj):
        return float(obj.returns_total or 0)
    
    def dehydrate_payments_total(self, obj):
        return float(obj.payments_total or 0)
    
    class Meta:
        model = ShopBalance
        fields = (
            'dealer', 'salesperson', 'shop', 'balance_date',
            'debt_amount', 'credit_amount', 'current_balance',
            'deliveries_total', 'returns_total', 'payments_total'
        )
        export_order = fields


@admin.register(ShopBalance)
class ShopBalanceAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'balance_date'
    statistics_title = 'Статистика баланса магазинов'
    resource_class = ShopBalanceResource
    change_list_template = 'admin/shopbalance_changelist.html'

    list_display = ('dealer', 'shop', 'balance_date', 'debt_amount_display',
                   'credit_amount_display', 'deliveries_total', 'returns_total', 'payments_total')
    list_filter = ('dealer', 'shop', ('balance_date', DateRangeFilter))
    search_fields = ('shop__name', 'dealer__name', 'salesperson__name')

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]
            elif role == 'salesperson':
                # Убираем фильтр по дилеру для торгового
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}

        dealer_id = get_dealer_id_from_request(request)
        extra_context['dealer_selected'] = bool(dealer_id)

        today = date.today()
        yesterday = today - timedelta(days=1)
        extra_context['today'] = today
        extra_context['yesterday'] = yesterday

        if dealer_id:
            extra_context['today_total'] = ShopBalance.objects.filter(
                dealer_id=dealer_id,
                balance_date=today,
            ).aggregate(total=Sum('current_balance'))['total'] or Decimal('0.00')

            extra_context['yesterday_total'] = ShopBalance.objects.filter(
                dealer_id=dealer_id,
                balance_date=yesterday,
            ).aggregate(total=Sum('current_balance'))['total'] or Decimal('0.00')

            extra_context['total_minuses'] = DealerMinus.objects.filter(
                dealer_id=dealer_id,
            ).aggregate(total=Sum('current_minus'))['total'] or Decimal('0.00')

        return super().changelist_view(request, extra_context=extra_context)
    
    readonly_fields = ('dealer', 'salesperson', 'shop', 'balance_date', 
                      'debt_amount', 'credit_amount', 'current_balance',
                      'deliveries_total', 'returns_total', 
                      'payments_total', 'created_at', 'updated_at')
    
    fieldsets = (
        ("Основное", {
            "fields": ("dealer", "salesperson", "shop", "balance_date")
        }),
        ("Остатки", {
            "fields": ("debt_amount", "credit_amount", "current_balance", 
                      "deliveries_total", "returns_total", "payments_total")
        }),
        ("Дополнительно", {
            "fields": ("description", "created_at", "updated_at")
        }),
    )
    
    def debt_amount_display(self, obj):
        """Отображение долга магазина"""
        if obj.debt_amount > 0:
            return f"{obj.debt_amount:.2f} "
        return "0.00 ₽"
    debt_amount_display.short_description = "Долг магазина"

    def credit_amount_display(self, obj):
        """Отображение переплаты (мы должны магазину)"""
        if obj.credit_amount > 0:
            return f"-{obj.credit_amount:.2f} "
        return "0.00 ₽"
    credit_amount_display.short_description = "Переплата (минус перед суммой)"
    
    def current_balance_display(self, obj):
        """Отображение текущего остатка"""
        value = obj.current_balance
        return f"{value:.2f} "
    current_balance_display.short_description = "Текущий остаток"
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('dealer', 'salesperson', 'shop')
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}

        dealer_id = get_dealer_id_from_request(request)
        extra_context['dealer_selected'] = bool(dealer_id)

        today = date.today()
        yesterday = today - timedelta(days=1)
        extra_context['today'] = today
        extra_context['yesterday'] = yesterday

        if dealer_id:
            extra_context['today_total'] = ShopBalance.objects.filter(
                dealer_id=dealer_id,
                balance_date=today,
            ).aggregate(total=Sum('current_balance'))['total'] or Decimal('0.00')

            extra_context['yesterday_total'] = ShopBalance.objects.filter(
                dealer_id=dealer_id,
                balance_date=yesterday,
            ).aggregate(total=Sum('current_balance'))['total'] or Decimal('0.00')

            extra_context['total_minuses'] = DealerMinus.objects.filter(
                dealer_id=dealer_id,
            ).aggregate(total=Sum('current_minus'))['total'] or Decimal('0.00')

        return super().changelist_view(request, extra_context=extra_context)
    
    def has_add_permission(self, request):
        """Запрещаем ручное добавление - остатки создаются автоматически"""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Разрешаем только просмотр"""
        return False


class DealerMinusResource(resources.ModelResource):
    dealer = fields.Field(
        column_name='Дилер',
        attribute='dealer',
        widget=ForeignKeyWidget(Dealer, 'name')
    )
    salesperson = fields.Field(
        column_name='Торговый представитель',
        attribute='salesperson',
        widget=ForeignKeyWidget(Salesperson, 'name')
    )
    shop = fields.Field(
        column_name='Магазин',
        attribute='shop',
        widget=ForeignKeyWidget(Shop, 'name')
    )
    minus_date = fields.Field(
        column_name='Дата минуса',
        attribute='minus_date'
    )
    current_minus = fields.Field(
        column_name='Текущий минус',
        attribute='current_minus'
    )
    product = fields.Field(
        column_name='Продукт',
        attribute='product',
        widget=ForeignKeyWidget(Product, 'name')
    )
    product_cost = fields.Field(
        column_name='Стоимость продукта',
        attribute='product_cost'
    )
    product_paid = fields.Field(
        column_name='Заплачено за продукт',
        attribute='product_paid'
    )
    minus_amount = fields.Field(
        column_name='Сумма минуса',
        attribute='minus_amount'
    )
    reason = fields.Field(
        column_name='Причина',
        attribute='reason'
    )
    
    def dehydrate_current_minus(self, obj):
        return float(obj.current_minus or 0)
    
    def dehydrate_product_cost(self, obj):
        return float(obj.product_cost or 0)
    
    def dehydrate_product_paid(self, obj):
        return float(obj.product_paid or 0)
    
    def dehydrate_minus_amount(self, obj):
        return float(obj.minus_amount or 0)
    
    def dehydrate_reason(self, obj):
        return dict(obj.REASON_CHOICES).get(obj.reason, obj.reason)
    
    class Meta:
        model = DealerMinus
        fields = (
            'dealer', 'salesperson', 'shop', 'minus_date',
            'current_minus', 'product', 'product_cost', 'product_paid',
            'minus_amount', 'reason'
        )
        export_order = fields


@admin.register(DealerMinus)
class DealerMinusAdmin(TodayDateFilterMixin, RoleBasedAccessMixin, ExportMixin, admin.ModelAdmin):
    default_date_field = 'minus_date'
    resource_class = DealerMinusResource

    list_display = ('dealer', 'shop', 'minus_date', 'current_minus_display',
                   'product', 'reason', 'minus_amount')
    list_filter = ('dealer', 'shop', 'reason', ('minus_date', DateRangeFilter))
    search_fields = ('shop__name', 'dealer__name', 'product__name')

    def get_list_filter(self, request):
        list_filter = super().get_list_filter(request)

        if hasattr(request.user, 'security'):
            role = request.user.security.role

            if role == 'dealer':
                # Убираем фильтр по дилеру для дилера
                return [f for f in list_filter if f != 'dealer' and not (isinstance(f, tuple) and f[0] == 'dealer')]

        return list_filter
    
    fieldsets = (
        ("Основное", {
            "fields": ("dealer", "salesperson", "shop", "minus_date")
        }),
        ("Детали минуса", {
            "fields": ("product", "product_cost", "product_paid", "minus_amount", "reason")
        }),
        ("Дополнительно", {
            "fields": ("description", "created_at", "updated_at")
        }),
    )
    
    def current_minus_display(self, obj):
        """Отображение текущего минуса"""
        value = obj.current_minus
        if value > 0:
            return f"{value:.2f} (должен)"
        return f"{value:.2f}"
    current_minus_display.short_description = "Текущий минус"
    
    def get_queryset(self, request):
        """Оптимизация запросов"""
        qs = super().get_queryset(request)
        return qs.select_related('dealer', 'salesperson', 'shop', 'product')

# ============================================================================
# ПОРЯДОК МОДЕЛЕЙ В АДМИНКЕ (для справки при разработке)
# ============================================================================
# Для изменения порядка моделей в админке можно использовать один из методов:
# 1. Изменить порядок декораторов @admin.register в этом файле
# 2. Использовать параметр ordering в Meta классе модели
# 3. Создать custom AdminSite с переопределенным get_app_list
#
# Текущий рекомендуемый порядок:
# ============================================================================
# ОСНОВНЫЕ УЧАСТНИКИ:
# - Dealer (Дилеры)
# - Salesperson (Реализаторы)
# - Driver (Водители)
# - Security (Безопасность)
#
# ОБЪЕКТЫ И МЕСТОПОЛОЖЕНИЯ:
# - Warehouse (Склады)
# - Shop (Магазины)
# - Vehicle (Машины)
# - Category (Категории)
#
# ПРОДУКТЫ:
# - Product (Продукты)
#
# СКЛАДСКИЕ ОСТАТКИ:
# - WarehouseProduct (Продукты на складе)
# - VehicleProduct (Продукты в машинах)
#
# ДОСТАВКИ СО СКЛАДА:
# - Delivery (Доставки со склада)
# - VehicleDelivery (Доставки в машины)
# - VehicleReturn (Возвраты из машин)
# - ReturnDelivery (Возвраты на склад)
#
# ДОСТАВКИ В МАГАЗИНЫ:
# - ShopDelivery (Доставки в магазины)
# - ShopReturn (Возвраты из магазинов)
# - ShopLog (Логи магазинов)
# - ShopBalance (Баланс магазинов)
# - ShopPayment (Платежи магазинов)
#
# ФИНАНСЫ ДИЛЕРОВ:
# - DealerMoney (Деньги дилеров)
# - DealerBalanceSetting (Настройки баланса дилеров)
# - DealerBalanceReport (Отчеты баланса дилеров)
# - DealerTradeStatistics (Статистика торговли дилеров)
# - DealerExpense (Расходы дилеров)
# - DealerMinus (Минусы дилеров)
# - AccountWithdrawal (Вывод со счета)
#
# ФИНАНСЫ РЕАЛИЗАТОРОВ:
# - SalespersonMoney (Деньги реализаторов)
# - SalespersonDealerPayment (Платежи реализаторам)
# - SalespersonDebt (Долги реализаторов)
#
# ДОЛГИ И ПЛАТЕЖИ:
# - Debt (Долги)
# - FactoryDebt (Долги заводу)
# - FactoryPayment (Платежи заводу)
# - PaymentLog (Логи платежей)
# - ExpenseType (Типы расходов)
# ============================================================================
















# ============================================================================
# ЗАКОММЕНТИРОВАНО: Кастомный AdminSite не используется
# Все модели уже зарегистрированы через @admin.register декораторы выше
# ============================================================================
# # Создаем экземпляр кастомного AdminSite
# admin_site = OrderedAdminSite(name='custom_admin')
#
# # ============================================================================
# # РЕГИСТРАЦИЯ ВСЕХ МОДЕЛЕЙ В КАСТОМНОМ ADMIN_SITE
# # ============================================================================
# # Основные участники
# admin_site.register(User, UserAdmin)
# admin_site.register(Dealer, DealerAdmin)
# admin_site.register(Security, SecurityAdmin)
# admin_site.register(Salesperson, SalespersonAdmin)
# admin_site.register(Driver, DriverAdmin)
#
# # Объекты и местоположения
# admin_site.register(Warehouse, WarehouseAdmin)
# admin_site.register(Shop, ShopAdmin)
# admin_site.register(Vehicle, VehicleAdmin)
# admin_site.register(Category, CategoryAdmin)
#
# # Продукты
# admin_site.register(Product, ProductAdmin)
#
# # Складские остатки
# admin_site.register(WarehouseProduct, WarehouseProductAdmin)
# admin_site.register(VehicleProduct, VehicleProductAdmin)
#
# # Доставки со склада
# admin_site.register(Delivery, DeliveryAdmin)
# admin_site.register(VehicleDelivery, VehicleDeliveryAdmin)
# admin_site.register(VehicleReturn, VehicleReturnAdmin)
# admin_site.register(ReturnDelivery, ReturnDeliveryAdmin)
#
# # Доставки в магазины
# admin_site.register(ShopDelivery, ShopDeliveryAdmin)
# admin_site.register(ShopReturn, ShopReturnAdmin)
# admin_site.register(ShopLog, ShopLogAdmin)
# admin_site.register(ShopBalance, ShopBalanceAdmin)
# admin_site.register(ShopPayment, ShopPaymentAdmin)
#
# # Полки и холодильники магазинов
# admin_site.register(ShopShelf, ShopShelfAdmin)
# admin_site.register(ShopFridge, ShopFridgeAdmin)


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Админка для логирования изменений - доступна только админам"""
    list_display = ('timestamp', 'user', 'user_role', 'model_name', 'action', 'object_repr', 'is_corrected')
    list_filter = ('action', 'model_name', 'user_role', 'is_corrected', 'timestamp')
    search_fields = ('user__username', 'model_name', 'object_repr', 'description')
    readonly_fields = ('timestamp', 'user', 'user_role', 'model_name', 'object_id', 'object_repr', 
                      'action', 'changed_fields', 'ip_address')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('timestamp', 'user', 'user_role', 'ip_address')
        }),
        ('Измененный объект', {
            'fields': ('model_name', 'object_id', 'object_repr', 'action')
        }),
        ('Детали изменений', {
            'fields': ('changed_fields', 'description')
        }),
        ('Исправление админом', {
            'fields': ('is_corrected', 'corrected_by', 'corrected_at', 'correction_note'),
            'classes': ('collapse',)
        }),
    )
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        # Только админы могут видеть логи
        if not request.user.is_superuser and (not hasattr(request.user, 'security') or 
           request.user.security.role != 'admin'):
            return qs.none()
        return qs
    
    def has_add_permission(self, request):
        # Запрещаем добавление логов вручную
        return False
    
    def has_delete_permission(self, request, obj=None):
        # Только админы могут удалять логи
        if request.user.is_superuser:
            return True
        if hasattr(request.user, 'security') and request.user.security.role == 'admin':
            return True
        return False
    
    def save_model(self, request, obj, form, change):
        # При сохранении (исправлении) записываем кто исправил
        if obj.is_corrected and not obj.corrected_by:
            obj.corrected_by = request.user
            obj.corrected_at = timezone.now()
        super().save_model(request, obj, form, change)
    
    def get_changed_fields_display(self, obj):
        return obj.get_changed_fields_display()
    get_changed_fields_display.short_description = 'Измененные поля'
#
# # Финансы дилеров
# admin_site.register(DealerMoney, DealerMoneyAdmin)
# admin_site.register(DealerBalanceSetting, DealerBalanceSettingAdmin)
# admin_site.register(DealerBalanceReport, DealerBalanceReportAdmin)
# admin_site.register(DealerTradeStatistics, DealerTradeStatisticsAdmin)
# admin_site.register(DealerExpense, DealerExpenseAdmin)
# admin_site.register(DealerMinus, DealerMinusAdmin)
# admin_site.register(AccountWithdrawal, AccountWithdrawalAdmin)
#
# # Финансы реализаторов
# admin_site.register(SalespersonMoney, SalespersonMoneyAdmin)
# admin_site.register(SalespersonDealerPayment, SalespersonDealerPaymentAdmin)
# admin_site.register(SalespersonDebt, SalespersonDebtAdmin)
#
# # Долги и платежи
# admin_site.register(Debt, DebtAdmin)
# admin_site.register(FactoryDebt, FactoryDebtAdmin)
# admin_site.register(FactoryPayment, FactoryPaymentAdmin)
# admin_site.register(PaymentLog, PaymentLogAdmin)
# admin_site.register(ExpenseType, ExpenseTypeAdmin)

