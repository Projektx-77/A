from decimal import Decimal, ROUND_HALF_UP
from django.db import models, transaction
from django.utils import timezone
from django.db.models import Sum
from smart_selects.db_fields import ChainedForeignKey
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator

from django.utils.translation import gettext_lazy as _
from django.utils.dateparse import parse_date

#pul sistema
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.utils.timezone import now








phone_validator = RegexValidator(
    regex=r'^\d{8,11}$',
    message="Номер телефона должен содержать только цифры и быть длиной от 8 до 11 символов."
)


class Dealer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="dealer")

    name = models.CharField("Дилер", max_length=100)
    city = models.CharField(max_length=100, null=True, blank=True)
    phone = models.CharField(max_length=11,validators=[phone_validator],verbose_name="Телефон номер",null=True,blank=True)
    percentage = models.DecimalField("Процент дилера", max_digits=5, decimal_places=2, default=0)
    
    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name = "Дилер"
        verbose_name_plural = "Диллеры"





class DealerBalanceSetting(models.Model):
    dealer = models.OneToOneField(Dealer, on_delete=models.CASCADE, related_name="balance_setting", verbose_name="Дилер")
    salesperson_percentage = models.DecimalField(
        "Процент реализатора",
        max_digits=5,
        decimal_places=2,
        default=Decimal('7.00'),
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    dealer_percentage = models.DecimalField(
        "Процент дилера",
        max_digits=5,
        decimal_places=2,
        default=Decimal('11.50'),
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    class Meta:
        verbose_name = "Настройка баланса дилера"
        verbose_name_plural = "Настройки баланса дилеров"

    def __str__(self):
        return f"{self.dealer.name}: реализатор {self.salesperson_percentage}%, дилер {self.dealer_percentage}%"


########################security :::

class Security(models.Model):
    # Связь с Django User
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="security")

    # Роли пользователей
    ROLE_CHOICES = [
        ('admin', 'Админ'),
        ('dealer', 'Диллер'),
        ('salesperson', 'Торговый'),
    ]
    
    role = models.CharField(
        max_length=50,
        choices=ROLE_CHOICES,
        default='salesperson'
    )

    def __str__(self):
        return f"{self.user.username} - {self.get_role_display()}"


# Сигнал для автоматического создания Security при создании User
# Отключен, так как создается через inline в админке
# @receiver(post_save, sender=User)
# def create_security(sender, instance, created, **kwargs):
#     if created:
#         Security.objects.get_or_create(user=instance)





class CalculationMixin(models.Model):
    # Цены за единицу
    price_per_unit = models.DecimalField("Цена за штуку", max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_kg = models.DecimalField("Цена за кг", max_digits=10, decimal_places=2, null=True, blank=True)

    # Упаковка — ручной ввод
    units_in_block = models.PositiveIntegerField("Штук в блоке", null=True, blank=True)
    weight_per_block_kg = models.DecimalField("Кг в блоке", max_digits=10, decimal_places=3, null=True, blank=True)
    blocks_in_box = models.PositiveIntegerField("Блоков в коробке", null=True, blank=True)
    weight_blocks_in_box = models.DecimalField("Кг блоков в коробке", max_digits=10, decimal_places=3, null=True, blank=True, editable=True)
    manual_units_per_box = models.PositiveIntegerField("Штук в коробке (ручной ввод)", null=True, blank=True)
    manual_weight_per_box = models.DecimalField("Кг в коробке (ручной ввод)", max_digits=10, decimal_places=3, null=True, blank=True)

    # Расчётные упаковочные данные
    units_per_box = models.PositiveIntegerField("Штук в коробке (расчёт)", null=True, blank=True, editable=False)
    weight_per_box = models.DecimalField("Кг в коробке (расчёт)", max_digits=10, decimal_places=3, null=True, blank=True, editable=False)

    # Расчётная цена
    block_price = models.DecimalField("Цена блока (по штукам)", max_digits=10, decimal_places=2, null=True, blank=True, editable=False)
    block_price_by_weight = models.DecimalField("Цена блока (по весу)", max_digits=10, decimal_places=2, null=True, blank=True, editable=False)
    box_price = models.DecimalField("Цена коробки (по штукам)", max_digits=12, decimal_places=2, null=True, blank=True, editable=False)
    box_price_by_weight = models.DecimalField("Цена коробки (по весу)", max_digits=12, decimal_places=2, null=True, blank=True, editable=False)
    box_price_kg_blocks = models.DecimalField("Цена коробки (вес блоков × цена за кг)", max_digits=12, decimal_places=2, null=True, blank=True, editable=False)



    # Поля "доставка"
    units_count = models.PositiveIntegerField("Штук (доставка)", null=True, blank=True, default=0)
    kg_count = models.DecimalField("Кг (доставка)", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    block_count = models.PositiveIntegerField("Блоков (доставка)", null=True, blank=True, default=0)
    block_weight_count = models.DecimalField("Кг блоков (доставка)", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    box_count = models.PositiveIntegerField("Коробок (доставка)", null=True, blank=True, default=0)
    box_weight_count = models.DecimalField("Кг коробок (доставка)", max_digits=10, decimal_places=3, null=True, blank=True, default=0)

    # Результаты расчёта
    units = models.PositiveIntegerField("Всего штук", null=True, blank=True, editable=True)
    kg = models.DecimalField("Всего кг", max_digits=10, decimal_places=3, null=True, blank=True, editable=True)
    total_price = models.DecimalField("Итоговая сумма", max_digits=14, decimal_places=2, null=True, blank=True, editable=False)
    # Добавь в CalculationMixin:
    kg_total = models.DecimalField("Итого кг (ручной ввод)", max_digits=10, decimal_places=3, null=True, blank=True, editable=False)
    total_units = models.PositiveIntegerField("Итого штук (ручной ввод)", null=True, blank=True, editable=False)


    # Дополнительно
    dealer_percentage = models.DecimalField("Процент дилера", max_digits=5, decimal_places=2, null=True, blank=True)

    class Meta:
        abstract = True

    def _is_weight_based_product(self):
        """Определяет, является ли продукт весовым (true) или штучным (false)"""
        prod = getattr(self, 'product', None) or self
        return bool(
            getattr(prod, 'weight_per_block_kg', None) is not None and 
            getattr(prod, 'weight_per_block_kg', None) > 0
        )

    def _convert_to_kg(self, kg_count=None, block_count=None, box_count=None, units_count=None):
        """Конвертирует все единицы в кг используя характеристики продукта"""
        prod = getattr(self, 'product', None) or self
        
        weight_per_block_kg = getattr(prod, 'weight_per_block_kg', None)
        blocks_in_box = getattr(prod, 'blocks_in_box', None)
        weight_blocks_in_box = getattr(prod, 'weight_blocks_in_box', None)
        manual_weight_per_box = getattr(prod, 'manual_weight_per_box', None)
        units_in_block = getattr(prod, 'units_in_block', None)

        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box

        total_kg = Decimal('0.000')

        if kg_count:
            total_kg += Decimal(str(kg_count))
        
        if block_count and weight_per_block_kg:
            total_kg += Decimal(str(block_count)) * Decimal(str(weight_per_block_kg))
        
        if box_count:
            box_weight = weight_blocks_in_box or manual_weight_per_box
            if box_weight:
                total_kg += Decimal(str(box_count)) * Decimal(str(box_weight))
        
        if units_count and units_in_block and weight_per_block_kg and weight_per_block_kg > 0:
            blocks_from_units = units_count // units_in_block
            remaining_units = units_count % units_in_block
            
            if blocks_from_units > 0:
                total_kg += blocks_from_units * Decimal(str(weight_per_block_kg))
            
            if remaining_units > 0:
                kg_per_unit = Decimal(str(weight_per_block_kg)) / Decimal(str(units_in_block))
                total_kg += remaining_units * kg_per_unit
        
        return total_kg

    def _convert_from_kg(self, total_kg):
        """Конвертирует кг обратно в коробки, блоки, кг и штуки"""
        prod = getattr(self, 'product', None) or self
        
        weight_per_block_kg = getattr(prod, 'weight_per_block_kg', None)
        blocks_in_box = getattr(prod, 'blocks_in_box', None)
        weight_blocks_in_box = getattr(prod, 'weight_blocks_in_box', None)
        manual_weight_per_box = getattr(prod, 'manual_weight_per_box', None)
        units_in_block = getattr(prod, 'units_in_block', None)
        
        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box
        
        result = {
            'kg_count': Decimal('0.000'),
            'block_count': 0,
            'box_count': 0,
            'units_count': 0
        }
        
        remaining_kg = Decimal(str(total_kg))
        box_weight = weight_blocks_in_box or manual_weight_per_box
        
        if box_weight and box_weight > 0:
            boxes = int(remaining_kg / box_weight)
            result['box_count'] = boxes
            remaining_kg -= boxes * box_weight
        
        if weight_per_block_kg and weight_per_block_kg > 0:
            blocks = int(remaining_kg / weight_per_block_kg)
            result['block_count'] = blocks
            remaining_kg -= blocks * weight_per_block_kg
        
        # Остаток храним только в кг. Раньше он дублировался ещё и в units_count,
        # и при следующем _convert_to_kg вес считался дважды (остаток «раздувался»).
        result['kg_count'] = remaining_kg.quantize(Decimal('0.001'))
        return result

    def _convert_to_units(self, units_count=None, block_count=None, box_count=None):
        """Конвертирует все единицы в штуки"""
        prod = getattr(self, 'product', None) or self
        
        units_in_block = getattr(prod, 'units_in_block', None)
        blocks_in_box = getattr(prod, 'blocks_in_box', None)
        units_per_box = getattr(prod, 'units_per_box', None)
        manual_units_per_box = getattr(prod, 'manual_units_per_box', None)

        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box
        
        box_units = units_per_box or manual_units_per_box
        
        total_units = 0
        if units_count:
            total_units += int(units_count)
        if block_count and units_in_block:
            total_units += int(block_count) * int(units_in_block)
        if box_count and box_units:
            total_units += int(box_count) * int(box_units)
            
        return total_units

    def _convert_from_units_to_stock(self, total_units):
        """Конвертирует штуки обратно в коробки, блоки и штуки"""
        prod = getattr(self, 'product', None) or self
        
        units_in_block = getattr(prod, 'units_in_block', None)
        blocks_in_box = getattr(prod, 'blocks_in_box', None)
        units_per_box = getattr(prod, 'units_per_box', None)
        manual_units_per_box = getattr(prod, 'manual_units_per_box', None)

        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box
            
        box_units = units_per_box or manual_units_per_box
        
        result = {
            'kg_count': Decimal('0.000'),
            'block_count': 0,
            'box_count': 0,
            'units_count': 0
        }
        
        remaining_units = int(total_units)
        
        if box_units and box_units > 0:
            boxes = remaining_units // box_units
            result['box_count'] = boxes
            remaining_units -= boxes * box_units
            
        if units_in_block and units_in_block > 0:
            blocks = remaining_units // units_in_block
            result['block_count'] = blocks
            remaining_units -= blocks * units_in_block
            
        result['units_count'] = remaining_units
        return result

    def adjust_stock(self, units_count=0, kg_count=0, block_count=0, box_count=0, decrease=True):
        """
        Корректирует остатки (units_count, kg_count, block_count, box_count) 
        с использованием системы распаковки/упаковки.
        """
        is_weight_based = self._is_weight_based_product()
        
        if is_weight_based:
            current_total = self._convert_to_kg(
                kg_count=self.kg_count,
                block_count=self.block_count,
                box_count=self.box_count,
                units_count=self.units_count
            )
            change_total = self._convert_to_kg(
                kg_count=kg_count,
                block_count=block_count,
                box_count=box_count,
                units_count=units_count
            )
            if decrease:
                new_total = max(Decimal('0.000'), current_total - change_total)
            else:
                new_total = current_total + change_total
            
            converted = self._convert_from_kg(new_total)
            self.kg_count = converted['kg_count']
            self.block_count = converted['block_count']
            self.box_count = converted['box_count']
            self.units_count = converted['units_count']
        else:
            current_total = self._convert_to_units(
                units_count=self.units_count,
                block_count=self.block_count,
                box_count=self.box_count
            )
            change_total = self._convert_to_units(
                units_count=units_count,
                block_count=block_count,
                box_count=box_count
            )
            if decrease:
                new_total = max(0, current_total - change_total)
            else:
                new_total = current_total + change_total
            
            converted = self._convert_from_units_to_stock(new_total)
            self.kg_count = converted['kg_count']
            self.block_count = converted['block_count']
            self.box_count = converted['box_count']
            self.units_count = converted['units_count']
            
        self.calculate_fields()

    def pull_from_product(self, product=None):
        if product is None:
            product = getattr(self, 'product', None)
        if not product:
            return

        self.price_per_unit = product.price_per_unit
        self.price_per_kg = product.price_per_kg

        self.units_in_block = product.units_in_block
        self.weight_per_block_kg = product.weight_per_block_kg
        self.blocks_in_box = product.blocks_in_box
        self.weight_blocks_in_box = product.weight_blocks_in_box

        self.manual_units_per_box = product.manual_units_per_box
        self.manual_weight_per_box = product.manual_weight_per_box
        





    def calculate_fields(self):
        def round2(value):
            if value is None:
                return None
            if not isinstance(value, Decimal):
                try:
                    value = Decimal(str(value))
                except Exception:
                    return None
            return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

        # Инициализация total_price перед расчетами
        self.total_price = Decimal('0.00')
        
        # === ШТУЧНАЯ система ===
        if self.manual_units_per_box is not None:
            self.units_per_box = self.manual_units_per_box
        else:
            val = (self.units_in_block or 0) * (self.blocks_in_box or 0)
            self.units_per_box = val if val > 0 else None

        if self.units_in_block and self.price_per_unit:
            self.block_price = round2(self.units_in_block * self.price_per_unit)
        else:
            self.block_price = None

        if self.units_per_box and self.price_per_unit:
            self.box_price = round2(self.units_per_box * self.price_per_unit)
        else:
            self.box_price = None

        total_units = (
            (self.units_count or 0) +
            (self.block_count or 0) * (self.units_in_block or 0) +
            (self.box_count or 0) * (self.units_per_box or 0)
        )
        self.units = total_units if total_units > 0 else 0

        # === ВЕСОВАЯ система ===
        self.weight_per_block_kg = round2(self.weight_per_block_kg)

        if self.weight_per_block_kg and self.blocks_in_box:
            self.weight_blocks_in_box = round2(self.weight_per_block_kg * self.blocks_in_box)
            self.weight_per_box = self.weight_blocks_in_box
        elif self.manual_weight_per_box is not None:
            self.weight_per_box = round2(self.manual_weight_per_box)
        else:
            self.weight_per_box = None

        if self.weight_per_box and self.price_per_kg:
            self.box_price_by_weight = round2(self.weight_per_box * self.price_per_kg)
        else:
            self.box_price_by_weight = None

        # Цена блока по весу
        if self.weight_per_block_kg and self.price_per_kg:
            self.block_price_by_weight = round2(self.weight_per_block_kg * self.price_per_kg)
        else:
            self.block_price_by_weight = None

        # Расчет box_price_kg_blocks
        if self.weight_per_block_kg and self.blocks_in_box and self.price_per_kg:
            self.box_price_kg_blocks = round2(self.weight_per_block_kg * self.blocks_in_box * self.price_per_kg)
        elif self.weight_blocks_in_box and self.price_per_kg:
            self.box_price_kg_blocks = round2(self.weight_blocks_in_box * self.price_per_kg)
        else:
            self.box_price_kg_blocks = None

        # Общий вес
        total_kg = Decimal("0.000")
        total_kg += Decimal(str(self.kg_count or 0))
        total_kg += Decimal(str(self.block_weight_count or 0))
        total_kg += Decimal(str(self.box_weight_count or 0))

        if self.weight_per_block_kg:
            total_kg += (self.block_count or 0) * Decimal(str(self.weight_per_block_kg))
            total_kg += (self.box_count or 0) * Decimal(str(self.weight_blocks_in_box or 0))
        elif self.manual_weight_per_box:
            total_kg += (self.box_count or 0) * Decimal(str(self.manual_weight_per_box))

        self.kg = round2(total_kg) if total_kg > 0 else Decimal("0.000")

        # Итоговая сумма
        total_price = Decimal('0.00')
        
        # Расчет по весовой системе
        if self.price_per_kg and self.kg:
            price_from_manual_kg = Decimal(str(self.kg_count or 0)) * Decimal(str(self.price_per_kg))
            price_from_block_kg = Decimal(str(self.block_weight_count or 0)) * Decimal(str(self.price_per_kg))
            price_from_box_kg = Decimal(str(self.box_weight_count or 0)) * Decimal(str(self.price_per_kg))

            if self.weight_per_block_kg:
                price_from_sent_blocks = (self.block_count or 0) * Decimal(str(self.weight_per_block_kg)) * Decimal(str(self.price_per_kg))
                price_from_sent_boxes = (self.box_count or 0) * Decimal(str(self.weight_blocks_in_box or 0)) * Decimal(str(self.price_per_kg))
            elif self.manual_weight_per_box:
                price_from_sent_blocks = Decimal('0.00')
                price_from_sent_boxes = (self.box_count or 0) * Decimal(str(self.manual_weight_per_box)) * Decimal(str(self.price_per_kg))
            else:
                price_from_sent_blocks = Decimal('0.00')
                price_from_sent_boxes = Decimal('0.00')

            total_price = (
                price_from_manual_kg +
                price_from_block_kg +
                price_from_box_kg +
                price_from_sent_blocks +
                price_from_sent_boxes
            )
        
        # Если только штучная система
        elif self.price_per_unit and self.units:
            total_price = Decimal(str(self.units)) * Decimal(str(self.price_per_unit))
        
        # Устанавливаем итоговую цену
        self.total_price = round2(total_price) if total_price > 0 else Decimal('0.00')


 
    def save(self, *args, **kwargs):
        self.total_units = self.units_count or 0
        self.kg_total = self.kg_count or Decimal('0.00')
        product = getattr(self, 'product', None)
        self.pull_from_product(product)
        self.calculate_fields()
        super().save(*args, **kwargs)













class Salesperson(models.Model):  # торговый представитель
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="salesperson")
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE)
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=11,validators=[phone_validator],verbose_name="Телефон номер",null=True,blank=True)

    def __str__(self):
        return f"{self.name} ({self.dealer.name})"












class Driver(models.Model):  # водитель, привязан к дилеру и торговому
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE)
    salesperson = ChainedForeignKey(Salesperson,chained_field="dealer",chained_model_field="dealer",show_all=False,auto_choose=True,on_delete=models.CASCADE,verbose_name="Торговый представитель")
    name = models.CharField(max_length=255)
    phone = models.CharField(max_length=11,validators=[phone_validator],verbose_name="Телефон номер",null=True,blank=True)

    def __str__(self):
        return f"{self.name} ({self.dealer.name})"
    




class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Название категории")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"

    def __str__(self):
        return self.name




