from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import Sum
from decimal import Decimal
from glawnoe.models import Dealer, DealerTradeStatistics, ShopDelivery, ShopReturn
import datetime


class Command(BaseCommand):
    help = 'Обновляет статистику торговли для всех дилеров за указанную дату или за сегодня'

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            help='Дата в формате YYYY-MM-DD. Если не указана, используется сегодня.',
        )
        parser.add_argument(
            '--all-dealers',
            action='store_true',
            help='Обновить статистику для всех дилеров. Если не указано, только для активных.',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Пересчитать существующие записи даже если они уже есть.',
        )

    def handle(self, *args, **options):
        date_str = options.get('date')
        all_dealers = options.get('all_dealers', True)
        force = options.get('force', False)
        
        # Определяем дату
        if date_str:
            try:
                target_date = datetime.datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                self.stdout.write(self.style.ERROR('Неверный формат даты. Используйте YYYY-MM-DD'))
                return
        else:
            target_date = timezone.localdate()
        
        self.stdout.write(f'Обновление статистики за {target_date}...')
        
        # Получаем дилеров
        dealers = Dealer.objects.all()
        if not all_dealers:
            # Можно добавить фильтр для активных дилеров если нужно
            pass
        
        updated_count = 0
        created_count = 0
        
        for dealer in dealers:
            # Проверяем существует ли запись
            stat, created = DealerTradeStatistics.objects.get_or_create(
                dealer=dealer,
                report_date=target_date,
                defaults={
                    'today_delivery_total': Decimal('0.00'),
                    'today_return_total': Decimal('0.00'),
                    'today_trade_total': Decimal('0.00'),
                    'yesterday_delivery_total': Decimal('0.00'),
                    'yesterday_return_total': Decimal('0.00'),
                    'yesterday_trade_total': Decimal('0.00'),
                }
            )
            
            if created:
                created_count += 1
                self.stdout.write(f'Создана запись для {dealer.name}')
            elif force:
                updated_count += 1
                self.stdout.write(f'Пересчет записи для {dealer.name}')
            else:
                # Если запись существует и не форсированный пересчет, пропускаем
                continue
            
            # Вычисляем статистику
            stat.calculate()
            stat.save()
            
            if not created:
                updated_count += 1
        
        self.stdout.write(self.style.SUCCESS(
            f'Готово! Создано: {created_count}, Обновлено: {updated_count}'
        ))
