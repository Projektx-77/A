# Generated for DealerTradeStatistics model

from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('glawnoe', '0082_expenses_and_account_withdrawal'),
    ]

    operations = [
        migrations.CreateModel(
            name='DealerTradeStatistics',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('report_date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Дата статистики')),
                ('today_delivery_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Сегодня: сумма доставок со скидкой'
                )),
                ('today_return_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Сегодня: сумма возвратов'
                )),
                ('today_trade_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Сегодня: итоговая торговля (доставки - возвраты)'
                )),
                ('yesterday_delivery_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Вчера: сумма доставок со скидкой'
                )),
                ('yesterday_return_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Вчера: сумма возвратов'
                )),
                ('yesterday_trade_total', models.DecimalField(
                    decimal_places=2, 
                    default=Decimal('0.00'), 
                    editable=False, 
                    max_digits=15, 
                    verbose_name='Вчера: итоговая торговля (доставки - возвраты)'
                )),
                ('calculated_at', models.DateTimeField(auto_now=True, verbose_name='Время расчета')),
                ('dealer', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE, 
                    to='glawnoe.dealer', 
                    verbose_name='Дилер'
                )),
            ],
            options={
                'verbose_name': 'Статистика торговли дилера',
                'verbose_name_plural': 'Статистика торговли дилеров',
                'ordering': ['-report_date', 'dealer'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='dealertradestatistics',
            unique_together={('dealer', 'report_date')},
        ),
    ]
