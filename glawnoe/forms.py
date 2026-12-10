from decimal import Decimal
from django import forms
from django.core.exceptions import ValidationError
from django.apps import apps
from django.contrib.auth.models import User

from .models import (
    Product, VehicleDelivery, ShopDelivery, VehicleReturn, Delivery,
    WarehouseProduct, DealerMoney, ShopReturn, ReturnDelivery,
    Dealer, Salesperson, Driver, ShopPayment,
)




class DealerForm(forms.ModelForm):
    class Meta:
        model = Dealer
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Все пользователи
        qs = User.objects.all()
        used_in_other_models = set()

        # Модели, которые могут использовать user
        models_to_check = [Dealer, Salesperson, Driver]
        try:
            from .models import Shop
            models_to_check.append(Shop)
        except ImportError:
            pass

        for mdl in models_to_check:
            if hasattr(mdl, 'user'):
                used_in_other_models.update(
                    mdl.objects.values_list('user_id', flat=True)
                )

        used_in_other_models.discard(None)

        # Если редактируем — оставляем текущего пользователя
        if self.instance and self.instance.pk and self.instance.user_id:
            used_in_other_models.discard(self.instance.user_id)

        self.fields['user'].queryset = qs.exclude(id__in=used_in_other_models)







class SalespersonForm(forms.ModelForm):
    class Meta:
        model = Salesperson
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from .models import Driver, Dealer, Shop

        # Начинаем с ВСЕХ пользователей
        qs = User.objects.all()
        used_in_other_models = set()

        models_to_check = [Salesperson, Driver, Dealer, Shop]

        for mdl in models_to_check:
            if hasattr(mdl, 'user'):
                used_in_other_models.update(
                    mdl.objects.values_list('user_id', flat=True)
                )
            elif hasattr(mdl, 'salesperson'):
                used_in_other_models.update(
                    mdl.objects.values_list('salesperson__user_id', flat=True)
                )

        used_in_other_models.discard(None)

        # Если редактируем — разрешаем выбранного user
        if self.instance and self.instance.pk and self.instance.user_id:
            used_in_other_models.discard(self.instance.user_id)

        qs = qs.exclude(id__in=used_in_other_models)
        self.fields['user'].queryset = qs








class DriverForm(forms.ModelForm):
    class Meta:
        model = Driver
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        from .models import Salesperson, Dealer, Shop  # импортируй нужные модели

        # Начинаем с всех пользователей
        qs = User.objects.all()
        used_in_other_models = set()

        # Список моделей, где поле user или salesperson.user
        models_to_check = [Salesperson, Driver, Dealer, Shop]

        for mdl in models_to_check:
            if hasattr(mdl, 'user'):
                used_in_other_models.update(
                    mdl.objects.values_list('user_id', flat=True)
                )
            elif hasattr(mdl, 'salesperson'):
                used_in_other_models.update(
                    mdl.objects.values_list('salesperson__user_id', flat=True)
                )

        used_in_other_models.discard(None)

        # Если редактируем — оставляем текущего user
        if self.instance and self.instance.pk and self.instance.user_id:
            used_in_other_models.discard(self.instance.user_id)

        qs = qs.exclude(id__in=used_in_other_models)
        self.fields['user'].queryset = qs



















