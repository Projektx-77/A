# Generated migration for ShopBalance and DealerMinus models

from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('glawnoe', '0083_dealertradestatistics'),
    ]

    operations = [
        migrations.CreateModel(
            name='ShopBalance',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('balance_date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Дата остатка')),
                ('current_balance', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='Текущий остаток')),
                ('deliveries_total', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='Доставки за день')),
                ('returns_total', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='Возвраты за день')),
                ('payments_total', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='Платежи за день')),
                ('description', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Создан')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Обновлен')),
                ('dealer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='glawnoe.dealer', verbose_name='Дилер')),
                ('salesperson', models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to='glawnoe.salesperson', verbose_name='Торговый представитель')),
                ('shop', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='shop_balances', to='glawnoe.shop', verbose_name='Магазин')),
            ],
            options={
                'verbose_name': 'Остаток магазина',
                'verbose_name_plural': 'Остатки магазинов',
                'ordering': ['-balance_date', 'dealer', 'shop'],
            },
        ),
        migrations.AlterUniqueTogether(
            name='shopbalance',
            unique_together={('shop', 'balance_date')},
        ),
        migrations.CreateModel(
            name='DealerMinus',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('minus_date', models.DateField(default=django.utils.timezone.localdate, verbose_name='Дата минуса')),
                ('current_minus', models.DecimalField(decimal_places=2, default=0, max_digits=15, verbose_name='Текущий минус')),
                ('product_cost', models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Стоимость продукта')),
                ('product_paid', models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Заплачено за продукт')),
                ('minus_amount', models.DecimalField(decimal_places=2, default=0, max_digits=10, verbose_name='Сумма минуса')),
                ('reason', models.CharField(choices=[('overpayment', 'Переплата'), ('excess_return', 'Чрезмерный возврат'), ('price_difference', 'Разница в цене'), ('other', 'Другое')], default='other', max_length=20, verbose_name='Причина')),
                ('description', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Создан')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Обновлен')),
                ('dealer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='glawnoe.dealer', verbose_name='Дилер')),
                ('product', models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to='glawnoe.product', verbose_name='Продукт')),
                ('salesperson', models.ForeignKey(null=True, on_delete=django.db.models.deletion.CASCADE, to='glawnoe.salesperson', verbose_name='Торговый представитель')),
                ('shop', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='dealer_minuses', to='glawnoe.shop', verbose_name='Магазин')),
            ],
            options={
                'verbose_name': 'Минус дилера перед магазином',
                'verbose_name_plural': 'Минусы дилеров перед магазинами',
                'ordering': ['-minus_date', 'dealer', 'shop'],
            },
        ),
    ]