class Shop(models.Model):
    dealer = models.ForeignKey("Dealer", on_delete=models.CASCADE)

    salesperson = ChainedForeignKey('Salesperson',
    chained_field="dealer",
    chained_model_field="dealer",
    show_all=False,
    auto_choose=True,
    sort=True,
    on_delete=models.CASCADE, verbose_name="Торговый")

    salesperson = ChainedForeignKey('Salesperson', 
    chained_field="dealer",
    chained_model_field="dealer",
    show_all=False,
    auto_choose=True,
    sort=True,
    on_delete=models.CASCADE, verbose_name="Торговый")


    name = models.CharField("Название магазина", max_length=255)
    owner_name = models.CharField("Владелец", max_length=255, null=True, blank=True)
    phone = models.CharField("Телефон", max_length=11)
    coa_code = models.CharField("Код магазина", max_length=50, unique=True, blank=True, null=True)
    location = models.CharField("Адрес", max_length=255, null=True, blank=True)
    initial_debt = models.DecimalField("Начальный долг", max_digits=15, decimal_places=2, default=0)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — магазин создан оффлайн, ID стабилен между серверами",
    )

    class Meta:
        verbose_name = "Магазин"
        verbose_name_plural = "Магазины"

    def clean(self):
        if self.coa_code and Shop.objects.exclude(pk=self.pk).filter(coa_code=self.coa_code).exists():
            raise ValidationError({"coa_code": "Такой код уже существует!"})

    def generate_new_code(self):
        """Генерация следующего кода в формате M-00001, M-00002 и т.д."""
        max_number = 0
        for shop in Shop.objects.filter(coa_code__startswith='M-'):
            try:
                parts = shop.coa_code.split('-')
                if len(parts) >= 2:
                    number = int(parts[1])
                    if number > max_number:
                        max_number = number
            except (ValueError, TypeError, IndexError):
                continue
        return f"M-{max_number + 1:05d}"

    def save(self, *args, **kwargs):
        """Автоматически создаем Debt при создании магазина с начальным долгом"""
        creating = self.pk is None
        super().save(*args, **kwargs)
        
        if creating and self.initial_debt > 0:
            # Создаем запись в Debt при создании магазина с начальным долгом
            Debt.objects.create(
                dealer=self.dealer,
                salesperson=self.salesperson,
                shop=self,
                amount=self.initial_debt,
                description=f"Начальный долг магазина"
            )

    def total_debt(self):
        """Текущий долг магазина: начальный + доставки - возвраты - платежи"""
        from django.db.models import Sum

        now = timezone.now()
        initial_debt = self.initial_debt or Decimal('0.00')

        total_deliveries = self.shopdelivery_set.filter(
            sent_at__lte=now
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        total_returns = self.shopreturn_set.filter(
            sent_at__lte=now
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        total_payments = self.shoppayment_set.filter(
            payment_date__lte=now
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        gross_debt = initial_debt + total_deliveries - total_returns
        return max(Decimal('0.00'), gross_debt - total_payments)
    
    total_debt.short_description = 'Общий долг'

    def __str__(self):
        return f"{self.name} ({self.dealer.name if self.dealer else 'No dealer'})"










class ShopShelf(models.Model):
    """Полки магазина"""
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='shelves', verbose_name="Магазин")
    name = models.CharField("Название полки", max_length=100)
    quantity = models.PositiveIntegerField("Количество", default=0)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
    )

    class Meta:
        verbose_name = "Полка магазина"
        verbose_name_plural = "Полки магазинов"

    def __str__(self):
        return f"{self.name} ({self.shop.name})"


class ShopFridge(models.Model):
    """Холодильник магазина"""
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name='fridges', verbose_name="Магазин")
    quantity = models.PositiveIntegerField("Количество", default=0)
    description = models.CharField("Описание", max_length=255, blank=True, null=True)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
    )

    class Meta:
        verbose_name = "Холодильник магазина"
        verbose_name_plural = "Холодильники магазинов"

    def __str__(self):
        return f"{self.quantity} шт. - {self.shop.name}"