class CalculationFormMixin(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        model_name = self._meta.model.__name__

        if model_name == "Delivery":
            # Для Delivery: скрываем поля с открытыми блоками (если есть)
            for field in ['boxes', 'opened_blocks', 'opened_units_in_block']:
                self.fields.pop(field, None)
        else:
            # Для остальных: скрываем поля доставки (если не нужны)
            for field in ['block_count', 'box_count', 'block_weight_count', 'box_weight_count']:
                self.fields.pop(field, None)

        # Автоматически рассчитываемые поля: только для чтения и не обязательные
        readonly_fields = [
            'units', 'kg', 'total_price',
            'box_price', 'box_price_by_weight',
            'block_price', 'block_price_by_weight',
            'units_per_box', 'weight_per_box',
        ]
        for field in readonly_fields:
            if field in self.fields:
                self.fields[field].widget.attrs['readonly'] = True
                self.fields[field].required = False

        # dealer_percentage — только для чтения (автозаполняется)
        if 'dealer_percentage' in self.fields:
            self.fields['dealer_percentage'].widget.attrs['readonly'] = True
            self.fields['dealer_percentage'].required = False



def validate_block_settings(cleaned_data, product):
    """Валидация: нельзя указывать block_count/box_count если у продукта нет настроек блоков или коробок."""
    if not product:
        return

    has_block_settings = (
        product.units_in_block is not None or
        product.weight_per_block_kg is not None
    )

    has_box_settings = (
        product.manual_units_per_box is not None or
        product.manual_weight_per_box is not None or
        (
            (product.units_in_block is not None or product.weight_per_block_kg is not None) and
            getattr(product, 'blocks_in_box', None) is not None
        ) or
        (getattr(product, 'units_per_box', None) or 0) > 0 or
        (getattr(product, 'weight_per_box', None) or 0) > 0
    )

    block_count = cleaned_data.get('block_count') or 0
    box_count = cleaned_data.get('box_count') or 0

    errors = {}
    if block_count > 0 and not has_block_settings:
        errors['block_count'] = (
            f'Продукт «{product.name}» не имеет настроек блоков '
            f'(units_in_block, weight_per_block_kg). '
            f'Нельзя указывать количество блоков.'
        )

    if box_count > 0 and not has_box_settings:
        errors['box_count'] = (
            f'Продукт «{product.name}» не имеет настроек коробок '
            f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
            f'Нельзя указывать количество коробок.'
        )

    if errors:
        raise ValidationError(errors)


class BaseCalculationForm(forms.ModelForm):
    class Meta:
        fields = '__all__'

    def _validate_block_settings(self, cleaned_data, product):
        validate_block_settings(cleaned_data, product)

    def clean(self):
        cleaned_data = super().clean()
        if hasattr(self.instance, 'calculate_fields'):
            self.instance.calculate_fields()
        return cleaned_data



class ProductForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = Product



class DeliveryForm(CalculationFormMixin):
    class Meta:
        model = Delivery
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        readonly_fields = [
            'price_per_unit', 'price_per_kg',
            'units_in_block', 'weight_per_block_kg', 'blocks_in_box',
            'units_per_box', 'weight_per_box',
            'box_price', 'box_price_by_weight',
            'dealer_percentage',
            'total_price',
        ]
        for field in readonly_fields:
            if field in self.fields:
                self.fields[field].disabled = True

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')

        if not product:
            return cleaned_data

        has_unit_price = bool(product.price_per_unit)
        has_kg_price = bool(product.price_per_kg)

        # Продукт только штучный (есть цена за штуку, нет цены за кг)
        if has_unit_price and not has_kg_price:
            kg_count = cleaned_data.get('kg_count') or 0
            if kg_count:
                raise ValidationError({
                    'kg_count': (
                        f'Продукт «{product.name}» является штучным '
                        f'(цена за штуку: {product.price_per_unit}). '
                        f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                    )
                })

        # Продукт только весовой (есть цена за кг, нет цены за штуку)
        elif has_kg_price and not has_unit_price:
            units_count = cleaned_data.get('units_count') or 0
            if units_count:
                raise ValidationError({
                    'units_count': (
                        f'Продукт «{product.name}» продаётся по весу '
                        f'(цена за кг: {product.price_per_kg}). '
                        f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                    )
                })

        # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков
        validate_block_settings(cleaned_data, product)

        return cleaned_data


   


class WarehouseProductForm(CalculationFormMixin, forms.ModelForm):
    class Meta:
        model = WarehouseProduct
        fields = '__all__'





class VehicleDeliveryForm(forms.ModelForm):
    class Meta:
        model = VehicleDelivery
        fields = "__all__"

    def clean(self):
        cleaned_data = super().clean()
        warehouse = cleaned_data.get("warehouse")
        product = cleaned_data.get("product")

        # Валидация типа продукта
        if product:
            has_unit_price = bool(product.price_per_unit)
            has_kg_price = bool(product.price_per_kg)

            # Продукт только штучный (есть цена за штуку, нет цены за кг)
            if has_unit_price and not has_kg_price:
                kg_count = cleaned_data.get('kg_count') or 0
                if kg_count:
                    raise ValidationError({
                        'kg_count': (
                            f'Продукт «{product.name}» является штучным '
                            f'(цена за штуку: {product.price_per_unit}). '
                            f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                        )
                    })

            # Продукт только весовой (есть цена за кг, нет цены за штуку)
            elif has_kg_price and not has_unit_price:
                units_count = cleaned_data.get('units_count') or 0
                if units_count:
                    raise ValidationError({
                        'units_count': (
                            f'Продукт «{product.name}» продаётся по весу '
                            f'(цена за кг: {product.price_per_kg}). '
                            f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                        )
                    })

            # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Валидация остатков на складе с системой распаковки
        if warehouse and product:
            wh_product = WarehouseProduct.objects.filter(warehouse=warehouse, product=product).first()
            if not wh_product:
                raise ValidationError("Товар отсутствует на складе.")

            # СИСТЕМА РАСПАКОВКИ: конвертируем все в кг для точного расчета
            from glawnoe.models import VehicleDelivery

            # Создаем временный экземпляр для конвертации
            temp_instance = type('TempVehicleDelivery', (), {
                '_convert_to_kg': VehicleDelivery._convert_to_kg,
                'product': product,
                'weight_per_block_kg': product.weight_per_block_kg,
                'blocks_in_box': product.blocks_in_box,
                'weight_blocks_in_box': getattr(product, 'weight_blocks_in_box', None),
                'manual_weight_per_box': getattr(product, 'manual_weight_per_box', None),
                'units_in_block': product.units_in_block,
                'units_per_box': getattr(product, 'units_per_box', None),
            })()

            # Вычисляем общий вес на складе
            warehouse_kg = wh_product.kg_count or Decimal('0.000')
            warehouse_boxes = wh_product.box_count or 0
            warehouse_blocks = wh_product.block_count or 0
            warehouse_units = wh_product.units_count or 0

            warehouse_total_kg = temp_instance._convert_to_kg(
                kg_count=warehouse_kg,
                block_count=warehouse_blocks,
                box_count=warehouse_boxes,
                units_count=warehouse_units
            )

            # Вычисляем вес доставки
            delivery_kg_count = cleaned_data.get('kg_count') or 0
            delivery_units_count = cleaned_data.get('units_count') or 0
            delivery_block_count = cleaned_data.get('block_count') or 0
            delivery_box_count = cleaned_data.get('box_count') or 0

            delivery_total_kg = temp_instance._convert_to_kg(
                kg_count=delivery_kg_count,
                block_count=delivery_block_count,
                box_count=delivery_box_count,
                units_count=delivery_units_count
            )

            # Проверяем достаточно ли товара на складе
            if warehouse_total_kg < delivery_total_kg:
                shortage_kg = delivery_total_kg - warehouse_total_kg
                raise ValidationError(
                    f"Недостаточно товара на складе! "
                    f"Всего: {warehouse_total_kg:.3f} кг, требуется: {delivery_total_kg:.3f} кг, нехватает: {shortage_kg:.3f} кг"
                )

        return cleaned_data


class ShopReturnForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = ShopReturn

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')

        if not product:
            return cleaned_data

        has_unit_price = bool(product.price_per_unit)
        has_kg_price = bool(product.price_per_kg)

        # Продукт только штучный (есть цена за штуку, нет цены за кг)
        if has_unit_price and not has_kg_price:
            kg_count = cleaned_data.get('kg_count') or 0
            if kg_count:
                raise ValidationError({
                    'kg_count': (
                        f'Продукт «{product.name}» является штучным '
                        f'(цена за штуку: {product.price_per_unit}). '
                        f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                    )
                })

        # Продукт только весовой (есть цена за кг, нет цены за штуку)
        elif has_kg_price and not has_unit_price:
            units_count = cleaned_data.get('units_count') or 0
            if units_count:
                raise ValidationError({
                    'units_count': (
                        f'Продукт «{product.name}» продаётся по весу '
                        f'(цена за кг: {product.price_per_kg}). '
                        f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                    )
                })

        # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков
        validate_block_settings(cleaned_data, product)

        return cleaned_data


class ReturnDeliveryForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = ReturnDelivery

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')

        if not product:
            return cleaned_data

        has_unit_price = bool(product.price_per_unit)
        has_kg_price = bool(product.price_per_kg)

        # Продукт только штучный (есть цена за штуку, нет цены за кг)
        if has_unit_price and not has_kg_price:
            kg_count = cleaned_data.get('kg_count') or 0
            if kg_count:
                raise ValidationError({
                    'kg_count': (
                        f'Продукт «{product.name}» является штучным '
                        f'(цена за штуку: {product.price_per_unit}). '
                        f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                    )
                })

        # Продукт только весовой (есть цена за кг, нет цены за штуку)
        elif has_kg_price and not has_unit_price:
            units_count = cleaned_data.get('units_count') or 0
            if units_count:
                raise ValidationError({
                    'units_count': (
                        f'Продукт «{product.name}» продаётся по весу '
                        f'(цена за кг: {product.price_per_kg}). '
                        f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                    )
                })

        # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков
        validate_block_settings(cleaned_data, product)

        return cleaned_data


class ShopDeliveryForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = ShopDelivery

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')

        if not product:
            return cleaned_data

        has_unit_price = bool(product.price_per_unit)
        has_kg_price = bool(product.price_per_kg)

        # Продукт только штучный (есть цена за штуку, нет цены за кг)
        if has_unit_price and not has_kg_price:
            kg_count = cleaned_data.get('kg_count') or 0
            if kg_count:
                raise ValidationError({
                    'kg_count': (
                        f'Продукт «{product.name}» является штучным '
                        f'(цена за штуку: {product.price_per_unit}). '
                        f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                    )
                })

        # Продукт только весовой (есть цена за кг, нет цены за штуку)
        elif has_kg_price and not has_unit_price:
            units_count = cleaned_data.get('units_count') or 0
            if units_count:
                raise ValidationError({
                    'units_count': (
                        f'Продукт «{product.name}» продаётся по весу '
                        f'(цена за кг: {product.price_per_kg}). '
                        f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                    )
                })

        # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Проверяем достаточно ли продукта в машине
        driver = cleaned_data.get('driver')
        if driver and product:
            from glawnoe.models import VehicleProduct

            try:
                vehicle_product = VehicleProduct.objects.get(driver=driver, product=product)

                # Инициализируем None значения
                kg_count = vehicle_product.kg_count or 0
                units_count = vehicle_product.units_count or 0
                block_count = vehicle_product.block_count or 0
                box_count = vehicle_product.box_count or 0

                # Конвертируем все в кг для точного расчета
                # Создаем временный экземпляр с продуктом для конвертации
                temp_instance = type(self.instance)(product=product)
                vehicle_total_kg = temp_instance._convert_to_kg(
                    kg_count=kg_count,
                    block_count=block_count,
                    box_count=box_count,
                    units_count=units_count
                )

                delivery_kg_count = cleaned_data.get('kg_count') or 0
                delivery_units_count = cleaned_data.get('units_count') or 0
                delivery_block_count = cleaned_data.get('block_count') or 0
                delivery_box_count = cleaned_data.get('box_count') or 0

                delivery_total_kg = temp_instance._convert_to_kg(
                    kg_count=delivery_kg_count,
                    block_count=delivery_block_count,
                    box_count=delivery_box_count,
                    units_count=delivery_units_count
                )

                # Проверяем достаточно ли продукта в машине
                if vehicle_total_kg < delivery_total_kg:
                    raise ValidationError(
                        f"Недостаточно продукта в машине! "
                        f"В машине: {vehicle_total_kg:.3f} кг, "
                        f"Требуется: {delivery_total_kg:.3f} кг"
                    )
            except VehicleProduct.DoesNotExist:
                # Если продукта нет в машине, но требуется доставка
                delivery_kg_count = cleaned_data.get('kg_count') or 0
                delivery_units_count = cleaned_data.get('units_count') or 0
                delivery_block_count = cleaned_data.get('block_count') or 0
                delivery_box_count = cleaned_data.get('box_count') or 0

                if any([delivery_kg_count, delivery_units_count, delivery_block_count, delivery_box_count]):
                    # Создаем временный экземпляр с продуктом для конвертации
                    temp_instance = type(self.instance)(product=product)
                    delivery_total_kg = temp_instance._convert_to_kg(
                        kg_count=delivery_kg_count,
                        block_count=delivery_block_count,
                        box_count=delivery_box_count,
                        units_count=delivery_units_count
                    )
                    if delivery_total_kg > 0:
                        raise ValidationError(
                            f"Продукт отсутствует в машине! "
                            f"Требуется: {delivery_total_kg:.3f} кг"
                        )

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков или коробок
        validate_block_settings(cleaned_data, product)

        return cleaned_data


class VehicleReturnForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = VehicleReturn

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get('product')

        if not product:
            return cleaned_data

        has_unit_price = bool(product.price_per_unit)
        has_kg_price = bool(product.price_per_kg)

        # Продукт только штучный (есть цена за штуку, нет цены за кг)
        if has_unit_price and not has_kg_price:
            kg_count = cleaned_data.get('kg_count') or 0
            if kg_count:
                raise ValidationError({
                    'kg_count': (
                        f'Продукт «{product.name}» является штучным '
                        f'(цена за штуку: {product.price_per_unit}). '
                        f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                    )
                })

        # Продукт только весовой (есть цена за кг, нет цены за штуку)
        elif has_kg_price and not has_unit_price:
            units_count = cleaned_data.get('units_count') or 0
            if units_count:
                raise ValidationError({
                    'units_count': (
                        f'Продукт «{product.name}» продаётся по весу '
                        f'(цена за кг: {product.price_per_kg}). '
                        f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                    )
                })

        # Если есть и то, и другое — продукт продаётся и штучно и по кг → разрешаем всё

        # Валидация: нельзя указывать block_count/box_count если нет настроек блоков
        validate_block_settings(cleaned_data, product)

        return cleaned_data


class WarehouseReturnForm(BaseCalculationForm):
    class Meta(BaseCalculationForm.Meta):
        model = None  # временно None
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        if self.Meta.model is None:
            self.Meta.model = apps.get_model('glawnoe', 'WarehouseReturn')
        super().__init__(*args, **kwargs)











# Создаем forms.py


class DealerMoneyForm(forms.ModelForm):
    class Meta:
        model = DealerMoney
        fields = ['cash_amount', 'bank_amount', 'card_amount']
        widgets = {
            'cash_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'bank_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'card_amount': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
        }


class ShopPaymentForm(forms.ModelForm):
    class Meta:
        model = ShopPayment
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        readonly_attrs = {'readonly': 'readonly', 'style': 'background-color: #f8f8f8;'}
        self.fields['current_debt'].widget.attrs.update(readonly_attrs)
        self.fields['shop_code'].widget.attrs.update(readonly_attrs)
        self.fields['current_debt'].required = False
        self.fields['shop_code'].required = False