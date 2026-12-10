"""Общие хелперы и миксины для статистики по выбранному дилеру в Django admin."""
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Sum, DateField


def get_dealer_id_from_request(request):
    """ID дилера из GET-параметров фильтра Django admin или из роли пользователя."""
    # Сначала проверяем GET-параметры
    dealer_id = request.GET.get('dealer__id__exact') or request.GET.get('dealer')
    
    # Если не выбран в фильтре и пользователь - дилер, используем его диллерство
    if not dealer_id and request.user.is_authenticated:
        if hasattr(request.user, 'security'):
            role = request.user.security.role
            if role == 'dealer' and hasattr(request.user, 'dealer'):
                dealer_id = request.user.dealer.id
            elif role == 'salesperson' and hasattr(request.user, 'salesperson'):
                # Для торгового используем дилера его диллерства
                if hasattr(request.user.salesperson, 'dealer'):
                    dealer_id = request.user.salesperson.dealer.id
    
    return dealer_id


def money_sum(queryset, field='total_price'):
    return queryset.aggregate(total=Sum(field))['total'] or Decimal('0.00')


def build_daily_statistics_context(request, model, date_field, title, use_date_only=False):
    """Суммы за сегодня и вчера по total_price с учётом выбранного дилера."""
    today = date.today()
    yesterday = today - timedelta(days=1)
    dealer_id = get_dealer_id_from_request(request)

    base_qs = model.objects.all()
    if dealer_id:
        base_qs = base_qs.filter(dealer_id=dealer_id)

    # Check if the field is a DateField or DateTimeField
    field = model._meta.get_field(date_field)
    if isinstance(field, DateField):
        today_qs = base_qs.filter(**{date_field: today})
        yesterday_qs = base_qs.filter(**{date_field: yesterday})
    else:
        if use_date_only:
            today_qs = base_qs.filter(**{date_field: today})
            yesterday_qs = base_qs.filter(**{date_field: yesterday})
        else:
            today_qs = base_qs.filter(**{f'{date_field}__date': today})
            yesterday_qs = base_qs.filter(**{f'{date_field}__date': yesterday})

    return {
        'statistics_title': title,
        'today': today,
        'yesterday': yesterday,
        'today_total': money_sum(today_qs),
        'yesterday_total': money_sum(yesterday_qs),
        'dealer_selected': bool(dealer_id),
    }


def build_stock_statistics_context(request, model, title):
    """Текущая сумма остатков по total_price для выбранного дилера."""
    dealer_id = get_dealer_id_from_request(request)
    qs = model.objects.all()
    if dealer_id:
        qs = qs.filter(dealer_id=dealer_id)

    return {
        'statistics_title': title,
        'stock_total': money_sum(qs),
        'dealer_selected': bool(dealer_id),
    }


def build_payment_statistics_context(request, model, date_field='payment_date', title='Финансовая статистика'):
    """Статистика платежей по методам оплаты для выбранного дилера и даты."""
    dealer_id = get_dealer_id_from_request(request)
    
    # Получаем выбранную дату из фильтра или используем сегодня
    selected_date = date.today()
    
    # Проверяем фильтр даты по отдельным компонентам
    year = request.GET.get(f'{date_field}__year')
    month = request.GET.get(f'{date_field}__month')
    day = request.GET.get(f'{date_field}__day')
    
    if year and month and day:
        try:
            selected_date = date(int(year), int(month), int(day))
        except:
            pass
    
    base_qs = model.objects.all()
    if dealer_id:
        base_qs = base_qs.filter(dealer_id=dealer_id)
    
    # Фильтруем по выбранной дате
    date_qs = base_qs.filter(**{f'{date_field}__date': selected_date})
    
    # Считаем суммы по методам оплаты
    cash_total = date_qs.filter(payment_method='cash').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    card_total = date_qs.filter(payment_method='card').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    account_total = date_qs.filter(payment_method='account').aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    total_all = cash_total + card_total + account_total
    
    return {
        'statistics_title': title,
        'selected_date': selected_date,
        'cash_total': cash_total,
        'card_total': card_total,
        'account_total': account_total,
        'total_all': total_all,
        'dealer_selected': bool(dealer_id),
    }


class DealerDailyStatisticsMixin:
    """Статистика за сегодня/вчера на changelist с фильтром по дилеру."""
    statistics_title = 'Статистика'
    statistics_date_field = 'sent_at'
    statistics_use_date_only = False
    change_list_template = 'admin/dealer_daily_statistics_changelist.html'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(build_daily_statistics_context(
            request,
            self.model,
            self.statistics_date_field,
            self.statistics_title,
            self.statistics_use_date_only,
        ))
        return super().changelist_view(request, extra_context=extra_context)


class DealerStockStatisticsMixin:
    """Текущие остатки на changelist с фильтром по дилеру."""
    statistics_title = 'Остатки'
    change_list_template = 'admin/dealer_stock_statistics_changelist.html'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(build_stock_statistics_context(
            request,
            self.model,
            self.statistics_title,
        ))
        return super().changelist_view(request, extra_context=extra_context)


class DealerPaymentStatisticsMixin:
    """Финансовая статистика по методам оплаты на changelist с фильтром по дилеру и дате."""
    statistics_title = 'Финансовая статистика'
    statistics_date_field = 'payment_date'
    change_list_template = 'admin/dealer_payment_statistics_changelist.html'

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context.update(build_payment_statistics_context(
            request,
            self.model,
            self.statistics_date_field,
            self.statistics_title,
        ))
        return super().changelist_view(request, extra_context=extra_context)