class Warehouse(models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер", null=True, blank=True)
    location = models.CharField(max_length=255, verbose_name="Местоположение", null=True, blank=True)

    class Meta:
        verbose_name = "Склад"
        verbose_name_plural = "Склады"

    def __str__(self):
        return f"{self.location} ({self.dealer})" if self.dealer else self.location











class Product(CalculationMixin, models.Model):
    name = models.CharField("Название продукта", max_length=255)
    image = models.ImageField("Фото", upload_to='products/', null=True, blank=True)
    coa_code = models.CharField("Код", max_length=50, null=True, blank=True)
    category = models.ForeignKey('Category',on_delete=models.SET_NULL,null=True,blank=True,related_name='products',verbose_name="Категория")



    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        self.calculate_fields()
        super().save(*args, **kwargs)
        






#v10 Delivery


class Delivery(CalculationMixin, models.Model):
    
    dealer = models.ForeignKey('Dealer', on_delete=models.CASCADE, verbose_name="Дилер")
    warehouse = ChainedForeignKey('Warehouse', 
    chained_field="dealer",
    chained_model_field="dealer",
    show_all=False,
    auto_choose=True,
    sort=True,
    on_delete=models.CASCADE, verbose_name="Склад")

    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория", null=True, blank=True)

    product = ChainedForeignKey(
        Product,
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )


    
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время отправки")
    # Все поля, которые есть в CalculationMixin, например:
    # price_per_unit, price_per_kg, units_in_block, blocks_in_box, ...
    # а также block_count, box_count, boxes, opened_blocks, opened_units_in_block и т.д.

    def __str__(self):
        return f"Поставка {self.product.name} дилеру {self.dealer.name} от {self.sent_at.strftime('%d.%m.%Y')}"

    


 
  


    def clean(self):
        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            if self.block_count and self.block_count > 0 and not has_block_settings:
                raise ValidationError({
                    'block_count': f'Продукт «{self.product.name}» не имеет настроек блоков '
                                   f'(units_in_block, weight_per_block_kg). '
                                   f'Нельзя указывать количество блоков.'
                })

            if self.box_count and self.box_count > 0 and not has_box_settings:
                raise ValidationError({
                    'box_count': f'Продукт «{self.product.name}» не имеет настроек коробок '
                                 f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                                 f'Нельзя указывать количество коробок.'
                })

    def save(self, *args, **kwargs):
        # Выполняем валидацию (включая проверку block_count/box_count)
        self.full_clean()

        # Подтягиваем упаковку и цены из продукта
        if not self.price_per_unit and self.product:
            self.price_per_unit = self.product.price_per_unit
        if not self.price_per_kg and self.product:
            self.price_per_kg = self.product.price_per_kg
        if not self.units_in_block and self.product:
            self.units_in_block = self.product.units_in_block
        if not self.weight_per_block_kg and self.product:
            self.weight_per_block_kg = self.product.weight_per_block_kg
        if not self.blocks_in_box and self.product:
            self.blocks_in_box = self.product.blocks_in_box

        # Подтягиваем процент дилера если не указан вручную
        if self.dealer_percentage is None:
            self.dealer_percentage = self.dealer.percentage or Decimal('0.00')

        # Пересчитываем вычисляемые поля
        ###################################################################################################self.pull_from_product(self.product)
        self.calculate_fields()

        # Заполняем units и kg, если вручную не заданы
        if self.units is None and self.block_count and self.units_in_block:
            self.units = int(self.block_count) * int(self.units_in_block)

        if self.kg is None and self.block_count and self.weight_per_block_kg:
            self.kg = Decimal(str(self.block_count)) * Decimal(str(self.weight_per_block_kg))

        # Старые значения — чтобы при редактировании изменить склад только на разницу
        old = None
        if self.pk:
            old = Delivery.objects.filter(pk=self.pk).first()

        # Сохраняем саму доставку
        super().save(*args, **kwargs)

        # Обновляем остаток на складе через adjust_stock (с распаковкой).
        # Раньше остаток пересчитывался как СУММА всех поставок, и это стирало
        # все выдачи в машины, возвраты на склад и возвраты на завод.
        if self.warehouse and self.product and self.dealer:
            with transaction.atomic():
                if old and old.warehouse_id and old.product_id:
                    old_wp = WarehouseProduct.objects.filter(
                        dealer=old.dealer, warehouse=old.warehouse, product=old.product
                    ).first()
                    if old_wp:
                        old_wp.adjust_stock(
                            units_count=old.units_count or 0,
                            kg_count=old.kg_count or 0,
                            block_count=old.block_count or 0,
                            box_count=old.box_count or 0,
                            decrease=True,
                        )
                        old_wp.save()

                wp, _ = WarehouseProduct.objects.get_or_create(
                    dealer=self.dealer,
                    warehouse=self.warehouse,
                    product=self.product,
                    defaults={'units_count': 0, 'kg_count': Decimal('0.000'),
                              'block_count': 0, 'box_count': 0},
                )
                wp.adjust_stock(
                    units_count=self.units_count or 0,
                    kg_count=self.kg_count or 0,
                    block_count=self.block_count or 0,
                    box_count=self.box_count or 0,
                    decrease=False,
                )
                wp.save()

        # Создаём или обновляем долг (FactoryDebt) — оставляем как есть
        if self.total_price is not None:
            amount_due = self.total_price * (Decimal('100.00') - self.dealer_percentage) / Decimal('100.00')
        else:
            amount_due = Decimal('0.00')

        FactoryDebt.objects.update_or_create(
            delivery=self,
            defaults={
                'dealer': self.dealer,
                'amount_due': amount_due,
            }
        )























 









class Vehicle(models.Model):
    dealer = models.ForeignKey('Dealer', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Дилер")

    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель"
    )


    driver = ChainedForeignKey(Driver,
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Водитель")



    license_plate = models.CharField(max_length=20, verbose_name="Номер машины", null=False, blank=False)

    
    














class VehicleProduct(CalculationMixin, models.Model):
    dealer = models.ForeignKey('Dealer', on_delete=models.CASCADE, verbose_name="Дилер")
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, verbose_name="Водитель")
    salesperson = models.ForeignKey(Salesperson,on_delete=models.CASCADE, verbose_name="Торговый", blank=True,null=True)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Продукт")
    units_count = models.PositiveIntegerField("Штук", null=True, blank=True, default=0)
    kg_count = models.DecimalField("Кг", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    units = models.PositiveIntegerField("Штук-общий", null=True, blank=True, default=0)
    kg = models.DecimalField("Кг-общий", max_digits=10, decimal_places=3, null=True, blank=True, default=0)

    block_count = models.PositiveIntegerField("Блоков", null=True, blank=True, default=0)
   # block_weight_count = models.DecimalField("Кг блоков", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    box_count = models.PositiveIntegerField("Коробок", null=True, blank=True, default=0)
   # box_weight_count = models.DecimalField("Кг коробок", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время получения")
    total_price = models.DecimalField("Сумма", max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        unique_together = ('driver', 'product')
        verbose_name = "Остаток в машине"
        verbose_name_plural = "Остатки в машинах"

    def __str__(self):
        return f"{self.driver} – {self.product}"




















class VehicleDelivery(CalculationMixin, models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")

    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель"
    )

    warehouse = ChainedForeignKey(
        Warehouse,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Склад дилера"
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория", null=False, blank=False)
    product = ChainedForeignKey(
        Product,
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )


    driver = ChainedForeignKey(Driver,
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Водитель")

    vehicle = models.ForeignKey(
        'Vehicle',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Машина"
    )
    
    date_sent = models.DateTimeField(default=timezone.now, verbose_name="Дата отправки")
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )

    # Цена и упаковка
    price_per_unit = models.DecimalField("Цена за штуку", null=True, blank=True, max_digits=10, decimal_places=2)
    price_per_kg = models.DecimalField("Цена за кг", null=True, blank=True, max_digits=10, decimal_places=2)
    price_per_block = models.DecimalField("Цена за блок", null=True, blank=True, max_digits=10, decimal_places=2)
    box_price = models.DecimalField("Цена коробки", null=True, blank=True, max_digits=10, decimal_places=2)
    box_price_by_weight = models.DecimalField("Цена коробки по весу", null=True, blank=True, max_digits=10, decimal_places=2)

    units_in_block = models.PositiveIntegerField("Штук в блоке", null=True, blank=True)
    weight_per_block_kg = models.DecimalField("Кг в блоке", null=True, blank=True, max_digits=10, decimal_places=2)
    blocks_in_box = models.PositiveIntegerField("Блоков в коробке", null=True, blank=True)
    #units_per_box = models.PositiveIntegerField("Штук в коробке", null=True, blank=True)
   # weight_blocks_in_box = models.DecimalField("Кг блоков в коробке", null=True, blank=True, max_digits=10, decimal_places=2)
    #3weight_per_box = models.DecimalField("Кг коробки", null=True, blank=True, max_digits=10, decimal_places=2)

    # Кол-во отправленного товара
    units_count = models.PositiveIntegerField("Штук (доставка):", null=True, blank=True, default=0)
    kg_count = models.DecimalField("Кг (доставка):", null=True, blank=True, max_digits=10, decimal_places=2, default=0)
    block_count = models.PositiveIntegerField("Блоков (доставка):", null=True, blank=True, default=0)
    #block_weight_count = models.DecimalField("Кг блоков (доставка):", null=True, blank=True, max_digits=10, decimal_places=2, default=0)
    box_count = models.PositiveIntegerField("Коробок (доставка):", null=True, blank=True, default=0)
  #  box_weight_count = models.DecimalField("Кг коробок (доставка):", null=True, blank=True, max_digits=10, decimal_places=2, default=0)

    # Итог
    total_units = models.PositiveIntegerField("Всего штук", null=True, blank=True)
    total_kg = models.DecimalField("Всего кг", null=True, blank=True, max_digits=10, decimal_places=2)
    total_price = models.DecimalField("Итоговая сумма", null=True, blank=True, max_digits=15, decimal_places=2)

    def calculate_total_units_kg(self):
        def to_int(value):
            try:
                return int(value)
            except:
                return 0

        def to_decimal(value):
            try:
                return Decimal(value)
            except:
                return Decimal("0.000")

        # Штучная система
        units_from_blocks = to_int(self.block_count) * to_int(self.units_in_block or 0)
        units_from_boxes = to_int(self.box_count) * to_int(self.units_per_box or 0)
        total_units = to_int(self.units_count) + units_from_blocks + units_from_boxes

        # Весовая система
        kg_from_blocks = to_decimal(self.block_weight_count)
        if kg_from_blocks == 0:
            kg_from_blocks = to_decimal(self.block_count) * to_decimal(self.weight_per_block_kg or 0)

        kg_from_boxes = to_decimal(self.box_weight_count)
        if kg_from_boxes == 0:
            kg_from_boxes = to_decimal(self.box_count) * to_decimal(self.weight_per_box or 0)

        total_kg = to_decimal(self.kg_count) + kg_from_blocks + kg_from_boxes

        # Запишем в поля, с округлением
        self.total_units = total_units if total_units > 0 else 0
        self.total_kg = total_kg.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if total_kg > 0 else Decimal("0.00")







    def calculate_fields(self):
        # Вызов базового расчёта из миксина
        super().calculate_fields()
        # Свой расчёт итогов
        self.calculate_total_units_kg()

        # Итоговая сумма по весу и штукам
        price_from_units = (self.total_units or 0) * (self.price_per_unit or 0)
        price_from_kg = (self.total_kg or Decimal("0.00")) * (self.price_per_kg or Decimal("0.00"))

        if self.price_per_unit and self.price_per_kg:
            # Суммируем оба варианта
            self.total_price = price_from_units + price_from_kg
        elif self.price_per_unit:
            self.total_price = price_from_units
        elif self.price_per_kg:
            self.total_price = price_from_kg
        else:
            self.total_price = None




    def __str__(self):
        return f"{self.product.name} → {self.driver.name if self.driver else 'без водителя'}"
    def pull_from_product(self, product=None):
        if product is None:
            product = self.product  # если передан product — используем, иначе берем self.product

        if not product:
            return

        self.price_per_unit = product.price_per_unit
        self.price_per_kg = product.price_per_kg

        self.units_in_block = product.units_in_block
        self.weight_per_block_kg = product.weight_per_block_kg
        self.blocks_in_box = product.blocks_in_box
        self.weight_blocks_in_box = product.weight_blocks_in_box

        self.manual_units_per_box = product.manual_units_per_box
        self.manual_weight_per_box = product.manual_weight_per_box



    def _convert_to_kg(self, kg_count=None, block_count=None, box_count=None, units_count=None):
        """Конвертирует все единицы в кг используя характеристики продукта"""
        total_kg = Decimal('0.000')

        # Получаем характеристики продукта
        if self.product:
            weight_per_block_kg = self.product.weight_per_block_kg
            blocks_in_box = self.product.blocks_in_box
            weight_blocks_in_box = getattr(self.product, 'weight_blocks_in_box', None)
            manual_weight_per_box = getattr(self.product, 'manual_weight_per_box', None)
            units_in_block = self.product.units_in_block
            units_per_box = getattr(self.product, 'units_per_box', None)
        else:
            weight_per_block_kg = self.weight_per_block_kg
            blocks_in_box = self.blocks_in_box
            weight_blocks_in_box = getattr(self, 'weight_blocks_in_box', None)
            manual_weight_per_box = getattr(self, 'manual_weight_per_box', None)
            units_in_block = self.units_in_block
            units_per_box = getattr(self, 'units_per_box', None)

        # Вычисляем weight_blocks_in_box если не задан
        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box

        # === ВЕСОВАЯ система ===
        if kg_count:
            total_kg += Decimal(str(kg_count))
        if block_count and weight_per_block_kg:
            total_kg += Decimal(str(block_count)) * Decimal(str(weight_per_block_kg))
        if box_count:
            box_weight = weight_blocks_in_box or manual_weight_per_box
            if box_weight:
                total_kg += Decimal(str(box_count)) * Decimal(str(box_weight))

        # === ШТУЧНАЯ система (конвертируем в кг) ===
        if total_kg == 0 and units_count and units_in_block and weight_per_block_kg:
            blocks_from_units = units_count // units_in_block
            remaining_units = units_count % units_in_block
            if blocks_from_units > 0:
                total_kg += blocks_from_units * Decimal(str(weight_per_block_kg))
            if remaining_units > 0 and weight_per_block_kg > 0:
                kg_per_unit = Decimal(str(weight_per_block_kg)) / Decimal(str(units_in_block))
                total_kg += remaining_units * kg_per_unit

        return total_kg

    def _convert_to_units(self, kg_count=None, block_count=None, box_count=None, units_count=None):
        """Конвертирует все единицы в штуки используя характеристики продукта (для чисто штучной системы)"""
        total_units = 0

        # Получаем характеристики продукта
        try:
            if self.product:
                units_in_block = self.product.units_in_block
                blocks_in_box = self.product.blocks_in_box
                units_per_box = getattr(self.product, 'units_per_box', None)
            else:
                units_in_block = self.units_in_block
                blocks_in_box = self.blocks_in_box
                units_per_box = getattr(self, 'units_per_box', None)
        except Exception:
            units_in_block = None
            blocks_in_box = None
            units_per_box = None

        # Если product не выбран, возвращаем 0
        if not units_in_block and not blocks_in_box and not units_per_box:
            return 0

        # Вычисляем units_per_box если не задан
        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box

        # === ШТУЧНАЯ система ===
        if units_count:
            total_units += units_count
        if block_count and units_in_block:
            total_units += block_count * units_in_block
        if box_count and units_per_box:
            total_units += box_count * units_per_box

        return total_units

    def _convert_from_kg_to_stock(self, total_kg):
        """Конвертирует кг обратно в остатки на складе (box_count, block_count, units_count, kg_count)"""
        if self.product:
            weight_per_block_kg = self.product.weight_per_block_kg
            blocks_in_box = self.product.blocks_in_box
            weight_blocks_in_box = getattr(self.product, 'weight_blocks_in_box', None)
            manual_weight_per_box = getattr(self.product, 'manual_weight_per_box', None)
            units_in_block = self.product.units_in_block
        else:
            weight_per_block_kg = self.weight_per_block_kg
            blocks_in_box = self.blocks_in_box
            weight_blocks_in_box = getattr(self, 'weight_blocks_in_box', None)
            manual_weight_per_box = getattr(self, 'manual_weight_per_box', None)
            units_in_block = self.units_in_block

        # Вычисляем weight_blocks_in_box если не задан
        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box

        result = {
            'kg_count': Decimal('0.000'),
            'block_count': 0,
            'box_count': 0,
            'units_count': 0
        }

        remaining_kg = Decimal(str(total_kg))

        # Определяем вес коробки
        box_weight = weight_blocks_in_box or manual_weight_per_box

        # Сначала конвертируем в коробки
        if box_weight and box_weight > 0:
            boxes = int(remaining_kg / box_weight)
            result['box_count'] = boxes
            remaining_kg -= boxes * box_weight

        # Затем конвертируем в блоки
        if weight_per_block_kg and weight_per_block_kg > 0:
            blocks = int(remaining_kg / weight_per_block_kg)
            result['block_count'] = blocks
            remaining_kg -= blocks * weight_per_block_kg

        # Оставшиеся кг и переводим в штуки
        result['kg_count'] = remaining_kg.quantize(Decimal('0.001'))

        # Конвертируем оставшиеся кг в штуки (если весовая система)
        if units_in_block and units_in_block > 0 and weight_per_block_kg and weight_per_block_kg > 0:
            # Общее количество кг для расчета штук
            total_kg_for_units = Decimal(str(result['kg_count']))
            if total_kg_for_units > 0:
                # Конвертируем кг в штуки пропорционально
                units = int((total_kg_for_units / Decimal(str(weight_per_block_kg)) * Decimal(str(units_in_block))))
                result['units_count'] = units
        else:
            result['units_count'] = 0

        return result

    def _convert_from_units_to_stock(self, total_units):
        """Конвертирует штуки обратно в остатки (box_count, block_count, units_count)"""
        try:
            if self.product:
                units_in_block = self.product.units_in_block
                blocks_in_box = self.product.blocks_in_box
                units_per_box = getattr(self.product, 'units_per_box', None)
            else:
                units_in_block = self.units_in_block
                blocks_in_box = self.blocks_in_box
                units_per_box = getattr(self, 'units_per_box', None)
        except Exception:
            units_in_block = None
            blocks_in_box = None
            units_per_box = None

        # Если нет характеристик, возвращаем все как штуки
        if not units_in_block and not blocks_in_box and not units_per_box:
            return {
                'kg_count': Decimal('0.000'),
                'block_count': 0,
                'box_count': 0,
                'units_count': total_units
            }

        # Вычисляем units_per_box если не задан
        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box

        result = {
            'kg_count': Decimal('0.000'),
            'block_count': 0,
            'box_count': 0,
            'units_count': 0
        }

        remaining_units = total_units

        # Сначала конвертируем в коробки
        if units_per_box and units_per_box > 0:
            boxes = remaining_units // units_per_box
            result['box_count'] = boxes
            remaining_units -= boxes * units_per_box

        # Затем конвертируем в блоки
        if units_in_block and units_in_block > 0:
            blocks = remaining_units // units_in_block
            result['block_count'] = blocks
            remaining_units -= blocks * units_in_block

        # Оставшиеся штуки
        result['units_count'] = remaining_units

        return result

    def _is_weight_based_product(self):
        """Определяет, является ли продукт весовым (true) или штучным (false)"""
        try:
            if self.product:
                return (
                    self.product.weight_per_block_kg is not None and 
                    self.product.weight_per_block_kg > 0
                )
            return (
                self.weight_per_block_kg is not None and 
                self.weight_per_block_kg > 0
            )
        except Exception:
            # Если произошла ошибка, по умолчанию считаем весовым (через кг)
            return True

    def clean(self):
        self.pull_from_product(self.product)
        self.calculate_fields()

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            block_errors = {}
            if self.block_count and self.block_count > 0 and not has_block_settings:
                block_errors['block_count'] = (
                    f'Продукт «{self.product.name}» не имеет настроек блоков '
                    f'(units_in_block, weight_per_block_kg). '
                    f'Нельзя указывать количество блоков.'
                )
            if self.box_count and self.box_count > 0 and not has_box_settings:
                block_errors['box_count'] = (
                    f'Продукт «{self.product.name}» не имеет настроек коробок '
                    f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                    f'Нельзя указывать количество коробок.'
                )
            if block_errors:
                raise ValidationError(block_errors)

        wh_product = WarehouseProduct.objects.filter(warehouse=self.warehouse, product=self.product, dealer=self.dealer).first()
        if not wh_product:
            raise ValidationError("Такой товар отсутствует на складе дилера")

        is_weight_based = self._is_weight_based_product()
        if is_weight_based:
            delivery_total = self._convert_to_kg(
                kg_count=self.kg_count,
                block_count=self.block_count,
                box_count=self.box_count,
                units_count=self.units_count
            )
            warehouse_total = self._convert_to_kg(
                kg_count=wh_product.kg_count,
                block_count=wh_product.block_count,
                box_count=wh_product.box_count,
                units_count=wh_product.units_count
            )
            if warehouse_total < delivery_total:
                shortage_amount = delivery_total - warehouse_total
                shortage_converted = self._convert_from_kg(shortage_amount)
                shortage_text = []
                if shortage_converted['box_count'] > 0:
                    shortage_text.append(f"{shortage_converted['box_count']} коробок")
                if shortage_converted['block_count'] > 0:
                    shortage_text.append(f"{shortage_converted['block_count']} блоков")
                if shortage_converted['kg_count'] > 0:
                    shortage_text.append(f"{shortage_converted['kg_count']:.3f} кг")
                shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount:.3f} кг"
                raise ValidationError(
                    f"Недостаточно товара на складе! "
                    f"Доступно: {warehouse_total:.3f} кг, требуется: {delivery_total:.3f} кг. "
                    f"Не хватает: {shortage_str}"
                )
        else:
            delivery_total = self._convert_to_units(
                units_count=self.units_count,
                block_count=self.block_count,
                box_count=self.box_count
            )
            warehouse_total = self._convert_to_units(
                units_count=wh_product.units_count,
                block_count=wh_product.block_count,
                box_count=wh_product.box_count
            )
            if warehouse_total < delivery_total:
                shortage_amount = delivery_total - warehouse_total
                shortage_converted = self._convert_from_units_to_stock(shortage_amount)
                shortage_text = []
                if shortage_converted['box_count'] > 0:
                    shortage_text.append(f"{shortage_converted['box_count']} коробок")
                if shortage_converted['block_count'] > 0:
                    shortage_text.append(f"{shortage_converted['block_count']} блоков")
                if shortage_converted['units_count'] > 0:
                    shortage_text.append(f"{shortage_converted['units_count']} штук")
                shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount} штук"
                raise ValidationError(
                    f"Недостаточно товара на складе! "
                    f"Доступно: {warehouse_total} шт, требуется: {delivery_total} шт. "
                    f"Не хватает: {shortage_str}"
                )

    def save(self, *args, **kwargs):
        # Подтягиваем упаковку и цены
        if self.product:
            if not self.price_per_unit:
                self.price_per_unit = self.product.price_per_unit
            if not self.price_per_kg:
                self.price_per_kg = self.product.price_per_kg
            if not self.units_in_block:
                self.units_in_block = self.product.units_in_block
            if not self.weight_per_block_kg:
                self.weight_per_block_kg = self.product.weight_per_block_kg
            if not self.blocks_in_box:
                self.blocks_in_box = self.product.blocks_in_box
            if not self.weight_blocks_in_box:
                self.weight_blocks_in_box = self.product.weight_blocks_in_box

        # Расчёт всех полей
        self.pull_from_product(self.product)
        self.calculate_fields()

        # При редактировании сначала откатываем старое движение, иначе товар
        # списывался со склада повторно при каждом сохранении.
        old = VehicleDelivery.objects.filter(pk=self.pk).first() if self.pk else None

        with transaction.atomic():
            super().save(*args, **kwargs)
            if old:
                old._move_stock(reverse=True)
            self._move_stock(reverse=False)

    def _move_stock(self, reverse=False):
        """Склад -> машина (reverse=True откатывает это движение). С распаковкой."""
        if not (self.driver and self.product and self.warehouse):
            return
        qty = dict(
            units_count=self.units_count or 0,
            kg_count=self.kg_count or 0,
            block_count=self.block_count or 0,
            box_count=self.box_count or 0,
        )
        wp = WarehouseProduct.objects.filter(dealer=self.dealer, warehouse=self.warehouse, product=self.product).first()
        if wp:
            wp.adjust_stock(decrease=not reverse, **qty)
            wp.save()

        vp, _ = VehicleProduct.objects.get_or_create(
            driver=self.driver,
            product=self.product,
            defaults={
                'dealer': self.dealer,
                'salesperson': self.salesperson or getattr(self.driver, 'salesperson', None),
                'units_count': 0,
                'kg_count': Decimal('0.000'),
                'block_count': 0,
                'box_count': 0,
                'total_price': Decimal('0.00'),
            }
        )
        vp.adjust_stock(decrease=reverse, **qty)
        vp.save()





class ShopDelivery(CalculationMixin, models.Model):

    class Meta:
        verbose_name = "Доставка в магазин"
        verbose_name_plural = "Доставки в магазинов"

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель",
        null=True, blank=True
    )
    shop = ChainedForeignKey(
        Shop,
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Магазин"
    )
    coa_code = models.CharField(
        "Код",
        max_length=50,
        blank=True
    )

    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория", null=True, blank=True)
    product = ChainedForeignKey(
        Product,
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )
    driver = ChainedForeignKey(
        Driver,
        verbose_name="Водитель",
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        null=True, blank=True
    )

    discount_percentage = models.DecimalField(
        "Скидка торгового (%)", 
        max_digits=5, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    sent_at = models.DateTimeField(default=timezone.now, verbose_name="Время отправки")
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )

    # Количества
    kg_count = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Кг")
    units_count = models.PositiveIntegerField(default=0, verbose_name="Шт")
    block_count = models.PositiveIntegerField(default=0, verbose_name="Блоков")
    box_count = models.PositiveIntegerField(default=0, verbose_name="Коробок")

    # Цены
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_block = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    box_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    # Итоговая сумма
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Сумма")

    def pull_from_product(self, product=None):
        if product is None:
            product = self.product
        
        if not product:
            return
        
        # Только если поля пустые - заполняем из продукта
        if not self.price_per_unit and hasattr(product, 'price_per_unit'):
            self.price_per_unit = product.price_per_unit
        if not self.price_per_kg and hasattr(product, 'price_per_kg'):
            self.price_per_kg = product.price_per_kg
        if not self.price_per_block and hasattr(product, 'price_per_block'):
            self.price_per_block = product.price_per_block
        if not self.box_price and hasattr(product, 'box_price'):
            # Берём box_price_by_weight если box_price не заполнен (напр., весовой товар)
            self.box_price = product.box_price or getattr(product, 'box_price_by_weight', None)

    def calculate_total_price(self):
        """Расчитывает сумму с использованием полной логики CalculationMixin и применением скидки"""
        # Сначала используем логику CalculationMixin для расчета базовой цены
        # Загружаем характеристики продукта
        product = None
        try:
            product = self.product
            if product:
                self.pull_from_product(product)
        except:
            product = None

        # Получаем все характеристики продукта для полной конвертации
        weight_per_block_kg = product.weight_per_block_kg if product else None
        blocks_in_box = product.blocks_in_box if product else None
        weight_blocks_in_box = product.weight_blocks_in_box if product else None
        manual_weight_per_box = product.manual_weight_per_box if product else None
        units_in_block = product.units_in_block if product else None
        units_per_box = product.units_per_box if product else None
        
        # Вычисляем расчётные значения если они не заданы
        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box
        
        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box
        
        base_price = Decimal("0.00")
        
        # === ВЕСОВАЯ система ===
        if self.price_per_kg:
            # Цена за кг напрямую
            if self.kg_count:
                base_price += Decimal(str(self.kg_count)) * Decimal(str(self.price_per_kg))
            
            # Цена за блоки (конвертируем в кг)
            if self.block_count and weight_per_block_kg:
                block_kg = Decimal(str(self.block_count)) * Decimal(str(weight_per_block_kg))
                base_price += block_kg * Decimal(str(self.price_per_kg))
            
            # Цена за коробки (конвертируем в кг)
            if self.box_count:
                box_weight = weight_blocks_in_box or manual_weight_per_box
                if box_weight:
                    box_kg = Decimal(str(self.box_count)) * Decimal(str(box_weight))
                    base_price += box_kg * Decimal(str(self.price_per_kg))
        
        # === ШТУЧНАЯ система ===
        if self.price_per_unit:
            # Цена за штуки напрямую
            if self.units_count:
                base_price += Decimal(str(self.units_count)) * Decimal(str(self.price_per_unit))
            
            # Цена за блоки (по штукам)
            if self.block_count and units_in_block:
                block_units = self.block_count * units_in_block
                base_price += Decimal(str(block_units)) * Decimal(str(self.price_per_unit))
            
            # Цена за коробки (по штукам)
            if self.box_count and units_per_box:
                box_units = self.box_count * units_per_box
                base_price += Decimal(str(box_units)) * Decimal(str(self.price_per_unit))
        
        # Применяем скидку к рассчитанной цене
        if base_price > 0 and self.discount_percentage > 0:
            discount_amount = base_price * (self.discount_percentage / Decimal('100'))
            base_price -= discount_amount
            print(f"DEBUG: Base price: {base_price + discount_amount}, Discount: {discount_amount}, Final: {base_price}")
        
        self.total_price = base_price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        print(f"DEBUG: Calculated total_price with discount = {self.total_price}")

    def calculate_fields(self):
        """Используем CalculationMixin для расчета полей"""
        # Сначала сохраняем оригинальный total_price (если уже был рассчитан)
        original_total_price = self.total_price
        
        # Вызываем родительский calculate_fields из CalculationMixin
        super().calculate_fields()
        
        # Затем пересчитываем total_price с учетом скидки
        self.calculate_total_price()











    def clean(self):
        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            if self.block_count and self.block_count > 0 and not has_block_settings:
                raise ValidationError({
                    'block_count': f'Продукт «{self.product.name}» не имеет настроек блоков '
                                   f'(units_in_block, weight_per_block_kg). '
                                   f'Нельзя указывать количество блоков.'
                })

            if self.box_count and self.box_count > 0 and not has_box_settings:
                raise ValidationError({
                    'box_count': f'Продукт «{self.product.name}» не имеет настроек коробок '
                                 f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                                 f'Нельзя указывать количество коробок.'
                })

        # Проверка достаточности товара в машине (для новой доставки)
        if self.driver and self.product and not self.pk:
            try:
                vehicle_product = VehicleProduct.objects.get(driver=self.driver, product=self.product)
                
                # Определяем тип продукта
                is_weight_based = self._is_weight_based_product()
                
                if is_weight_based:
                    # Весовая система - конвертируем в кг
                    vehicle_total = self._convert_to_kg(
                        kg_count=vehicle_product.kg_count,
                        block_count=vehicle_product.block_count,
                        box_count=vehicle_product.box_count,
                        units_count=vehicle_product.units_count
                    )
                    
                    delivery_total = self._convert_to_kg(
                        kg_count=self.kg_count,
                        block_count=self.block_count,
                        box_count=self.box_count,
                        units_count=self.units_count
                    )
                    
                    if vehicle_total < delivery_total:
                        shortage_amount = delivery_total - vehicle_total
                        shortage_converted = self._convert_from_kg(shortage_amount)
                        shortage_text = []
                        if shortage_converted['box_count'] > 0:
                            shortage_text.append(f"{shortage_converted['box_count']} коробок")
                        if shortage_converted['block_count'] > 0:
                            shortage_text.append(f"{shortage_converted['block_count']} блоков")
                        if shortage_converted['kg_count'] > 0:
                            shortage_text.append(f"{shortage_converted['kg_count']:.3f} кг")
                        
                        shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount:.3f} кг"
                        
                        raise ValidationError(
                            f"Недостаточно товара в машине! "
                            f"Доступно: {vehicle_total:.3f} кг, требуется: {delivery_total:.3f} кг. "
                            f"Не хватает: {shortage_str}"
                        )
                else:
                    # Штучная система - конвертируем в штуки
                    vehicle_total = self._convert_to_units(
                        units_count=vehicle_product.units_count,
                        block_count=vehicle_product.block_count,
                        box_count=vehicle_product.box_count
                    )
                    
                    delivery_total = self._convert_to_units(
                        units_count=self.units_count,
                        block_count=self.block_count,
                        box_count=self.box_count
                    )
                    
                    if vehicle_total < delivery_total:
                        shortage_amount = delivery_total - vehicle_total
                        shortage_converted = self._convert_from_units_to_stock(shortage_amount)
                        shortage_text = []
                        if shortage_converted['box_count'] > 0:
                            shortage_text.append(f"{shortage_converted['box_count']} коробок")
                        if shortage_converted['block_count'] > 0:
                            shortage_text.append(f"{shortage_converted['block_count']} блоков")
                        if shortage_converted['units_count'] > 0:
                            shortage_text.append(f"{shortage_converted['units_count']} штук")
                        
                        shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount} штук"
                        
                        raise ValidationError(
                            f"Недостаточно товара в машине! "
                            f"Доступно: {vehicle_total} шт, требуется: {delivery_total} шт. "
                            f"Не хватает: {shortage_str}"
                        )
            except VehicleProduct.DoesNotExist:
                raise ValidationError("Такой товар отсутствует в машине")

    def create_shop_debt(self):
        """Создать или обновить долг магазина с учетом минуса торгового"""
        print(f"DEBUG: create_shop_debt CALLED! total_price={self.total_price}")
        
        if not self.shop or not self.total_price:
            print("DEBUG: No shop or total_price, skipping")
            return
        
        discounted_amount = self.total_price
        print(f"DEBUG: discounted_amount = {discounted_amount}")
        
        try:
            # 1. Проверяем есть ли минус у торгового
            salesperson_debt, created = SalespersonDebt.objects.get_or_create(
                salesperson=self.salesperson,
                shop=self.shop,
                defaults={'amount': Decimal('0.00')}
            )
            print(f"DEBUG: Found salesperson debt: {salesperson_debt.amount}")
            
            remaining_amount = discounted_amount
            
            # 2. Если у торгового есть минус - погашаем его сначала
            if salesperson_debt.amount < 0:
                debt_amount = abs(salesperson_debt.amount)
                print(f"DEBUG: Debt amount to repay: {debt_amount}")
                
                # Погашаем минус торгового
                amount_to_repay = min(discounted_amount, debt_amount)
                salesperson_debt.amount += amount_to_repay  # Увеличиваем (уменьшаем минус)
                salesperson_debt.description = f"Погашение долга поставкой со скидкой {self.discount_percentage}%."
                salesperson_debt.save()
                print(f"DEBUG: Updated salesperson debt: {salesperson_debt.amount}")
                
                remaining_amount = discounted_amount - amount_to_repay
                print(f"DEBUG: Remaining after repayment: {remaining_amount}")
            
            # 3. Только если осталась сумма после погашения минуса - создаем долг магазина
            if remaining_amount > 0:
                # Создаем/увеличиваем долг магазина
                debt = Debt.objects.filter(shop=self.shop).order_by('id').first()
                created = debt is None
                if created:
                    debt = Debt(
                        shop=self.shop,
                        dealer=self.dealer,
                        salesperson=self.salesperson or self.shop.salesperson,
                        amount=remaining_amount,
                    )
                if not created:
                    debt.amount += remaining_amount
                debt.description = f"Поставка со скидкой {self.discount_percentage}%."
                debt.save()
                print(f"DEBUG: Created shop debt: {debt.amount}")
                
                # Долг торгового НЕ увеличиваем! Остается 0
                print(f"DEBUG: Salesperson debt remains: {salesperson_debt.amount}")
            else:
                print("DEBUG: All amount used to repay salesperson debt, no new debt created")
            
        except Exception as e:
            print(f"DEBUG: Error creating debt: {e}")


    def _adjust_vehicle_product(self, decrease=False):
        vehicle_product, _ = VehicleProduct.objects.get_or_create(
            driver=self.driver,
            product=self.product,
            defaults={
                'kg': 0,
                'units': 0,
                'block_count': 0,
                'box_count': 0,
                'kg_count': 0,
                'units_count': 0,
                'total_price': 0,
            }
        )

        # Инициализируем None значения
        if vehicle_product.kg_count is None:
            vehicle_product.kg_count = Decimal('0.000')
        if vehicle_product.units_count is None:
            vehicle_product.units_count = 0
        if vehicle_product.block_count is None:
            vehicle_product.block_count = 0
        if vehicle_product.box_count is None:
            vehicle_product.box_count = 0
        if vehicle_product.total_price is None:
            vehicle_product.total_price = Decimal('0.00')

        vehicle_product.adjust_stock(
            units_count=self.units_count,
            kg_count=self.kg_count,
            block_count=self.block_count,
            box_count=self.box_count,
            decrease=decrease
        )
        if decrease:
            vehicle_product.total_price = max(Decimal("0.00"), Decimal(vehicle_product.total_price) - (self.total_price or 0))
        else:
            vehicle_product.total_price += self.total_price or 0
        vehicle_product.save()




    def apply_to_salesperson_minuses(self):
        """Автоматически погашать минусы торгового при поставке"""
        if self.salesperson and self.shop and self.total_price:
            try:
                salesperson_debt = SalespersonDebt.objects.get(
                    salesperson=self.salesperson,
                    shop=self.shop
                )
                
                # Пытаемся погасить минус этой поставкой
                success, amount_repaid = salesperson_debt.reduce_with_delivery(
                    self.total_price,
                    f"Поставка #{self.id} - {self.product.name}"
                )
                
                if success:
                    print(f"DEBUG: Погашено {amount_repaid} из минуса торгового")
                    
            except SalespersonDebt.DoesNotExist:
                # Нет минуса - ничего не делаем
                pass

    def save(self, *args, **kwargs):
        creating = self.pk is None  # Добавьте эту строку
        print(f"DEBUG: Saving ShopDelivery, creating={creating}")

        if self.shop:
            self.coa_code = self.shop.coa_code

        # ВЫПОЛНЯЕМ ВАЛИДАЦИЮ (включая проверку block_count/box_count)
        self.full_clean()

        # ЗАПОЛНЯЕМ ЦЕНЫ ИЗ ПРОДУКТА, ЕСЛИ ОНИ НЕ ЗАПОЛНЕНЫ
        if not self.price_per_unit or not self.price_per_kg:
            self.pull_from_product(self.product)
            print(f"DEBUG: Filled prices from product - unit: {self.price_per_unit}, kg: {self.price_per_kg}")
        
        # РАССЧИТЫВАЕМ total_price
        self.calculate_total_price()

        if self.total_price is None:
            self.total_price = Decimal('0.00')

        # УСТАНАВЛИВАЕМ поля для миксина
        self.total_units = self.units_count or 0
        self.kg_total = self.kg_count or Decimal('0.00')
        
        print(f"DEBUG: Before super().save() - total_price: {self.total_price}")
        
        # Сохраняем с нашим total_price
        super().save(*args, **kwargs)
        
        print(f"DEBUG: After super().save() - total_price: {self.total_price}")

        if creating:
            print("DEBUG: New delivery created, adjusting vehicle product")
            try:
                self._adjust_vehicle_product(decrease=True)
            except ValidationError as e:
                # Если валидация не прошла, не сохраняем доставку
                raise
            ShopLog.objects.create(
                shop=self.shop,
                coa_code=self.coa_code,
                product=self.product,
                dealer=self.dealer,
                driver=self.driver,
                salesperson=self.salesperson,
                change_type="Доставка",
                units_count=self.units_count or 0,
                block_count=self.block_count or 0,
                box_count=self.box_count or 0,
                kg_count=self.kg_count or Decimal('0.00'),
                total_price=self.total_price or Decimal('0.00'),
            )
            
            # СОЗДАЕМ ДОЛГ МАГАЗИНА (внутри уже погашается минус торгового,
            # поэтому apply_to_salesperson_minuses() здесь больше не вызываем —
            # раньше минус гасился дважды)
            self.create_shop_debt()

            ShopBalance.refresh_for_shop(
                self.shop,
                dealer=self.dealer,
                salesperson=self.salesperson,
                on_date=self.sent_at,
            )
        else:
            ShopBalance.refresh_for_shop(
                self.shop,
                dealer=self.dealer,
                salesperson=self.salesperson,
                on_date=self.sent_at,
            )

    def __str__(self):
        return f"Доставка в {self.shop} — {self.product}"
    




