# Generated manually for expenses and account withdrawal feature

import django.core.validators
from decimal import Decimal
from django.db import migrations, models
import django.db.models.deletion
import smart_selects.db_fields


def create_default_expense_types(apps, schema_editor):
    ExpenseType = apps.get_model('glawnoe', 'ExpenseType')
    defaults = [
        'Вывод от банка',
        'Зарплата',
        'Аренда',
        'Транспорт',
        'Прочее',
    ]
    for name in defaults:
        ExpenseType.objects.get_or_create(
            name=name,
            defaults={'is_system': name == 'Вывод от банка'},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('glawnoe', '0081_salespersondealerpayment_card_destination'),
    ]

    operations = [
        migrations.AddField(
            model_name='dealermoney',
            name='trading_pool',
            field=models.DecimalField(
                decimal_places=2,
                default=0,
                help_text='Сумма, переданная торговыми дилеру; расходы списываются отсюда в первую очередь',
                max_digits=15,
                verbose_name='Деньги от торговых',
            ),
        ),
        migrations.CreateModel(
            name='ExpenseType',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True, verbose_name='Тип расхода')),
                ('is_system', models.BooleanField(default=False, editable=False, verbose_name='Системный')),
            ],
            options={
                'verbose_name': 'Тип расхода',
                'verbose_name_plural': 'Типы расходов',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='DealerExpense',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category', models.CharField(
                    choices=[
                        ('trading', 'Торговый'),
                        ('warehouse', 'База'),
                        ('office', 'Офис'),
                        ('other', 'Прочее'),
                    ],
                    default='other',
                    max_length=20,
                    verbose_name='Категория',
                )),
                ('amount', models.DecimalField(
                    decimal_places=2,
                    max_digits=15,
                    validators=[django.core.validators.MinValueValidator(Decimal('0.01'))],
                    verbose_name='Сумма расхода',
                )),
                ('source', models.CharField(
                    choices=[
                        ('trading_then_cash', 'От денег торгового, затем наличные'),
                        ('account', 'Со счёта'),
                        ('cash', 'Из наличной кассы'),
                    ],
                    default='trading_then_cash',
                    max_length=20,
                    verbose_name='Источник списания',
                )),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('expense_date', models.DateTimeField(auto_now_add=True, verbose_name='Дата расхода')),
                ('is_processed', models.BooleanField(default=False, verbose_name='Обработан')),
                ('processed_date', models.DateTimeField(blank=True, null=True, verbose_name='Дата обработки')),
                ('is_auto_record', models.BooleanField(
                    default=False,
                    help_text='Создана автоматически (например, комиссия при выводе со счёта)',
                    verbose_name='Автоматическая запись',
                )),
                ('deducted_from_trading', models.DecimalField(
                    decimal_places=2, default=0, editable=False, max_digits=15, verbose_name='Списано от торговых',
                )),
                ('deducted_from_cash', models.DecimalField(
                    decimal_places=2, default=0, editable=False, max_digits=15, verbose_name='Списано из наличных',
                )),
                ('deducted_from_account', models.DecimalField(
                    decimal_places=2, default=0, editable=False, max_digits=15, verbose_name='Списано со счёта',
                )),
                ('dealer', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='expenses',
                    to='glawnoe.dealer',
                    verbose_name='Дилер',
                )),
                ('expense_type', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    to='glawnoe.expensetype',
                    verbose_name='Тип расхода',
                )),
                ('salesperson', smart_selects.db_fields.ChainedForeignKey(
                    auto_choose=True,
                    blank=True,
                    chained_field='dealer',
                    chained_model_field='dealer',
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    to='glawnoe.salesperson',
                    verbose_name='Торговый представитель',
                )),
            ],
            options={
                'verbose_name': 'Расход дилера',
                'verbose_name_plural': 'Расходы дилера',
                'ordering': ['-expense_date'],
            },
        ),
        migrations.CreateModel(
            name='AccountWithdrawal',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('amount', models.DecimalField(
                    decimal_places=2,
                    help_text='Сумма списания со счёта (может превышать остаток — счёт уйдёт в минус)',
                    max_digits=15,
                    validators=[django.core.validators.MinValueValidator(Decimal('0.01'))],
                    verbose_name='Сумма вывода',
                )),
                ('bank_commission_percent', models.DecimalField(
                    decimal_places=2,
                    default=Decimal('0.00'),
                    max_digits=5,
                    validators=[
                        django.core.validators.MinValueValidator(Decimal('0.00')),
                        django.core.validators.MaxValueValidator(Decimal('100.00')),
                    ],
                    verbose_name='Комиссия банка (%)',
                )),
                ('bank_commission_amount', models.DecimalField(
                    decimal_places=2, default=0, editable=False, max_digits=15, verbose_name='Комиссия банка (сумма)',
                )),
                ('net_cash_amount', models.DecimalField(
                    decimal_places=2, default=0, editable=False, max_digits=15, verbose_name='На наличные (после комиссии)',
                )),
                ('bank_balance_after', models.DecimalField(
                    blank=True, decimal_places=2, editable=False, max_digits=15, null=True,
                    verbose_name='Остаток на счёте после вывода',
                )),
                ('description', models.TextField(blank=True, verbose_name='Описание')),
                ('withdrawal_date', models.DateTimeField(auto_now_add=True, verbose_name='Дата вывода')),
                ('is_processed', models.BooleanField(default=False, verbose_name='Обработан')),
                ('processed_date', models.DateTimeField(blank=True, null=True, verbose_name='Дата обработки')),
                ('dealer', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='account_withdrawals',
                    to='glawnoe.dealer',
                    verbose_name='Дилер',
                )),
                ('expense', models.OneToOneField(
                    blank=True,
                    editable=False,
                    null=True,
                    on_delete=django.db.models.deletion.SET_NULL,
                    related_name='withdrawal',
                    to='glawnoe.dealerexpense',
                    verbose_name='Связанный расход',
                )),
            ],
            options={
                'verbose_name': 'Вывод денег со счёта',
                'verbose_name_plural': 'Выводы денег со счёта',
                'ordering': ['-withdrawal_date'],
            },
        ),
        migrations.RunPython(create_default_expense_types, migrations.RunPython.noop),
    ]
