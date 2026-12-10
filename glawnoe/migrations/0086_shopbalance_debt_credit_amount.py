# Generated manually for ShopBalance debt_amount and credit_amount fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('glawnoe', '0085_alter_dealerminus_description_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='shopbalance',
            name='debt_amount',
            field=models.DecimalField(default=0, help_text='Сколько магазин должен нам', max_digits=15, decimal_places=2, verbose_name='Долг магазина (нам)'),
        ),
        migrations.AddField(
            model_name='shopbalance',
            name='credit_amount',
            field=models.DecimalField(default=0, help_text='Сколько мы должны магазину', max_digits=15, decimal_places=2, verbose_name='Переплата (мы должны магазину)'),
        ),
        migrations.AlterField(
            model_name='shopbalance',
            name='current_balance',
            field=models.DecimalField(default=0, help_text='Для совместимости: долг - переплата', max_digits=15, decimal_places=2, verbose_name='Текущий остаток'),
        ),
    ]