class ShopReturn(CalculationMixin, models.Model):

    class Meta:
        verbose_name = "Возврат магазина"
        verbose_name_plural = "Вовраты магазинов"
    
    dealer = models.ForeignKey("Dealer", on_delete=models.CASCADE, verbose_name="Дилер")

    salesperson = ChainedForeignKey(
        "Salesperson",
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель",
        null=True, blank=True
    )

    driver = ChainedForeignKey(
        "Driver",
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Водитель",
        null=True, blank=True
    )

    shop = ChainedForeignKey(
        "Shop",
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Магазин"
    )

    coa_code = models.CharField(
        "Код магазина",
        max_length=50,
        blank=True
    )

    category = models.ForeignKey(
        "Category",
        on_delete=models.CASCADE,
        verbose_name="Категория",
        null=True, blank=True
    )

    product = ChainedForeignKey(
        "Product",
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )

    # ДОБАВЛЯЕМ ПРОЦЕНТ СКИДКИ
    discount_percentage = models.DecimalField(
        "Скидка при возврате (%)", 
        max_digits=5, 
        decimal_places=2, 
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )

    sent_at = models.DateTimeField(default=timezone.now, editable=False, verbose_name="Время возврата")
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )

    units_count = models.PositiveIntegerField(default=0, verbose_name="Штук")
    block_count = models.PositiveIntegerField(default=0, verbose_name="Блоков")
    box_count = models.PositiveIntegerField(default=0, verbose_name="Коробок")
    kg_count = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal('0.000'), verbose_name="Кг")

    # Цены (добавляем для расчета)
    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_block = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    box_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)

    total_units = models.PositiveIntegerField(default=0, verbose_name="Итого штук", editable=False)
    kg_total = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal('0.000'), verbose_name="Итого кг", editable=False)
    total_price = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'), verbose_name="Итоговая сумма", editable=False)

    def pull_from_product(self, product=None):
        if product is None:
            product = self.product
        
        if not product:
            return
        
        # Заполняем цены из продукта
        if not self.price_per_unit and hasattr(product, 'price_per_unit'):
            self.price_per_unit = product.price_per_unit
        if not self.price_per_kg and hasattr(product, 'price_per_kg'):
            self.price_per_kg = product.price_per_kg
        if not self.price_per_block and hasattr(product, 'price_per_block'):
            self.price_per_block = product.price_per_block
        if not self.box_price and hasattr(product, 'box_price'):
            # Берём box_price_by_weight если box_price не заполнен (напр., весовой товар)
            self.box_price = product.box_price or getattr(product, 'box_price_by_weight', None)

    def calculate_total_price(self):
        """Рассчитывает сумму с использованием полной логики CalculationMixin и применением скидки"""
        price = Decimal("0.00")

        # Получаем продукт для характеристик
        product = None
        try:
            product = self.product
        except:
            product = None

        # Получаем характеристики продукта
        weight_per_block_kg = product.weight_per_block_kg if product else None
        blocks_in_box = product.blocks_in_box if product else None
        weight_blocks_in_box = product.weight_blocks_in_box if product else None
        manual_weight_per_box = product.manual_weight_per_box if product else None
        units_in_block = product.units_in_block if product else None
        units_per_box = product.units_per_box if product else None

        # Вычисляем расчётные значения если они не заданы
        if weight_blocks_in_box is None and weight_per_block_kg and blocks_in_box:
            weight_blocks_in_box = weight_per_block_kg * blocks_in_box

        if units_per_box is None and units_in_block and blocks_in_box:
            units_per_box = units_in_block * blocks_in_box

        # === ВЕСОВАЯ система ===
        if self.price_per_kg:
            # Цена за кг напрямую
            if self.kg_count:
                price += Decimal(str(self.kg_count)) * Decimal(str(self.price_per_kg))

            # Цена за блоки (конвертируем в кг)
            if self.block_count and weight_per_block_kg:
                block_kg = Decimal(str(self.block_count)) * Decimal(str(weight_per_block_kg))
                price += block_kg * Decimal(str(self.price_per_kg))

            # Цена за коробки (конвертируем в кг)
            if self.box_count:
                box_weight = weight_blocks_in_box or manual_weight_per_box
                if box_weight:
                    box_kg = Decimal(str(self.box_count)) * Decimal(str(box_weight))
                    price += box_kg * Decimal(str(self.price_per_kg))

        # === ШТУЧНАЯ система ===
        if self.price_per_unit:
            # Цена за штуки напрямую
            if self.units_count:
                price += Decimal(str(self.units_count)) * Decimal(str(self.price_per_unit))

            # Цена за блоки (по штукам)
            if self.block_count and units_in_block:
                block_units = self.block_count * units_in_block
                price += Decimal(str(block_units)) * Decimal(str(self.price_per_unit))

            # Цена за коробки (по штукам)
            if self.box_count and units_per_box:
                box_units = self.box_count * units_per_box
                price += Decimal(str(box_units)) * Decimal(str(self.price_per_unit))

        # Применяем скидку (уменьшаем сумму возврата)
        if price > 0 and self.discount_percentage > 0:
            discount_amount = price * (self.discount_percentage / Decimal('100'))
            price -= discount_amount

        self.total_price = price.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        print(f"DEBUG: Calculated return total_price = {self.total_price}")

    def reduce_shop_debt(self):
        """Уменьшаем долг магазина при возврате"""
        print(f"DEBUG: reduce_shop_debt CALLED! total_price={self.total_price}")
        
        if not self.shop or not self.total_price or self.total_price == 0:
            print("DEBUG: No shop or total_price, skipping")
            return
        
        discounted_amount = self.total_price
        print(f"DEBUG: discounted_amount = {discounted_amount}")
        
        try:
            # 1. Уменьшаем долг магазина
            debt = Debt.objects.filter(shop=self.shop).order_by('id').first()
            if debt is None:
                debt = Debt(
                    shop=self.shop,
                    dealer=self.dealer,
                    salesperson=self.salesperson or self.shop.salesperson,
                    amount=Decimal('0.00'),
                )
            debt.amount = max(Decimal('-999999.99'), debt.amount - discounted_amount)
            debt.description = f"Возврат товара со скидкой {self.discount_percentage}%."
            debt.save()
            print(f"DEBUG: Reduced shop debt: {debt.amount}")
            
            # 2. Увеличиваем минус у торгового (торговый должен магазину)
            salesperson_debt, created = SalespersonDebt.objects.get_or_create(
                salesperson=self.salesperson,
                shop=self.shop,
                defaults={'amount': Decimal('0.00')}
            )
            salesperson_debt.amount -= discounted_amount  # УВЕЛИЧИВАЕМ минус
            salesperson_debt.description = f"Возврат товара. Скидка {self.discount_percentage}%."
            salesperson_debt.save()
            print(f"DEBUG: Increased salesperson debt (more negative): {salesperson_debt.amount}")
            
        except Exception as e:
            print(f"DEBUG: Error reducing debt: {e}")



    def _adjust_vehicle_product(self, increase=True):
        vehicle_product, _ = VehicleProduct.objects.get_or_create(
            driver=self.driver,
            product=self.product,
            defaults={
                'dealer': self.dealer,
                'units_count': 0,
                'kg_count': Decimal('0.000'),
                'block_count': 0,
                'box_count': 0,
                'total_price': Decimal('0.00'),
            }
        )

        if vehicle_product.kg_count is None:
            vehicle_product.kg_count = Decimal('0.000')
        if vehicle_product.units_count is None:
            vehicle_product.units_count = 0
        if vehicle_product.block_count is None:
            vehicle_product.block_count = 0
        if vehicle_product.box_count is None:
            vehicle_product.box_count = 0
        if vehicle_product.total_price is None:
            vehicle_product.total_price = Decimal('0.00')

        vehicle_product.adjust_stock(
            units_count=self.units_count,
            kg_count=self.kg_count,
            block_count=self.block_count,
            box_count=self.box_count,
            decrease=not increase
        )
        if increase:
            vehicle_product.total_price += self.total_price or Decimal('0.00')
        else:
            vehicle_product.total_price = max(
                Decimal('0.00'),
                (vehicle_product.total_price or Decimal('0.00')) - (self.total_price or Decimal('0.00'))
            )
        vehicle_product.save()









    def clean(self):
        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            if self.block_count and self.block_count > 0 and not has_block_settings:
                raise ValidationError({
                    'block_count': f'Продукт «{self.product.name}» не имеет настроек блоков '
                                   f'(units_in_block, weight_per_block_kg). '
                                   f'Нельзя указывать количество блоков.'
                })

            if self.box_count and self.box_count > 0 and not has_box_settings:
                raise ValidationError({
                    'box_count': f'Продукт «{self.product.name}» не имеет настроек коробок '
                                 f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                                 f'Нельзя указывать количество коробок.'
                })

        # Остаток машины здесь НЕ проверяем: возврат из магазина добавляет товар
        # в машину, а не списывает. Раньше возврат требовал, чтобы такое же
        # количество уже лежало в машине.

    def save(self, *args, **kwargs):
        creating = self.pk is None
        print(f"DEBUG: Saving ShopReturn, creating={creating}")

        if self.shop:
            self.coa_code = self.shop.coa_code
        
        # Заполняем цены из продукта
        self.pull_from_product(self.product)

        # ВЫПОЛНЯЕМ ВАЛИДАЦИЮ (включая проверку block_count/box_count)
        self.full_clean()

        # Рассчитываем total_price со скидкой
        self.calculate_total_price()

        if self.total_price is None:
            self.total_price = Decimal('0.00')

        # Устанавливаем поля для миксина
        self.total_units = self.units_count or 0
        self.kg_total = self.kg_count or Decimal('0.000')
        
        # Сохраняем оригинальное значение total_price
        original_total_price = self.total_price
        
        # Сохраняем чтобы получить ID
        super().save(*args, **kwargs)
        
        # ВОССТАНАВЛИВАЕМ значение total_price после сохранения
        if self.total_price != original_total_price:
            self.total_price = original_total_price
            # Обновляем без вызова полного save()
            ShopReturn.objects.filter(pk=self.pk).update(total_price=original_total_price)

        if creating:
            # Пополняем остаток в машине (без водителя остатка машины нет)
            if self.driver_id:
                self._adjust_vehicle_product(increase=True)
            
            # Логируем возврат
            ShopLog.objects.create(
                shop=self.shop,
                coa_code=self.coa_code,
                product=self.product,
                dealer=self.dealer,
                driver=self.driver,
                salesperson=self.salesperson,
                change_type="Возврат",
                units_count=self.units_count or 0,
                block_count=self.block_count or 0,
                box_count=self.box_count or 0,
                kg_count=self.kg_count or Decimal('0.000'),
                total_price=self.total_price or Decimal('0.00'),
            )
            
            # Уменьшаем долг магазина (с учетом минуса торгового)
            print("DEBUG: Calling reduce_shop_debt")
            self.reduce_shop_debt()

            ShopBalance.refresh_for_shop(
                self.shop,
                dealer=self.dealer,
                salesperson=self.salesperson,
                on_date=self.sent_at,
            )
        else:
            ShopBalance.refresh_for_shop(
                self.shop,
                dealer=self.dealer,
                salesperson=self.salesperson,
                on_date=self.sent_at,
            )

    def __str__(self):
        return f"Возврат из {self.shop} — {self.product}"















class ShopLog(CalculationMixin,models.Model):


    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, verbose_name="Магазин")
    coa_code = models.CharField(
        "Код",
        max_length=50,
        blank=True
    )

    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Продукт")
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = models.ForeignKey(
        Salesperson,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Торговый представитель"
    )
    driver = models.ForeignKey(Driver, on_delete=models.CASCADE, verbose_name="Водитель")

    change_type = models.CharField(max_length=100, verbose_name="Тип изменения")  # Например: "Доставка", "Возврат"
    units = models.PositiveIntegerField(default=0, verbose_name="Штук")
    kg = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Кг")



    units_count = models.PositiveIntegerField(default=0, verbose_name="Штук")
    block_count = models.PositiveIntegerField(default=0, verbose_name="Блоков")
    box_count = models.PositiveIntegerField(default=0, verbose_name="Коробок")
    kg_count = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal('0.000'), verbose_name="Кг")

    total_units = models.PositiveIntegerField(default=0, verbose_name="Итого штук", editable=False)
    kg_total = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal('0.000'), verbose_name="Итого кг", editable=False)

    total_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Сумма", null=False, blank=False)
    
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время отправки")

    class Meta:
        verbose_name = "Лог магазина"
        verbose_name_plural = "Логи магазина"
        ordering = ["-sent_at"]

    def __str__(self):
        return f"{self.sent_at} | {self.shop} | {self.change_type} | {self.product}"













class VehicleReturn(CalculationMixin, models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")

    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель"
    )

    warehouse = ChainedForeignKey(
        Warehouse,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Склад дилера"
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория", null=True, blank=True)
    product = ChainedForeignKey(
        Product,
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )


    driver = ChainedForeignKey(Driver,
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Водитель")

    date_returned = models.DateField("Дата возврата", default=timezone.now)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )

    units_count = models.PositiveIntegerField("Штук", null=True, blank=True, default=0)
    block_count = models.PositiveIntegerField("Блоков", null=True, blank=True, default=0)
    box_count = models.PositiveIntegerField("Коробок", null=True, blank=True, default=0)
    kg_count = models.DecimalField("Кг", max_digits=10, decimal_places=3, null=True, blank=True, default=0)

    units = models.PositiveIntegerField("Штук-общий", null=True, blank=True, default=0)
    kg = models.DecimalField("Кг-общий", max_digits=10, decimal_places=3, null=True, blank=True, default=0)


    # Цены
    price_per_unit = models.DecimalField("Цена за шт", max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_kg = models.DecimalField("Цена за кг", max_digits=10, decimal_places=2, null=True, blank=True)
    price_per_block = models.DecimalField("Цена за блок", max_digits=10, decimal_places=2, null=True, blank=True)
    box_price = models.DecimalField("Цена за коробку", max_digits=10, decimal_places=2, null=True, blank=True)
    box_price_by_weight = models.DecimalField("Цена коробки (вес)", max_digits=10, decimal_places=2, null=True, blank=True)





    total_price = models.DecimalField("Сумма", max_digits=12, decimal_places=2, null=True, blank=True, default=0)

    def clean(self):
        super().clean()

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            if self.block_count and self.block_count > 0 and not has_block_settings:
                raise ValidationError({
                    'block_count': f'Продукт «{self.product.name}» не имеет настроек блоков '
                                   f'(units_in_block, weight_per_block_kg). '
                                   f'Нельзя указывать количество блоков.'
                })

            if self.box_count and self.box_count > 0 and not has_box_settings:
                raise ValidationError({
                    'box_count': f'Продукт «{self.product.name}» не имеет настроек коробок '
                                 f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                                 f'Нельзя указывать количество коробок.'
                })

        if not (self.driver_id and self.product_id):
            return

        try:
            vp = VehicleProduct.objects.get(driver=self.driver, product=self.product)
        except VehicleProduct.DoesNotExist:
            raise ValidationError("Такого товара нет у водителя.")

        # Проверка с распаковкой (как в доставке в магазин): 1 коробку в машине
        # можно вернуть блоками/штуками. При редактировании учитываем, что старое
        # количество этого возврата уже списано с машины.
        old = VehicleReturn.objects.filter(pk=self.pk).first() if self.pk else None
        same_stock = old and old.driver_id == self.driver_id and old.product_id == self.product_id

        if self._is_weight_based_product():
            available = self._convert_to_kg(vp.kg_count, vp.block_count, vp.box_count, vp.units_count)
            if same_stock:
                available += self._convert_to_kg(old.kg_count, old.block_count, old.box_count, old.units_count)
            required = self._convert_to_kg(self.kg_count, self.block_count, self.box_count, self.units_count)
            if required > available:
                raise ValidationError(
                    f"Недостаточно товара в машине! Доступно: {available:.3f} кг, "
                    f"требуется: {required:.3f} кг."
                )
        else:
            available = self._convert_to_units(vp.units_count, vp.block_count, vp.box_count)
            if same_stock:
                available += self._convert_to_units(old.units_count, old.block_count, old.box_count)
            required = self._convert_to_units(self.units_count, self.block_count, self.box_count)
            if required > available:
                raise ValidationError(
                    f"Недостаточно товара в машине! Доступно: {available} шт, "
                    f"требуется: {required} шт."
                )



    def pull_from_product(self, product=None):
        if product is None:
            product = self.product  # если передан product — используем, иначе берем self.product

        if not product:
            return

        self.price_per_unit = product.price_per_unit
        self.price_per_kg = product.price_per_kg

        self.units_in_block = product.units_in_block
        self.weight_per_block_kg = product.weight_per_block_kg
        self.blocks_in_box = product.blocks_in_box
        self.weight_blocks_in_box = product.weight_blocks_in_box

        self.manual_units_per_box = product.manual_units_per_box
        self.manual_weight_per_box = product.manual_weight_per_box




    def save(self, *args, **kwargs):
        self.full_clean()
        self.pull_from_product(self.product)
        self.calculate_fields()

        # При редактировании откатываем старое движение, иначе остатки менялись повторно
        old = VehicleReturn.objects.filter(pk=self.pk).first() if self.pk else None

        with transaction.atomic():
            super().save(*args, **kwargs)
            if old:
                old._move_stock(reverse=True)
            self._move_stock(reverse=False)

    def _move_stock(self, reverse=False):
        """Машина -> склад (reverse=True откатывает это движение). С распаковкой."""
        if not (self.driver and self.product and self.warehouse):
            return
        qty = dict(
            units_count=self.units_count or 0,
            kg_count=self.kg_count or 0,
            block_count=self.block_count or 0,
            box_count=self.box_count or 0,
        )
        vp, _ = VehicleProduct.objects.get_or_create(
            driver=self.driver,
            product=self.product,
            defaults={
                'salesperson': self.salesperson,
                'dealer': self.dealer,
                'units_count': 0,
                'kg_count': Decimal('0.000'),
                'block_count': 0,
                'box_count': 0,
            }
        )
        vp.adjust_stock(decrease=not reverse, **qty)
        vp.save()

        wp, _ = WarehouseProduct.objects.get_or_create(
            warehouse=self.warehouse,
            product=self.product,
            dealer=self.dealer,
        )
        wp.adjust_stock(decrease=reverse, **qty)
        wp.save()

    class Meta:
        verbose_name = "Возврат с машины"
        verbose_name_plural = "Возвраты с машины"

    def __str__(self):
        return f"Возврат: {self.product} от {self.driver} в {self.warehouse}"









class WarehouseProduct(CalculationMixin, models.Model):
    ##########ADDDDD-------------------------------------------
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, related_name="products", verbose_name="Склад")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Продукт")
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")

    units = models.PositiveIntegerField(null=True, blank=True, verbose_name="Шт")
    kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Кг")



    units_count = models.PositiveIntegerField(default=0,verbose_name='Шт получено')
    kg_count = models.DecimalField(max_digits=10, decimal_places=3, default=Decimal("0.000"),verbose_name='Кг получено')




   


    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время получения")    

    units_in_block = models.PositiveIntegerField(null=True, blank=True, verbose_name="Шт в блоке")
    weight_per_block_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Кг блока")
    blocks_in_box = models.PositiveIntegerField(null=True, blank=True, verbose_name="Блоков в коробке")

    units_per_box = models.PositiveIntegerField(null=True, blank=True, verbose_name="Шт в коробке", editable=False)
    weight_blocks_in_box = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Кг блоков в коробке", editable=False)
    weight_per_box = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Вес коробки", editable=False)

    price_per_unit = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Цена за шт")
    price_per_kg = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Цена за кг")
    box_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Цена коробки", editable=False)
    box_price_by_weight = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Цена коробки по весу", editable=False)
    date_created = models.DateTimeField(auto_now_add=True, null=True, blank=True)
    ########ADD------------------------------------------------------
    block_count = models.PositiveIntegerField("Блоков (получено)", null=True, blank=True, default=0)
    block_weight_count = models.DecimalField("Кг блоков (получено)", max_digits=10, decimal_places=3, null=True, blank=True, default=0)
    box_count = models.PositiveIntegerField("Коробок (получено)", null=True, blank=True, default=0)
    box_weight_count = models.DecimalField("Кг коробок (получено)", max_digits=10, decimal_places=3, null=True, blank=True, default=0)


    total_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Сумма")


    class Meta:
        verbose_name = "Остаток на складе"
        verbose_name_plural = "Остатки на складах"
        unique_together = ('warehouse', 'product','dealer')
    

    def __str__(self):
        return f"{self.warehouse} — {self.product}"
    
    def amount_due(self):
        # примерный расчёт
        if self.total_price and self.dealer and self.dealer.dealer_percentage:
            percent = self.dealer.dealer_percentage
            return self.total_price * (1 - percent / 100)
        return None

    def save(self, *args, **kwargs):
        # Автоподтяжка цен с продукта, если не заданы
        if not self.price_per_unit and self.product:
            self.price_per_unit = self.product.price_per_unit

        if not self.price_per_kg and self.product:
            self.price_per_kg = self.product.price_per_kg

        # Не трогаем self.units и self.kg — они приходят напрямую с доставки

        # Выполняем расчёты
        ##################################################################################################################################################################self.pull_from_product(self.product)
        self.calculate_fields()

        # Вычисляем сумму (если есть цена и количество)
        if not self.total_price:
            total = Decimal('0.00')
            if self.units and self.price_per_unit:
                total += Decimal(self.units) * self.price_per_unit
            if self.kg and self.price_per_kg:
                total += Decimal(self.kg) * self.price_per_kg
            self.total_price = total or None

        super().save(*args, **kwargs)



############################################################################################################################################









class FactoryDebt(models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE)
    delivery = models.OneToOneField('Delivery', on_delete=models.CASCADE, related_name='factory_debt', null=True, blank=True)
    amount_due = models.DecimalField("Сумма товара % ",max_digits=12, decimal_places=2, default=Decimal('0.00'))
    date_created = models.DateTimeField(auto_now_add=True)
    dealer_total_debt = models.DecimalField("Общий долг дилера", max_digits=15, decimal_places=2, null=True, blank=True)
    
    def __str__(self):
        return f"Долг дилера {self.dealer.name} по доставке #{self.delivery.id}: {self.amount_due}"
    
    def save(self, *args, **kwargs):
        is_new = self.pk is None
        super().save(*args, **kwargs)
        # Обновляем общий долг дилера при любом изменении FactoryDebt
        self.update_dealer_total_debt()
    
    def update_dealer_total_debt(self):
        """Обновляет dealer_total_debt для всех FactoryDebt этого дилера"""
        total_debt = FactoryDebt.objects.filter(
            dealer=self.dealer
        ).aggregate(total=Sum('amount_due'))['total'] or Decimal('0.00')
        
        # Обновляем все записи FactoryDebt с новым общим долгом
        FactoryDebt.objects.filter(dealer=self.dealer).update(
            dealer_total_debt=total_debt
        )
    
    def delete(self, *args, **kwargs):
        dealer = self.dealer
        result = super().delete(*args, **kwargs)
        # Обновляем общий долг дилера после удаления
        total_debt = FactoryDebt.objects.filter(
            dealer=dealer
        ).aggregate(total=Sum('amount_due'))['total'] or Decimal('0.00')
        
        FactoryDebt.objects.filter(dealer=dealer).update(
            dealer_total_debt=total_debt
        )
        return result
    









class ReturnDelivery(CalculationMixin, models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    warehouse = models.ForeignKey(Warehouse, on_delete=models.CASCADE, verbose_name="Склад")


        
    category = models.ForeignKey(Category, on_delete=models.CASCADE, verbose_name="Категория", null=True, blank=True)

    product = ChainedForeignKey(
        Product,
        chained_field="category",
        chained_model_field="category",
        show_all=False,
        auto_choose=True,
        sort=True,
        on_delete=models.CASCADE,
        verbose_name="Продукт"
    )



    
    # возвратные количества
    units_count = models.PositiveIntegerField(default=0, verbose_name="Возврат: Шт")
    kg_count = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Возврат: Кг")
    block_count = models.PositiveIntegerField(default=0, verbose_name="Блоков")
    box_count = models.PositiveIntegerField(default=0, verbose_name="Коробок")

    dealer_percentage = models.DecimalField("Процент дилера", max_digits=5, decimal_places=2, null=True, blank=True)

    # сумма, уменьшающая долг
    debt_reduction = models.DecimalField(max_digits=10,decimal_places=2,default=Decimal("0.00"),verbose_name="Уменьшить долг на",null=True, blank=True)

    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Общая сумма")
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время возврата")

    class Meta:
        verbose_name = "Возврат на завод"
        verbose_name_plural = "Возвраты на завод"



    def clean(self):
        super().clean()

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        if self.product:
            has_block_settings = (
                self.product.units_in_block is not None or
                self.product.weight_per_block_kg is not None
            )

            has_box_settings = (
                self.product.manual_units_per_box is not None or
                self.product.manual_weight_per_box is not None or
                (
                    (self.product.units_in_block is not None or self.product.weight_per_block_kg is not None) and
                    getattr(self.product, 'blocks_in_box', None) is not None
                ) or
                (getattr(self.product, 'units_per_box', None) or 0) > 0 or
                (getattr(self.product, 'weight_per_box', None) or 0) > 0
            )

            block_errors = {}
            if self.block_count and self.block_count > 0 and not has_block_settings:
                block_errors['block_count'] = (
                    f'Продукт «{self.product.name}» не имеет настроек блоков '
                    f'(units_in_block, weight_per_block_kg). '
                    f'Нельзя указывать количество блоков.'
                )
            if self.box_count and self.box_count > 0 and not has_box_settings:
                block_errors['box_count'] = (
                    f'Продукт «{self.product.name}» не имеет настроек коробок '
                    f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                    f'Нельзя указывать количество коробок.'
                )
            if block_errors:
                raise ValidationError(block_errors)

        try:
            wp = WarehouseProduct.objects.get(
                dealer=self.dealer,
                warehouse=self.warehouse,
                product=self.product
            )
        except WarehouseProduct.DoesNotExist:
            raise ValidationError("Ошибка: такого товара нет на складе у выбранного дилера.")

        # Проверка достаточности товара на складе (с системой распаковки)
        is_weight_based = self._is_weight_based_product()

        if is_weight_based:
            # Весовая система - конвертируем в кг
            warehouse_total = self._convert_to_kg(
                kg_count=wp.kg_count,
                block_count=wp.block_count,
                box_count=wp.box_count,
                units_count=wp.units_count
            )

            return_total = self._convert_to_kg(
                kg_count=self.kg_count,
                block_count=self.block_count,
                box_count=self.box_count,
                units_count=self.units_count
            )

            if warehouse_total < return_total:
                shortage_amount = return_total - warehouse_total
                shortage_converted = self._convert_from_kg(shortage_amount)
                shortage_text = []
                if shortage_converted['box_count'] > 0:
                    shortage_text.append(f"{shortage_converted['box_count']} коробок")
                if shortage_converted['block_count'] > 0:
                    shortage_text.append(f"{shortage_converted['block_count']} блоков")
                if shortage_converted['kg_count'] > 0:
                    shortage_text.append(f"{shortage_converted['kg_count']:.3f} кг")
                shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount:.3f} кг"

                raise ValidationError(
                    f"Недостаточно товара на складе! "
                    f"Доступно: {warehouse_total:.3f} кг, требуется: {return_total:.3f} кг. "
                    f"Не хватает: {shortage_str}"
                )
        else:
            # Штучная система - конвертируем в штуки
            warehouse_total = self._convert_to_units(
                units_count=wp.units_count,
                block_count=wp.block_count,
                box_count=wp.box_count
            )

            return_total = self._convert_to_units(
                units_count=self.units_count,
                block_count=self.block_count,
                box_count=self.box_count
            )

            if warehouse_total < return_total:
                shortage_amount = return_total - warehouse_total
                shortage_converted = self._convert_from_units_to_stock(shortage_amount)
                shortage_text = []
                if shortage_converted['box_count'] > 0:
                    shortage_text.append(f"{shortage_converted['box_count']} коробок")
                if shortage_converted['block_count'] > 0:
                    shortage_text.append(f"{shortage_converted['block_count']} блоков")
                if shortage_converted['units_count'] > 0:
                    shortage_text.append(f"{shortage_converted['units_count']} штук")
                shortage_str = ", ".join(shortage_text) if shortage_text else f"{shortage_amount} штук"

                raise ValidationError(
                    f"Недостаточно товара на складе! "
                    f"Доступно: {warehouse_total} шт, требуется: {return_total} шт. "
                    f"Не хватает: {shortage_str}"
                )







    def save(self, *args, **kwargs):
        is_new = self.pk is None

        # Подтягиваем процент дилера если не указан вручную
        if self.dealer_percentage is None:
            self.dealer_percentage = self.dealer.percentage or Decimal('0.00')

        self.full_clean()
        self.calculate_fields()  # Рассчитаем сумму возврата

        # Рассчитываем сумму уменьшения долга с учетом процента дилера
        if self.total_price is not None:
            self.debt_reduction = self.total_price * (Decimal('100.00') - self.dealer_percentage) / Decimal('100.00')
        else:
            self.debt_reduction = Decimal('0.00')

        super().save(*args, **kwargs)

        if is_new:
            with transaction.atomic():
                # УМЕНЬШАЕМ склад (WarehouseProduct)
                wp = WarehouseProduct.objects.filter(
                    dealer=self.dealer,
                    warehouse=self.warehouse,
                    product=self.product
                ).first()

                if wp:
                    wp.adjust_stock(
                        units_count=self.units_count,
                        kg_count=self.kg_count,
                        block_count=self.block_count,
                        box_count=self.box_count,
                        decrease=True
                    )
                    wp.save()

                # Уменьшаем общий долг дилера (через FactoryDebt)
                if self.debt_reduction and self.debt_reduction > 0:
                    latest_debt = FactoryDebt.objects.filter(dealer=self.dealer).order_by("-date_created").first()
                    if latest_debt:
                        latest_debt.dealer_total_debt = max(
                            Decimal("0.00"),
                            (latest_debt.dealer_total_debt or Decimal("0.00")) - self.debt_reduction
                        )
                        latest_debt.save()















################PPPPPPPPPPPPPPPPPPPUUUUUUUUUUUUUUUUUUUUUUUUUULLLLLLLLLLLLLLLLLLLLL



# В models.py добавляем:
class DealerMoney(models.Model):
    """Деньги дилера - все в одной простой модели"""
    dealer = models.OneToOneField(Dealer, on_delete=models.CASCADE, related_name="money")
    
    # Наличные
    cash_amount = models.DecimalField("Наличные", max_digits=12, decimal_places=2, default=0)
    
    # Банковские счета (просто общая сумма)
    bank_amount = models.DecimalField("На счетах", max_digits=15, decimal_places=2, default=0)
    
    # Банковские карты (просто общая сумма)
    card_amount = models.DecimalField("На картах", max_digits=12, decimal_places=2, default=0)

    # Деньги, полученные от торговых (для расходов — списываются в первую очередь)
    trading_pool = models.DecimalField(
        "Деньги от торговых",
        max_digits=15,
        decimal_places=2,
        default=0,
        help_text="Сумма, переданная торговыми дилеру; расходы списываются отсюда в первую очередь",
    )
    
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время")

    class Meta:
        verbose_name = "Деньги дилера"
        verbose_name_plural = "Деньги дилеров"

    def total_amount(self):
        """Общая сумма всех денег"""
        return self.cash_amount + self.bank_amount + self.card_amount
    
    total_amount.short_description = "Всего денег"

    def get_available_amount(self, payment_method=None):
        """Получить доступную сумму для указанного способа оплаты"""
        if payment_method == 'cash':
            return self.cash_amount
        elif payment_method == 'bank':
            return self.bank_amount
        elif payment_method == 'card':
            return self.card_amount
        else:
            return self.total_amount()
    
    
    def get_available_funds_display(self):
        """Красивое отображение доступных средств"""
        return (
            f"Наличные: {self.cash_amount}, "
            f"Банк: {self.bank_amount}, "
            f"Карта: {self.card_amount}, "
            f"От торговых: {self.trading_pool}, "
            f"Всего: {self.total_amount()}"
        )



    def __str__(self):
        return f"Деньги {self.dealer.name}"


class Debt(models.Model):
    """Долг магазина дилеру"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = models.ForeignKey(Salesperson, on_delete=models.CASCADE, verbose_name="Торговый представитель")
    
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="debts")
    amount = models.DecimalField("Сумма долга", max_digits=15, decimal_places=2, default=0)
    description = models.TextField("Описание", blank=True)
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время действии")
    class Meta:
        verbose_name = "Долг магазина"
        verbose_name_plural = "Долги магазинов"
    
    def __str__(self):
        return f"Долг {self.shop.name}: {self.amount}"






class SalespersonDebt(models.Model):
    """Долг торгового представителя магазину (только минусовые ситуации)"""
    salesperson = models.ForeignKey(Salesperson, on_delete=models.CASCADE, related_name="salesperson_debts")
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="salesperson_debts")
    
    # Только отрицательные значения: торговый должен магазину товар
    amount = models.DecimalField("Сумма долга", max_digits=15, decimal_places=2, default=0)
    
    description = models.TextField("Описание", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлен", auto_now=True)
    
    class Meta:
        verbose_name = "Минус торгового перед магазином"
        verbose_name_plural = "Минусы торговых перед магазинами"
        unique_together = ['salesperson', 'shop']
    
    def __str__(self):
        if self.amount < 0:
            return f"Торговый {self.salesperson.name} должен магазину {self.shop.name}: {-self.amount}"
        else:
            return f"Нет долга: {self.salesperson.name} - {self.shop.name}"
    
    def save(self, *args, **kwargs):
        # Обеспечиваем, что amount всегда ≤ 0 (только минусовые ситуации)
        if self.amount > 0:
            self.amount = Decimal('0.00')
        super().save(*args, **kwargs)
    
    def get_absolute_debt(self):
        """Возвращает абсолютное значение долга (положительное число)"""
        return abs(self.amount) if self.amount < 0 else Decimal('0.00')
    
    def reduce_with_delivery(self, delivery_amount, description=""):
        """Уменьшить минус за счет поставки товара"""
        from decimal import Decimal
        
        if delivery_amount <= 0:
            return False, Decimal('0.00')
        
        # Сколько можно погасить из текущего минуса
        reducible_amount = min(delivery_amount, self.get_absolute_debt())
        
        if reducible_amount > 0:
            # Увеличиваем amount (уменьшаем минус)
            self.amount += reducible_amount
            if self.amount > 0:
                self.amount = Decimal('0.00')  # Не допускаем плюс
            
            self.description = f"Погашение поставкой: {reducible_amount}. {description}"
            self.save()
            
            return True, reducible_amount
        
        return False, Decimal('0.00')
    
    @classmethod
    def get_active_minuses(cls, salesperson=None, shop=None):
        """Получить активные минусы (только где торговый должен)"""
        queryset = cls.objects.filter(amount__lt=0)
        
        if salesperson:
            queryset = queryset.filter(salesperson=salesperson)
        if shop:
            queryset = queryset.filter(shop=shop)
            
        return queryset.order_by('amount')  # Самые большие минусы первыми



###############shop log bergi 


class PaymentMethod(models.TextChoices):
    CASH = 'cash', 'Наличные'
    BANK = 'bank', 'Банковский счет'
    CARD = 'card', 'Банковская карта'

class SalespersonMoney(models.Model):
    """Money collected by a salesperson from shops before it is handed to the dealer."""
    salesperson = models.OneToOneField(Salesperson, on_delete=models.CASCADE, related_name="money")
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    cash_amount = models.DecimalField("Наличные", max_digits=12, decimal_places=2, default=0)
    bank_amount = models.DecimalField("На счете", max_digits=15, decimal_places=2, default=0)
    card_amount = models.DecimalField("На карте", max_digits=12, decimal_places=2, default=0)
    sent_at = models.DateTimeField(auto_now_add=True, verbose_name="Время")

    class Meta:
        verbose_name = "Деньги торгового"
        verbose_name_plural = "Деньги торговых"

    def total_amount(self):
        return self.cash_amount + self.bank_amount + self.card_amount

    total_amount.short_description = "Всего денег"

    def get_available_amount(self, payment_method=None):
        if payment_method == 'cash':
            return self.cash_amount
        if payment_method == 'bank':
            return self.bank_amount
        if payment_method == 'card':
            return self.card_amount
        return self.total_amount()

    def get_available_funds_display(self):
        return (
            f"Наличные: {self.cash_amount}, "
            f"Банк: {self.bank_amount}, "
            f"Карта: {self.card_amount}, "
            f"Всего: {self.total_amount()}"
        )

    def __str__(self):
        return f"Деньги {self.salesperson.name}"


class PaymentLog(models.Model):
    """Лог всех финансовых операций"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, related_name="payment_logs")
    shop = models.ForeignKey(Shop, on_delete=models.SET_NULL, null=True, blank=True, related_name="payment_logs")
    salesperson = models.ForeignKey(Salesperson, on_delete=models.SET_NULL, null=True, blank=True, related_name="payment_logs")
    
    payment_method = models.CharField("Способ оплаты", max_length=10, choices=PaymentMethod.choices)
    amount = models.DecimalField("Сумма", max_digits=15, decimal_places=2)
    
    description = models.TextField("Описание операции", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    
    class Meta:
        verbose_name = "Лог операции"
        verbose_name_plural = "Лог операций"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Оплата {self.amount} от {self.get_payment_method_display()} - {self.created_at}"

@receiver(post_save, sender=Dealer)
def create_dealer_money(sender, instance, created, **kwargs):
    if created and not kwargs.get('raw'):  # raw — загрузка снимка данных на сервер дилера
        DealerMoney.objects.create(dealer=instance)


@receiver(post_save, sender=Salesperson)
def create_salesperson_money(sender, instance, created, **kwargs):
    if created and not kwargs.get('raw'):
        SalespersonMoney.objects.create(salesperson=instance, dealer=instance.dealer)


class SalespersonDealerPayment(models.Model):
    """Payment from a salesperson to the dealer for money collected from shops."""
    PAYMENT_METHODS = [
        ('cash', 'Наличные'),
        ('card', 'Карта'),
        ('bank', 'Счет'),
    ]

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель"
    )
    amount = models.DecimalField("Сумма", max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    payment_method = models.CharField("Способ оплаты", max_length=10, choices=PAYMENT_METHODS)
    CARD_DESTINATION_CHOICES = [
        ('bank', 'На счет дилера (автоматически)'),
        ('card', 'На карту дилера (вручную)'),
    ]
    card_destination = models.CharField(
        "Куда зачислить (для карты)",
        max_length=10,
        choices=CARD_DESTINATION_CHOICES,
        default='bank',
        blank=True,
        null=True
    )
    description = models.TextField("Описание", blank=True)
    payment_date = models.DateTimeField("Дата оплаты", default=timezone.now, editable=False)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )
    is_processed = models.BooleanField("Обработан", default=False)
    processed_date = models.DateTimeField("Дата обработки", null=True, blank=True)

    class Meta:
        verbose_name = "Оплата торгового дилеру"
        verbose_name_plural = "Оплаты торговых дилеру"
        ordering = ['-payment_date']

    def __str__(self):
        return f"{self.salesperson.name} -> {self.dealer.name}: {self.amount}"

    def get_available_funds_info(self):
        try:
            money = SalespersonMoney.objects.get(salesperson=self.salesperson)
            return {
                'cash': money.cash_amount,
                'bank': money.bank_amount,
                'card': money.card_amount,
                'total': money.total_amount()
            }
        except SalespersonMoney.DoesNotExist:
            return {'cash': 0, 'bank': 0, 'card': 0, 'total': 0}

    def clean(self):
        super().clean()

        if self.salesperson and self.dealer and self.salesperson.dealer_id != self.dealer_id:
            raise ValidationError({'salesperson': "Торговый должен принадлежать выбранному дилеру"})

        if self.is_processed or not self.salesperson or not self.payment_method or not self.amount:
            return

        funds_info = self.get_available_funds_info()
        available = funds_info.get(self.payment_method, Decimal('0.00'))
        if self.amount > available:
            method_name = dict(self.PAYMENT_METHODS).get(self.payment_method, self.payment_method)
            raise ValidationError({
                'amount': f"Недостаточно средств у торгового на {method_name}. Доступно: {available}, требуется: {self.amount}"
            })

    def process_payment(self):
        if self.is_processed:
            return False, "Платеж уже обработан"

        with transaction.atomic():
            salesperson_money = SalespersonMoney.objects.select_for_update().get(salesperson=self.salesperson)
            dealer_money, _ = DealerMoney.objects.select_for_update().get_or_create(
                dealer=self.dealer,
                defaults={
                    'cash_amount': Decimal('0.00'),
                    'bank_amount': Decimal('0.00'),
                    'card_amount': Decimal('0.00'),
                    'trading_pool': Decimal('0.00'),
                }
            )

            if self.amount > salesperson_money.get_available_amount(self.payment_method):
                method_name = dict(self.PAYMENT_METHODS).get(self.payment_method, self.payment_method)
                return False, f"Недостаточно средств у торгового на {method_name}"

            if self.payment_method == 'cash':
                salesperson_money.cash_amount -= self.amount
                dealer_money.cash_amount += self.amount
            elif self.payment_method == 'card':
                salesperson_money.card_amount -= self.amount
                if self.card_destination == 'bank':
                    dealer_money.bank_amount += self.amount
                else:
                    dealer_money.card_amount += self.amount
            elif self.payment_method == 'bank':
                salesperson_money.bank_amount -= self.amount
                dealer_money.bank_amount += self.amount

            salesperson_money.save()
            dealer_money.trading_pool += self.amount
            dealer_money.save()

            self.is_processed = True
            self.processed_date = timezone.now()
            super(SalespersonDealerPayment, self).save(update_fields=['is_processed', 'processed_date'])

            dest_text = ""
            if self.payment_method == 'card':
                if self.card_destination == 'bank':
                    dest_text = " (Карта -> Счет)"
                else:
                    dest_text = " (Карта -> Карта)"

            PaymentLog.objects.create(
                dealer=self.dealer,
                salesperson=self.salesperson,
                payment_method=self.payment_method,
                amount=self.amount,
                description=f"Торговый {self.salesperson.name} сдал деньги дилеру{dest_text}. {self.description}"
            )

        return True, "Платеж обработан"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        self.full_clean()
        super().save(*args, **kwargs)

        if creating and not self.is_processed:
            success, message = self.process_payment()
            if not success:
                self.delete()
                raise ValidationError(message)



















###MMMMMMMMAAAAGazyndan pul alynyar

class ShopPayment(models.Model):
    """Модель для взятия денег от магазина"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    
    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Торговый представитель"
    )

    shop = ChainedForeignKey(
        Shop,
        chained_field="salesperson",
        chained_model_field="salesperson",
        show_all=False,
        auto_choose=True,
        on_delete=models.CASCADE,
        verbose_name="Магазин"
    )
    
    shop_code = models.CharField("Код магазина", max_length=50, blank=True)
    current_debt = models.DecimalField("Текущий долг", max_digits=15, decimal_places=2, default=0)
    
    PAYMENT_METHODS = [
        ('cash', 'Наличные'),
        ('card', 'Карта'),
        ('bank', 'Банковский счет'),
    ]
    payment_method = models.CharField("Способ оплаты", max_length=10, choices=PAYMENT_METHODS)
    
    amount = models.DecimalField("Сумма", max_digits=15, decimal_places=2, validators=[MinValueValidator(Decimal('0.01'))])
    
    description = models.TextField("Описание", blank=True)
    payment_date = models.DateTimeField("Дата оплаты", default=timezone.now, editable=False)
    client_uuid = models.CharField(
        "ID записи с телефона", max_length=64, unique=True, null=True, blank=True, editable=False,
        help_text="Уникальный ID из мобильного приложения — защита от дублей при повторной отправке",
    )

    class Meta:
        verbose_name = "Оплата от магазина"
        verbose_name_plural = "Оплаты от магазинов"
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"Оплата от {self.shop.name if self.shop else 'No Shop'} - {self.amount}"
        
    def clean(self):
        """Валидация данных"""
        super().clean()
        
        if self.shop:
            self.shop_code = self.shop.coa_code or ""
            self.current_debt = self.shop.total_debt()
    
    def save(self, *args, **kwargs):
        if self.shop:
            self.shop_code = self.shop.coa_code or ""
            self.current_debt = self.shop.total_debt()
        
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new and self.amount > 0:
            PaymentLog.objects.create(
                dealer=self.dealer,
                shop=self.shop,
                salesperson=self.salesperson,
                payment_method=self.payment_method,
                amount=self.amount,
                description=f"Оплата от магазина {self.shop.name}. {self.description}"
            )
            
            # Получаем или создаем запись в Debt (которая уже содержит начальный долг)
            debt = Debt.objects.filter(shop=self.shop).order_by('id').first()
            if debt is None:
                debt = Debt(
                    shop=self.shop,
                    dealer=self.dealer,
                    salesperson=self.salesperson,
                    amount=Decimal('0.00'),
                )
            
            # Уменьшаем долг магазина на всю сумму оплаты
            debt.amount -= self.amount
            
            # Если возникла переплата, отражаем это
            if debt.amount < 0:
                overpayment = abs(debt.amount)
                debt.description = f"Переплата! Торговый должен магазину товар на {overpayment}. {self.description}"
                
                # Также создаем/увеличиваем минус у торгового
                salesperson_debt, created = SalespersonDebt.objects.get_or_create(
                    salesperson=self.salesperson,
                    shop=self.shop,
                    defaults={'amount': Decimal('0.00')}
                )
                salesperson_debt.amount -= overpayment
                salesperson_debt.description = f"Переплата! Торговый должен магазину товар на {overpayment}. {self.description}"
                salesperson_debt.save()
                
                # Обновляем описание в PaymentLog
                PaymentLog.objects.filter(
                    dealer=self.dealer,
                    shop=self.shop,
                    salesperson=self.salesperson,
                    amount=self.amount
                ).update(
                    description=f"Оплата от магазина {self.shop.name}. Переплата: {overpayment}. {self.description}"
                )
            else:
                debt.description = f"Оплата. {self.description}"
                
            debt.save()
            
            # Пополняем деньги дилера
            salesperson_money, created = SalespersonMoney.objects.get_or_create(
                salesperson=self.salesperson,
                defaults={
                    'dealer': self.dealer,
                    'cash_amount': Decimal('0.00'),
                    'bank_amount': Decimal('0.00'),
                    'card_amount': Decimal('0.00')
                }
            )
            
            if self.payment_method == 'cash':
                salesperson_money.cash_amount += self.amount
            elif self.payment_method == 'card':
                salesperson_money.card_amount += self.amount
            elif self.payment_method == 'bank':
                salesperson_money.bank_amount += self.amount
            
            salesperson_money.dealer = self.dealer
            salesperson_money.save()
            
            ShopBalance.refresh_for_shop(
                self.shop,
                dealer=self.dealer,
                salesperson=self.salesperson,
                on_date=self.payment_date,
            )















##########Diler zawoda pul ugratyar


class FactoryPayment(models.Model):
    """Платежи дилера на завод для погашения долгов"""
    PAYMENT_METHODS = [
        ('cash', 'Наличные'),
        ('bank', 'Банковский перевод'),
        ('card', 'Карта'),
    ]
    
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    amount = models.DecimalField("Сумма платежа", max_digits=15, decimal_places=2, 
                               validators=[MinValueValidator(Decimal('0.01'))])
    payment_method = models.CharField("Способ оплаты", max_length=10, choices=PAYMENT_METHODS)
    description = models.TextField("Описание платежа", blank=True)
    payment_date = models.DateTimeField("Дата платежа", auto_now_add=True)
    is_processed = models.BooleanField("Обработан", default=False)
    processed_date = models.DateTimeField("Дата обработки", null=True, blank=True)
    
    class Meta:
        verbose_name = "Платеж на завод"
        verbose_name_plural = "Платежи на завод"
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"Платеж {self.amount} от {self.dealer.name} - {self.payment_date.strftime('%d.%m.%Y')}"
    
    def get_available_funds_info(self):
        """Получить информацию о доступных средствах"""
        try:
            dealer_money = DealerMoney.objects.get(dealer=self.dealer)
            return {
                'cash': dealer_money.cash_amount,
                'bank': dealer_money.bank_amount,
                'card': dealer_money.card_amount,
                'total': dealer_money.total_amount()
            }
        except DealerMoney.DoesNotExist:
            return {'cash': 0, 'bank': 0, 'card': 0, 'total': 0}
    
    def clean(self):
        """Проверка что у дилера достаточно денег для платежа"""
        super().clean()
        
        if not self.is_processed and self.amount > 0:
            funds_info = self.get_available_funds_info()
            available = funds_info.get(self.payment_method, 0)
            total_available = funds_info['total']
            
            error_messages = []
            
            # Проверка конкретного способа оплаты
            if self.amount > available:
                method_name = dict(self.PAYMENT_METHODS).get(self.payment_method, self.payment_method)
                error_messages.append(
                    f"Недостаточно средств на {method_name}. "
                    f"Доступно: {available}, требуется: {self.amount}"
                )
            
            # Проверка общей суммы (на всякий случай)
            if self.amount > total_available:
                error_messages.append(
                    f"Общая недостаточность средств. "
                    f"Всего доступно: {total_available}, требуется: {self.amount}"
                )
            
            if error_messages:
                raise ValidationError({
                    'amount': error_messages,
                    'payment_method': "Проверьте выбранный способ оплаты"
                })
    
    def process_payment(self):
        """Обработать платеж - списать деньги и уменьшить долг"""
        if self.is_processed:
            return False, "Платеж уже обработан"
        
        try:
            # Предварительная проверка
            funds_info = self.get_available_funds_info()
            available = funds_info.get(self.payment_method, 0)
            
            if self.amount > available:
                method_name = dict(self.PAYMENT_METHODS).get(self.payment_method, self.payment_method)
                return False, f"Недостаточно средств на {method_name}. Доступно: {available}"
            
            with transaction.atomic():
                # 1. Списать деньги у дилера
                dealer_money = DealerMoney.objects.get(dealer=self.dealer)
                
                if self.payment_method == 'cash':
                    dealer_money.cash_amount -= self.amount
                elif self.payment_method == 'bank':
                    dealer_money.bank_amount -= self.amount
                elif self.payment_method == 'card':
                    dealer_money.card_amount -= self.amount
                
                dealer_money.save()
                
                # 2. Найти самый старый долг и погасить его
                remaining_amount = self.amount
                factory_debts = FactoryDebt.objects.filter(
                    dealer=self.dealer, 
                    amount_due__gt=0
                ).order_by('date_created')
                
                paid_debts = []
                
                for debt in factory_debts:
                    if remaining_amount <= 0:
                        break
                    
                    amount_to_pay = min(remaining_amount, debt.amount_due)
                    debt.amount_due -= amount_to_pay
                    remaining_amount -= amount_to_pay
                    debt.save()
                    paid_debts.append((debt, amount_to_pay))
                
                # 3. Обновить общий долг дилера
                total_debt = FactoryDebt.objects.filter(
                    dealer=self.dealer
                ).aggregate(total=Sum('amount_due'))['total'] or Decimal('0.00')
                
                # Обновляем все записи FactoryDebt с новым общим долгом
                FactoryDebt.objects.filter(dealer=self.dealer).update(
                    dealer_total_debt=total_debt
                )
                
                # 4. Пометить платеж как обработанный
                self.is_processed = True
                self.processed_date = timezone.now()
                self.save()
                
                # 5. Записать в лог
                PaymentLog.objects.create(
                    dealer=self.dealer,
                    payment_method=self.payment_method,
                    amount=-self.amount,  # Отрицательная сумма - расход
                    description=f"Платеж на завод: {self.description}. "
                               f"Погашены долги: {', '.join([f'#{d.id} на {a}' for d, a in paid_debts])}"
                )
                
                return True, f"Платеж обработан. Погашено: {self.amount - remaining_amount}"
                
        except Exception as e:
            return False, f"Ошибка обработки платежа: {str(e)}"
    
    def save(self, *args, **kwargs):
        # При создании проверяем можно ли сразу обработать
        creating = self.pk is None
        
        # Всегда делаем полную очистку перед сохранением
        self.full_clean()
        
        super().save(*args, **kwargs)
        
        # Автоматическая обработка при создании
        if creating and not self.is_processed:
            success, message = self.process_payment()
            if not success:
                # Удаляем запись если не удалось обработать
                self.delete()
                raise ValidationError(message)


class ExpenseType(models.Model):
    """Тип расхода — можно добавлять свои типы."""
    name = models.CharField("Тип расхода", max_length=100, unique=True)
    is_system = models.BooleanField("Системный", default=False, editable=False)

    class Meta:
        verbose_name = "Тип расхода"
        verbose_name_plural = "Типы расходов"
        ordering = ['name']

    def __str__(self):
        return self.name

    def delete(self, *args, **kwargs):
        if self.is_system:
            raise ValidationError("Нельзя удалить системный тип расхода")
        super().delete(*args, **kwargs)


class DealerExpense(models.Model):
    """Расходы дилера: торговый, база, офис и т.д."""

    class ExpenseCategory(models.TextChoices):
        TRADING = 'trading', 'Торговый'
        WAREHOUSE = 'warehouse', 'База'
        OFFICE = 'office', 'Офис'
        OTHER = 'other', 'Прочее'

    class ExpenseSource(models.TextChoices):
        TRADING_THEN_CASH = 'trading_then_cash', 'От денег торгового, затем наличные'
        ACCOUNT = 'account', 'Со счёта'
        CASH = 'cash', 'Из наличной кассы'

    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер", related_name="expenses")
    expense_type = models.ForeignKey(ExpenseType, on_delete=models.PROTECT, verbose_name="Тип расхода")
    category = models.CharField(
        "Категория",
        max_length=20,
        choices=ExpenseCategory.choices,
        default=ExpenseCategory.OTHER,
    )
    salesperson = ChainedForeignKey(
        Salesperson,
        chained_field="dealer",
        chained_model_field="dealer",
        show_all=False,
        auto_choose=True,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Торговый представитель",
    )
    amount = models.DecimalField(
        "Сумма расхода",
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    source = models.CharField(
        "Источник списания",
        max_length=20,
        choices=ExpenseSource.choices,
        default=ExpenseSource.TRADING_THEN_CASH,
    )
    description = models.TextField("Описание", blank=True)
    expense_date = models.DateTimeField("Дата расхода", auto_now_add=True)
    is_processed = models.BooleanField("Обработан", default=False)
    processed_date = models.DateTimeField("Дата обработки", null=True, blank=True)
    is_auto_record = models.BooleanField(
        "Автоматическая запись",
        default=False,
        help_text="Создана автоматически (например, комиссия при выводе со счёта)",
    )
    deducted_from_trading = models.DecimalField(
        "Списано от торговых", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    deducted_from_cash = models.DecimalField(
        "Списано из наличных", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    deducted_from_account = models.DecimalField(
        "Списано со счёта", max_digits=15, decimal_places=2, default=0, editable=False,
    )

    class Meta:
        verbose_name = "Расход дилера"
        verbose_name_plural = "Расходы дилера"
        ordering = ['-expense_date']

    def __str__(self):
        return f"{self.dealer.name}: {self.expense_type.name} — {self.amount}"

    def get_deduction_preview(self):
        """Предпросмотр списания без изменения данных."""
        try:
            dealer_money = DealerMoney.objects.get(dealer=self.dealer)
            trading_pool = dealer_money.trading_pool
        except DealerMoney.DoesNotExist:
            trading_pool = Decimal('0.00')

        from_trading = from_cash = from_account = Decimal('0.00')
        if self.source == self.ExpenseSource.TRADING_THEN_CASH:
            from_trading = min(self.amount, trading_pool)
            from_cash = self.amount - from_trading
        elif self.source == self.ExpenseSource.ACCOUNT:
            from_account = self.amount
        elif self.source == self.ExpenseSource.CASH:
            from_cash = self.amount

        return {
            'from_trading': from_trading,
            'from_cash': from_cash,
            'from_account': from_account,
            'trading_pool_available': trading_pool,
        }

    def process_expense(self):
        if self.is_processed:
            return False, "Расход уже обработан"
        if self.is_auto_record:
            return False, "Автоматическая запись не требует обработки"

        with transaction.atomic():
            dealer_money, _ = DealerMoney.objects.select_for_update().get_or_create(
                dealer=self.dealer,
                defaults={
                    'cash_amount': Decimal('0.00'),
                    'bank_amount': Decimal('0.00'),
                    'card_amount': Decimal('0.00'),
                    'trading_pool': Decimal('0.00'),
                },
            )

            from_trading = from_cash = from_account = Decimal('0.00')

            if self.source == self.ExpenseSource.TRADING_THEN_CASH:
                from_trading = min(self.amount, dealer_money.trading_pool)
                dealer_money.trading_pool -= from_trading
                from_cash = self.amount - from_trading
                dealer_money.cash_amount -= from_cash
            elif self.source == self.ExpenseSource.ACCOUNT:
                from_account = self.amount
                dealer_money.bank_amount -= from_account
            elif self.source == self.ExpenseSource.CASH:
                from_cash = self.amount
                dealer_money.cash_amount -= from_cash

            dealer_money.save()

            self.deducted_from_trading = from_trading
            self.deducted_from_cash = from_cash
            self.deducted_from_account = from_account
            self.is_processed = True
            self.processed_date = timezone.now()
            super(DealerExpense, self).save(update_fields=[
                'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
                'is_processed', 'processed_date',
            ])

            source_label = dict(self.ExpenseSource.choices).get(self.source, self.source)
            PaymentLog.objects.create(
                dealer=self.dealer,
                salesperson=self.salesperson,
                payment_method='bank' if self.source == self.ExpenseSource.ACCOUNT else 'cash',
                amount=-self.amount,
                description=(
                    f"Расход [{self.get_category_display()}] {self.expense_type.name}: "
                    f"{source_label}. {self.description}"
                ),
            )

        return True, "Расход обработан"

    def unprocess_expense(self):
        """Возврат списанных средств обратно в кассу/счёт при редактировании или удалении."""
        if not self.is_processed or self.is_auto_record:
            return
        with transaction.atomic():
            try:
                dealer_money = DealerMoney.objects.select_for_update().get(dealer=self.dealer)
                dealer_money.trading_pool += self.deducted_from_trading
                dealer_money.cash_amount += self.deducted_from_cash
                dealer_money.bank_amount += self.deducted_from_account
                dealer_money.save()
            except DealerMoney.DoesNotExist:
                pass

            PaymentLog.objects.create(
                dealer=self.dealer,
                salesperson=self.salesperson,
                payment_method='bank' if self.source == self.ExpenseSource.ACCOUNT else 'cash',
                amount=self.amount,
                description=(
                    f"Отмена/изменение расхода [{self.get_category_display()}] {self.expense_type.name}: "
                    f"Возврат {self.amount} TMT"
                ),
            )
            self.deducted_from_trading = Decimal('0.00')
            self.deducted_from_cash = Decimal('0.00')
            self.deducted_from_account = Decimal('0.00')
            self.is_processed = False
            self.processed_date = None

    def save(self, *args, **kwargs):
        creating = self.pk is None
        self.full_clean()

        if not creating and not self.is_auto_record:
            old_obj = DealerExpense.objects.filter(pk=self.pk).first()
            if old_obj and old_obj.is_processed:
                old_obj.unprocess_expense()
                self.is_processed = False

        super().save(*args, **kwargs)

        if not self.is_processed and not self.is_auto_record:
            success, message = self.process_expense()
            if not success:
                self.delete()
                raise ValidationError(message)

    def delete(self, *args, **kwargs):
        if self.is_processed and not self.is_auto_record:
            self.unprocess_expense()
        super().delete(*args, **kwargs)


class AccountWithdrawal(models.Model):
    """Вывод денег со счёта дилера в наличные с учётом комиссии банка."""

    dealer = models.ForeignKey(
        Dealer, on_delete=models.CASCADE, verbose_name="Дилер", related_name="account_withdrawals",
    )
    amount = models.DecimalField(
        "Сумма вывода",
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Сумма списания со счёта (может превышать остаток — счёт уйдёт в минус)",
    )
    bank_commission_percent = models.DecimalField(
        "Комиссия банка (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))],
    )
    bank_commission_amount = models.DecimalField(
        "Комиссия банка (сумма)", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    net_cash_amount = models.DecimalField(
        "На наличные (после комиссии)", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    bank_balance_after = models.DecimalField(
        "Остаток на счёте после вывода", max_digits=15, decimal_places=2, null=True, blank=True, editable=False,
    )
    description = models.TextField("Описание", blank=True)
    withdrawal_date = models.DateTimeField("Дата вывода", auto_now_add=True)
    is_processed = models.BooleanField("Обработан", default=False)
    processed_date = models.DateTimeField("Дата обработки", null=True, blank=True)
    expense = models.OneToOneField(
        DealerExpense,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="withdrawal",
        verbose_name="Связанный расход",
        editable=False,
    )

    class Meta:
        verbose_name = "Вывод денег со счёта"
        verbose_name_plural = "Выводы денег со счёта"
        ordering = ['-withdrawal_date']

    def __str__(self):
        return f"{self.dealer.name}: вывод {self.amount} (комиссия {self.bank_commission_amount})"

    def calculate_commission(self):
        return (
            self.amount * self.bank_commission_percent / Decimal('100')
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def calculate_net_cash(self):
        return self.amount - self.calculate_commission()

    def process_withdrawal(self):
        if self.is_processed:
            return False, "Вывод уже обработан"

        commission = self.calculate_commission()
        net_cash = self.calculate_net_cash()

        with transaction.atomic():
            dealer_money, _ = DealerMoney.objects.select_for_update().get_or_create(
                dealer=self.dealer,
                defaults={
                    'cash_amount': Decimal('0.00'),
                    'bank_amount': Decimal('0.00'),
                    'card_amount': Decimal('0.00'),
                    'trading_pool': Decimal('0.00'),
                },
            )

            dealer_money.bank_amount -= self.amount
            dealer_money.cash_amount += net_cash
            dealer_money.save()

            self.bank_commission_amount = commission
            self.net_cash_amount = net_cash
            self.bank_balance_after = dealer_money.bank_amount

            expense_type, _ = ExpenseType.objects.get_or_create(
                name='Вывод от банка',
                defaults={'is_system': True},
            )
            if not expense_type.is_system:
                expense_type.is_system = True
                expense_type.save(update_fields=['is_system'])

            expense = DealerExpense.objects.create(
                dealer=self.dealer,
                expense_type=expense_type,
                category=DealerExpense.ExpenseCategory.OTHER,
                amount=commission if commission > 0 else self.amount,
                source=DealerExpense.ExpenseSource.ACCOUNT,
                description=(
                    f"Комиссия банка {self.bank_commission_percent}% при выводе {self.amount}. "
                    f"На наличные: {net_cash}. {self.description}"
                ),
                is_processed=True,
                processed_date=timezone.now(),
                is_auto_record=True,
                deducted_from_account=Decimal('0.00'),
            )
            self.expense = expense

            self.is_processed = True
            self.processed_date = timezone.now()
            super(AccountWithdrawal, self).save(update_fields=[
                'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
                'expense', 'is_processed', 'processed_date',
            ])

            PaymentLog.objects.create(
                dealer=self.dealer,
                payment_method='bank',
                amount=-self.amount,
                description=f"Вывод со счёта: {self.amount}, комиссия: {commission}, наличные +{net_cash}",
            )
            if net_cash > 0:
                PaymentLog.objects.create(
                    dealer=self.dealer,
                    payment_method='cash',
                    amount=net_cash,
                    description=f"Поступление наличных после вывода со счёта: {net_cash}",
                )

        return True, f"Вывод обработан. На наличные: {net_cash}, остаток на счёте: {self.bank_balance_after}"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        self.full_clean()
        super().save(*args, **kwargs)

        if creating and not self.is_processed:
            success, message = self.process_withdrawal()
            if not success:
                self.delete()
                raise ValidationError(message)


class AccountDeposit(models.Model):
    """Внесение наличных на счёт дилера с учётом комиссии банка."""

    dealer = models.ForeignKey(
        Dealer, on_delete=models.CASCADE, verbose_name="Дилер", related_name="account_deposits",
    )
    cash_amount = models.DecimalField(
        "Сумма наличных",
        max_digits=15,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        help_text="Сумма наличных для внесения на счёт",
    )
    bank_commission_percent = models.DecimalField(
        "Комиссия банка (%)",
        max_digits=5,
        decimal_places=2,
        default=Decimal('0.00'),
        validators=[MinValueValidator(Decimal('0.00')), MaxValueValidator(Decimal('100.00'))],
    )
    bank_commission_amount = models.DecimalField(
        "Комиссия банка (сумма)", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    net_bank_amount = models.DecimalField(
        "На счёт (после комиссии)", max_digits=15, decimal_places=2, default=0, editable=False,
    )
    cash_balance_after = models.DecimalField(
        "Остаток наличных после внесения", max_digits=15, decimal_places=2, null=True, blank=True, editable=False,
    )
    description = models.TextField("Описание", blank=True)
    deposit_date = models.DateTimeField("Дата внесения", auto_now_add=True)
    is_processed = models.BooleanField("Обработан", default=False)
    processed_date = models.DateTimeField("Дата обработки", null=True, blank=True)
    expense = models.OneToOneField(
        DealerExpense,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deposit",
        verbose_name="Связанный расход",
        editable=False,
    )

    class Meta:
        verbose_name = "Внесение наличных на счёт"
        verbose_name_plural = "Внесения наличных на счёт"
        ordering = ['-deposit_date']

    def __str__(self):
        return f"{self.dealer.name}: внесение {self.cash_amount} (комиссия {self.bank_commission_amount})"

    def calculate_commission(self):
        return (
            self.cash_amount * self.bank_commission_percent / Decimal('100')
        ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def calculate_net_bank(self):
        return self.cash_amount - self.calculate_commission()

    def process_deposit(self):
        if self.is_processed:
            return False, "Внесение уже обработано"

        commission = self.calculate_commission()
        net_bank = self.calculate_net_bank()

        with transaction.atomic():
            dealer_money, _ = DealerMoney.objects.select_for_update().get_or_create(
                dealer=self.dealer,
                defaults={
                    'cash_amount': Decimal('0.00'),
                    'bank_amount': Decimal('0.00'),
                    'card_amount': Decimal('0.00'),
                    'trading_pool': Decimal('0.00'),
                },
            )

            # Проверяем достаточно ли наличных
            if dealer_money.cash_amount < self.cash_amount:
                return False, f"Недостаточно наличных. Доступно: {dealer_money.cash_amount}, требуется: {self.cash_amount}"

            dealer_money.cash_amount -= self.cash_amount
            dealer_money.bank_amount += net_bank
            dealer_money.save()

            self.bank_commission_amount = commission
            self.net_bank_amount = net_bank
            self.cash_balance_after = dealer_money.cash_amount

            expense_type, _ = ExpenseType.objects.get_or_create(
                name='Внесение на счёт',
                defaults={'is_system': True},
            )
            if not expense_type.is_system:
                expense_type.is_system = True
                expense_type.save(update_fields=['is_system'])

            expense = DealerExpense.objects.create(
                dealer=self.dealer,
                expense_type=expense_type,
                category=DealerExpense.ExpenseCategory.OTHER,
                amount=commission if commission > 0 else self.cash_amount,
                source=DealerExpense.ExpenseSource.CASH,
                description=(
                    f"Комиссия банка {self.bank_commission_percent}% при внесении {self.cash_amount}. "
                    f"На счёт: {net_bank}. {self.description}"
                ),
                is_processed=True,
                processed_date=timezone.now(),
                is_auto_record=True,
                deducted_from_cash=Decimal('0.00'),
            )
            self.expense = expense

            self.is_processed = True
            self.processed_date = timezone.now()
            super(AccountDeposit, self).save(update_fields=[
                'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
                'expense', 'is_processed', 'processed_date',
            ])

            PaymentLog.objects.create(
                dealer=self.dealer,
                payment_method='cash',
                amount=-self.cash_amount,
                description=f"Внесение наличных на счёт: {self.cash_amount}, комиссия: {commission}, счёт +{net_bank}",
            )
            if net_bank > 0:
                PaymentLog.objects.create(
                    dealer=self.dealer,
                    payment_method='bank',
                    amount=net_bank,
                    description=f"Поступление на счёт после внесения наличных: {net_bank}",
                )

        return True, f"Внесение обработано. На счёт: {net_bank}, остаток наличных: {self.cash_balance_after}"

    def save(self, *args, **kwargs):
        creating = self.pk is None
        self.full_clean()
        super().save(*args, **kwargs)

        if creating and not self.is_processed:
            success, message = self.process_deposit()
            if not success:
                self.delete()
                raise ValidationError(message)


class DealerBalanceReport(models.Model):
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    report_date = models.DateField("Дата расчета", default=timezone.localdate)

    factory_debt_e3 = models.DecimalField("E3 долг дилера к заводу", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    shop_balance_f3 = models.DecimalField("F3 остаток суммы в магазинах", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    warehouse_balance_h3 = models.DecimalField("H3 остаток в складе дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    vehicle_balance_i3 = models.DecimalField("I3 остаток в машинах", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    dealer_cash_j3 = models.DecimalField("J3 наличные деньги дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    dealer_bank_k3 = models.DecimalField("K3 счет дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    dealer_card = models.DecimalField("Карта дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    daily_shopdelivery_m3 = models.DecimalField("M3 сумма со скидкой за день", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)

    salesperson_percentage = models.DecimalField("Процент реализатора", max_digits=5, decimal_places=2, default=Decimal('7.00'), editable=False)
    dealer_percentage = models.DecimalField("Процент дилера", max_digits=5, decimal_places=2, default=Decimal('11.50'), editable=False)
    salesperson_percent_amount_f4 = models.DecimalField("F4 F3 * процент реализатора", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    warehouse_percent_amount_h4 = models.DecimalField("H4 H3 * процент дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    vehicle_percent_amount_i4 = models.DecimalField("I4 I3 * процент дилера", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)

    result_amount = models.DecimalField("Итог плюс/минус", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    previous_result_amount = models.DecimalField("Предыдущий итог", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    difference_from_previous = models.DecimalField("Разница со вчера/предыдущим днем", max_digits=15, decimal_places=2, default=Decimal('0.00'), editable=False)
    calculated_at = models.DateTimeField("Время расчета", auto_now=True)

    class Meta:
        verbose_name = "Плюс/минус дилера"
        verbose_name_plural = "Плюс/минус дилеров"
        ordering = ['-report_date', 'dealer']
        unique_together = ('dealer', 'report_date')

    def __str__(self):
        return f"{self.dealer.name} {self.report_date}: {self.result_amount}"

    @staticmethod
    def money_sum(queryset, field_name):
        return queryset.aggregate(total=Sum(field_name))['total'] or Decimal('0.00')

    @staticmethod
    def round_money(amount):
        return Decimal(amount or 0).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)

    def get_setting(self):
        setting, _ = DealerBalanceSetting.objects.get_or_create(dealer=self.dealer)
        return setting

    def calculate(self):
        setting = self.get_setting()
        self.salesperson_percentage = setting.salesperson_percentage
        self.dealer_percentage = setting.dealer_percentage

        self.factory_debt_e3 = self.money_sum(
            FactoryDebt.objects.filter(dealer=self.dealer),
            'amount_due'
        )

        # F3: сумма долгов магазинов дилеру (последняя запись ShopBalance за каждый магазин)
        f3_total = Decimal('0.00')
        for shop in Shop.objects.filter(dealer=self.dealer):
            latest = ShopBalance.objects.filter(shop=shop).order_by('-balance_date').values('debt_amount').first()
            if latest:
                f3_total += Decimal(str(latest['debt_amount']))
        self.shop_balance_f3 = f3_total

        self.warehouse_balance_h3 = self.money_sum(
            WarehouseProduct.objects.filter(dealer=self.dealer),
            'total_price'
        )
        self.vehicle_balance_i3 = self.money_sum(
            VehicleProduct.objects.filter(dealer=self.dealer),
            'total_price'
        )

        dealer_money, _ = DealerMoney.objects.get_or_create(dealer=self.dealer)
        self.dealer_cash_j3 = dealer_money.cash_amount
        self.dealer_bank_k3 = dealer_money.bank_amount
        self.dealer_card = dealer_money.card_amount

        # Берём daily_shopdelivery_m3 из DealerTradeStatistics (сумма доставки без учёта возвратов)
        try:
            trade_stats = DealerTradeStatistics.objects.get(
                dealer=self.dealer,
                report_date=self.report_date
            )
            self.daily_shopdelivery_m3 = trade_stats.today_delivery_total
        except DealerTradeStatistics.DoesNotExist:
            # Если статистика не найдена, используем старый метод (совместимость)
            import datetime
            tz = timezone.get_current_timezone()
            start_dt = timezone.make_aware(datetime.datetime.combine(self.report_date, datetime.time.min), tz)
            end_dt = timezone.make_aware(datetime.datetime.combine(self.report_date, datetime.time.max), tz)

            self.daily_shopdelivery_m3 = self.money_sum(
                ShopDelivery.objects.filter(
                    salesperson__dealer=self.dealer,
                    sent_at__range=(start_dt, end_dt)
                ),
                'total_price'
            )

        self.salesperson_percent_amount_f4 = self.round_money(
            self.shop_balance_f3 * self.salesperson_percentage / Decimal('100')
        )
        self.warehouse_percent_amount_h4 = self.round_money(
            self.warehouse_balance_h3 * self.dealer_percentage / Decimal('100')
        )
        self.vehicle_percent_amount_i4 = self.round_money(
            self.vehicle_balance_i3 * self.dealer_percentage / Decimal('100')
        )

        self.result_amount = self.round_money(
            self.shop_balance_f3
            - self.salesperson_percent_amount_f4
            + self.warehouse_balance_h3
            - self.warehouse_percent_amount_h4
            + self.vehicle_balance_i3
            - self.vehicle_percent_amount_i4
            + self.dealer_cash_j3
            + self.dealer_bank_k3
            - self.factory_debt_e3
        )

        previous = DealerBalanceReport.objects.filter(
            dealer=self.dealer,
            report_date__lt=self.report_date
        ).exclude(pk=self.pk).order_by('-report_date').first()
        self.previous_result_amount = previous.result_amount if previous else Decimal('0.00')
        self.difference_from_previous = self.round_money(self.result_amount - self.previous_result_amount)

    def save(self, *args, **kwargs):
        self.calculate()
        super().save(*args, **kwargs)


class DealerTradeStatistics(models.Model):
    """Статистика торговли дилеров с учетом возвратов"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    report_date = models.DateField("Дата статистики", default=timezone.localdate)
    
    # Сегодняшняя торговля
    today_delivery_total = models.DecimalField(
        "Сегодня: сумма доставок со скидкой", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    today_return_total = models.DecimalField(
        "Сегодня: сумма возвратов", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    today_trade_total = models.DecimalField(
        "Сегодня: итоговая торговля (доставки - возвраты)", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    
    # Вчерашняя торговля
    yesterday_delivery_total = models.DecimalField(
        "Вчера: сумма доставок со скидкой", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    yesterday_return_total = models.DecimalField(
        "Вчера: сумма возвратов", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    yesterday_trade_total = models.DecimalField(
        "Вчера: итоговая торговля (доставки - возвраты)", 
        max_digits=15, 
        decimal_places=2, 
        default=Decimal('0.00'),
        editable=False
    )
    
    calculated_at = models.DateTimeField("Время расчета", auto_now=True)
    
    class Meta:
        verbose_name = "Статистика торговли дилера"
        verbose_name_plural = "Статистика торговли дилеров"
        ordering = ['-report_date', 'dealer']
        unique_together = ('dealer', 'report_date')
    
    def __str__(self):
        return f"{self.dealer.name} {self.report_date}: сегодня {self.today_trade_total}, вчера {self.yesterday_trade_total}"
    
    @staticmethod
    def money_sum(queryset, field_name):
        return queryset.aggregate(total=Sum(field_name))['total'] or Decimal('0.00')
    
    def calculate_today_statistics(self):
        """Вычисляет статистику за текущий день"""
        import datetime
        tz = timezone.get_current_timezone()
        today = self.report_date
        start_dt = timezone.make_aware(datetime.datetime.combine(today, datetime.time.min), tz)
        end_dt = timezone.make_aware(datetime.datetime.combine(today, datetime.time.max), tz)
        
        # Сумма доставок со скидкой за сегодня
        self.today_delivery_total = self.money_sum(
            ShopDelivery.objects.filter(
                dealer=self.dealer,
                sent_at__range=(start_dt, end_dt)
            ),
            'total_price'
        )
        
        # Сумма возвратов за сегодня
        self.today_return_total = self.money_sum(
            ShopReturn.objects.filter(
                dealer=self.dealer,
                sent_at__range=(start_dt, end_dt)
            ),
            'total_price'
        )
        
        # Итоговая торговля за сегодня (доставки - возвраты)
        self.today_trade_total = self.today_delivery_total - self.today_return_total
    
    def calculate_yesterday_statistics(self):
        """Вычисляет статистику за вчерашний день"""
        import datetime
        tz = timezone.get_current_timezone()
        yesterday = self.report_date - datetime.timedelta(days=1)
        start_dt = timezone.make_aware(datetime.datetime.combine(yesterday, datetime.time.min), tz)
        end_dt = timezone.make_aware(datetime.datetime.combine(yesterday, datetime.time.max), tz)
        
        # Сумма доставок со скидкой за вчера
        self.yesterday_delivery_total = self.money_sum(
            ShopDelivery.objects.filter(
                dealer=self.dealer,
                sent_at__range=(start_dt, end_dt)
            ),
            'total_price'
        )
        
        # Сумма возвратов за вчера
        self.yesterday_return_total = self.money_sum(
            ShopReturn.objects.filter(
                dealer=self.dealer,
                sent_at__range=(start_dt, end_dt)
            ),
            'total_price'
        )
        
        # Итоговая торговля за вчера (доставки - возвраты)
        self.yesterday_trade_total = self.yesterday_delivery_total - self.yesterday_return_total
    
    def calculate(self):
        """Вычисляет всю статистику"""
        self.calculate_today_statistics()
        self.calculate_yesterday_statistics()
    
    def save(self, *args, **kwargs):
        self.calculate()
        super().save(*args, **kwargs)


class ShopBalance(models.Model):
    """Остаток магазина - сколько денег должен магазин дилеру/торговому"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = models.ForeignKey(Salesperson, on_delete=models.CASCADE, verbose_name="Торговый представитель", null=True, blank=True)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="shop_balances", verbose_name="Магазин")
    
    # Остатки по датам
    balance_date = models.DateField("Дата остатка", default=timezone.now)
    
    # Разделяем долг и переплату
    debt_amount = models.DecimalField("Долг магазина", max_digits=15, decimal_places=2, default=0, help_text="Долг магазина")
    credit_amount = models.DecimalField("Переплата", max_digits=15, decimal_places=2, default=0, help_text="Переплата")
    current_balance = models.DecimalField("Текущий остаток", max_digits=15, decimal_places=2, default=0, help_text="Для совместимости: долг - переплата")

    # Статистика за дату
    deliveries_total = models.DecimalField("Доставки за день", max_digits=15, decimal_places=2, default=0)
    returns_total = models.DecimalField("Возвраты за день", max_digits=15, decimal_places=2, default=0)
    payments_total = models.DecimalField("Платежи за день", max_digits=15, decimal_places=2, default=0)
    
    # Дополнительная информация
    description = models.TextField("Описание", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлен", auto_now=True)
    
    class Meta:
        verbose_name = "Остаток магазина"
        verbose_name_plural = "Остатки магазинов"
        ordering = ['-balance_date', 'dealer', 'shop']
        unique_together = ('shop', 'balance_date')
    
    def __str__(self):
        if self.credit_amount > 0:
            return f"{self.shop.name} ({self.dealer.name}) - {self.balance_date}: -{self.credit_amount}"
        elif self.debt_amount > 0:
            return f"{self.shop.name} ({self.dealer.name}) - {self.balance_date}: {self.debt_amount}"
        else:
            return f"{self.shop.name} ({self.dealer.name}) - {self.balance_date}: 0"

    @classmethod
    def refresh_for_shop(cls, shop, dealer=None, salesperson=None, on_date=None):
        """Создать/обновить остаток магазина за день операции и пересчитать суммы.

        on_date — дата/время операции (для записей, пришедших с телефона позже).
        Остатки последующих дней накопительные, поэтому пересчитываем и их.
        """
        import datetime
        if on_date is None:
            day = timezone.localdate()
        elif isinstance(on_date, datetime.datetime):
            day = timezone.localtime(on_date).date() if timezone.is_aware(on_date) else on_date.date()
        else:
            day = on_date
        balance, _ = cls.objects.update_or_create(
            shop=shop,
            balance_date=day,
            defaults={
                'dealer': dealer or shop.dealer,
                'salesperson': salesperson or shop.salesperson,
            }
        )
        balance.save()
        for later in cls.objects.filter(shop=shop, balance_date__gt=day):
            later.save()
        return balance
    
    def calculate_daily_balance(self):
        """Вычисляет остаток за конкретный день"""
        import datetime
        tz = timezone.get_current_timezone()
        date = self.balance_date
        start_dt = timezone.make_aware(datetime.datetime.combine(date, datetime.time.min), tz)
        end_dt = timezone.make_aware(datetime.datetime.combine(date, datetime.time.max), tz)
        
        # Сумма доставок за день
        self.deliveries_total = ShopDelivery.objects.filter(
            shop=self.shop,
            sent_at__range=(start_dt, end_dt)
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')
        
        # Сумма возвратов за день
        self.returns_total = ShopReturn.objects.filter(
            shop=self.shop,
            sent_at__range=(start_dt, end_dt)
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')
        
        # Сумма платежей за день
        self.payments_total = ShopPayment.objects.filter(
            shop=self.shop,
            payment_date__range=(start_dt, end_dt)
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        # Вычисляем накопленные итоги до конца текущего дня
        end_of_day_dt = end_dt
        
        # Начальный долг магазина
        initial_debt = self.shop.initial_debt or Decimal('0.00')
        
        # Все доставки до конца дня
        total_deliveries = ShopDelivery.objects.filter(
            shop=self.shop,
            sent_at__lte=end_of_day_dt
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')
        
        # Все возвраты до конца дня  
        total_returns = ShopReturn.objects.filter(
            shop=self.shop,
            sent_at__lte=end_of_day_dt
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')
        
        # Все платежи до конца дня
        total_payments = ShopPayment.objects.filter(
            shop=self.shop,
            payment_date__lte=end_of_day_dt
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
        
        # Вычисляем чистый долг магазина (сколько должен нам)
        # Долг = начальный долг + доставки - возвраты
        gross_debt = initial_debt + total_deliveries - total_returns
        
        # Если платежи больше долга - возникает переплата
        if total_payments > gross_debt:
            self.debt_amount = Decimal('0.00')  # Магазин ничего не должен
            self.credit_amount = total_payments - gross_debt  # Мы должны магазину эту сумму
        else:
            self.debt_amount = gross_debt - total_payments  # Магазин должен нам
            self.credit_amount = Decimal('0.00')  # Мы ничего не должны магазину
        
        # Для обратной совместимости вычисляем current_balance как разницу
        self.current_balance = self.debt_amount - self.credit_amount
    
    def save(self, *args, **kwargs):
        self.calculate_daily_balance()
        super().save(*args, **kwargs)


class DealerMinus(models.Model):
    """Сколько дилер должен магазинам (минусовые ситуации)"""
    dealer = models.ForeignKey(Dealer, on_delete=models.CASCADE, verbose_name="Дилер")
    salesperson = models.ForeignKey(Salesperson, on_delete=models.CASCADE, verbose_name="Торговый представитель", null=True, blank=True)
    shop = models.ForeignKey(Shop, on_delete=models.CASCADE, related_name="dealer_minuses", verbose_name="Магазин")
    
    # Минус по датам
    minus_date = models.DateField("Дата минуса", default=timezone.now)
    current_minus = models.DecimalField("Текущий минус", max_digits=15, decimal_places=2, default=0)
    
    # Детализация по продуктам (пример: продукт стоил 100, магазин заплатил 150 -> минус 50)
    product = models.ForeignKey(Product, on_delete=models.CASCADE, verbose_name="Продукт", null=True, blank=True)
    product_cost = models.DecimalField("Стоимость продукта", max_digits=10, decimal_places=2, default=0)
    product_paid = models.DecimalField("Заплачено за продукт", max_digits=10, decimal_places=2, default=0)
    minus_amount = models.DecimalField("Сумма минуса", max_digits=10, decimal_places=2, default=0)
    
    # Тип минуса
    REASON_CHOICES = [
        ('overpayment', 'Переплата'),
        ('excess_return', 'Чрезмерный возврат'),
        ('price_difference', 'Разница в цене'),
        ('other', 'Другое')
    ]
    reason = models.CharField("Причина", max_length=20, choices=REASON_CHOICES, default='other')
    
    # Дополнительная информация
    description = models.TextField("Описание", blank=True)
    created_at = models.DateTimeField("Создан", auto_now_add=True)
    updated_at = models.DateTimeField("Обновлен", auto_now=True)
    
    class Meta:
        verbose_name = "Минус дилера перед магазином"
        verbose_name_plural = "Минусы дилеров перед магазинами"
        ordering = ['-minus_date', 'dealer', 'shop']
    
    def __str__(self):
        return f"{self.dealer.name} должен {self.shop.name} {self.current_minus} ({self.minus_date})"
    
    def calculate_minus(self):
        """Вычисляет сумму минуса"""
        if self.product_cost and self.product_paid:
            self.minus_amount = self.product_paid - self.product_cost
            if self.minus_amount < 0:
                self.minus_amount = Decimal('0.00')
        self.current_minus = self.minus_amount
    
    def save(self, *args, **kwargs):
        self.calculate_minus()
        super().save(*args, **kwargs)


class AuditLog(models.Model):
    """Модель для логирования всех изменений в системе"""
    ACTION_CHOICES = [
        ('create', 'Создание'),
        ('update', 'Изменение'),
        ('delete', 'Удаление'),
    ]
    
    # Пользователь, который сделал изменение
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, verbose_name="Пользователь")
    
    # Роль пользователя на момент изменения
    user_role = models.CharField("Роль пользователя", max_length=50, blank=True, null=True)
    
    # Информация об измененном объекте
    model_name = models.CharField("Название модели", max_length=255)
    object_id = models.PositiveIntegerField("ID объекта", null=True, blank=True)
    object_repr = models.CharField("Представление объекта", max_length=255, blank=True)
    
    # Тип действия
    action = models.CharField("Действие", max_length=20, choices=ACTION_CHOICES)
    
    # Измененные поля (старое и новое значение в формате JSON)
    changed_fields = models.JSONField("Измененные поля", default=dict, blank=True)
    
    # Дополнительная информация
    description = models.TextField("Описание", blank=True)
    
    # Время изменения
    timestamp = models.DateTimeField("Время изменения", auto_now_add=True)
    
    # IP адрес пользователя (опционально)
    ip_address = models.GenericIPAddressField("IP адрес", null=True, blank=True)
    
    # Было ли изменение отменено/исправлено админом
    is_corrected = models.BooleanField("Исправлено админом", default=False)
    corrected_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, 
                                     related_name="corrected_audit_logs", verbose_name="Исправлено кем")
    corrected_at = models.DateTimeField("Исправлено когда", null=True, blank=True)
    correction_note = models.TextField("Заметка об исправлении", blank=True)
    
    class Meta:
        verbose_name = "Лог изменений"
        verbose_name_plural = "Логи изменений"
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.get_action_display()} {self.model_name} - {self.user} ({self.timestamp})"
    
    def get_changed_fields_display(self):
        """Отображение измененных полей в читаемом формате"""
        if not self.changed_fields:
            return "Нет изменений"
        
        result = []
        for field, values in self.changed_fields.items():
            if isinstance(values, dict) and 'old' in values and 'new' in values:
                result.append(f"{field}: '{values['old']}' → '{values['new']}'")
            else:
                result.append(f"{field}: {values}")
        
        return ", ".join(result[:3])  # Показываем первые 3 изменения















# ===========================================================================
# Синхронизация «сервер дилера» ↔ центральный сервер
# ===========================================================================

class NodeJournal(models.Model):
    """Сервер дилера: операции, сделанные без связи с центральным сервером.

    kind='api'  — запрос панели React (POST/PUT/PATCH/DELETE), повторяется на центральном
    kind='push' — операция телефона (как /api/sync/push/)
    """
    STATUS_CHOICES = [
        ('pending', 'Ожидает отправки'),
        ('done', 'Отправлено'),
        ('error', 'Повтор отправки'),
        ('rejected', 'Отклонено центральным сервером'),
    ]
    uuid = models.CharField(max_length=64, unique=True)
    kind = models.CharField(max_length=10)
    method = models.CharField(max_length=10, blank=True)
    path = models.CharField(max_length=255, blank=True)
    body = models.JSONField(default=dict, blank=True)
    title = models.CharField("Описание", max_length=255, blank=True)
    model_label = models.CharField(max_length=100, blank=True)
    local_id = models.BigIntegerField(null=True, blank=True)
    username = models.CharField(max_length=150, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending', db_index=True)
    error = models.TextField(blank=True)
    attempts = models.IntegerField(default=0)

    class Meta:
        ordering = ['id']
        verbose_name = "Журнал сервера дилера"
        verbose_name_plural = "Журнал сервера дилера"

    def __str__(self):
        return f"{self.created_at:%d.%m %H:%M} {self.title or self.path} [{self.status}]"


class NodeIdMap(models.Model):
    """Сервер дилера: ID объекта, созданного без связи → ID на центральном сервере."""
    model_label = models.CharField(max_length=100)
    local_id = models.BigIntegerField()
    central_id = models.BigIntegerField(null=True, blank=True)

    class Meta:
        unique_together = ('model_label', 'local_id')


class NodeState(models.Model):
    """Сервер дилера: токены и служебное состояние синхронизации (ключ → значение)."""
    key = models.CharField(max_length=50, unique=True)
    value = models.JSONField(default=dict, blank=True)

    @classmethod
    def get(cls, key, default=None):
        row = cls.objects.filter(key=key).first()
        return row.value if row else default

    @classmethod
    def put(cls, key, value):
        cls.objects.update_or_create(key=key, defaults={'value': value})


class SyncReceipt(models.Model):
    """Центральный сервер: ответ на уже выполненный повтор операции (защита от дублей)."""
    uuid = models.CharField(max_length=64, unique=True)
    status_code = models.IntegerField()
    response = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class DataVersion(models.Model):
    """Счётчик изменений данных. Сервер дилера по нему понимает, что пора обновиться."""
    version = models.BigIntegerField(default=0)

    @classmethod
    def bump(cls):
        updated = cls.objects.filter(pk=1).update(version=models.F('version') + 1)
        if not updated:
            cls.objects.get_or_create(pk=1, defaults={'version': 1})

    @classmethod
    def current(cls):
        row = cls.objects.filter(pk=1).first()
        return row.version if row else 0
