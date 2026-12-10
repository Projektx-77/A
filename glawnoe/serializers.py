from rest_framework import serializers
from decimal import Decimal
from django.contrib.auth.models import User
from .models import (
    Dealer, Salesperson, Driver, Warehouse, Product, Shop, Category,
    WarehouseProduct, VehicleProduct, Vehicle, ShopDelivery,
    ShopReturn, ShopPayment, Security, VehicleReturn, VehicleDelivery,
    ExpenseType, DealerExpense, AccountWithdrawal, AccountDeposit, DealerMoney,
    SalespersonDealerPayment, SalespersonMoney, ShopBalance, Delivery, ReturnDelivery,
    FactoryPayment, FactoryDebt,
    DealerBalanceReport, ShopShelf, ShopFridge, AuditLog,
)


class SecuritySerializer(serializers.ModelSerializer):
    class Meta:
        model = Security
        fields = ['role']


class SecurityInlineSerializer(serializers.ModelSerializer):
    role = serializers.ChoiceField(choices=Security.ROLE_CHOICES)

    class Meta:
        model = Security
        fields = ['role']


class UserSerializer(serializers.ModelSerializer):
    security = SecurityInlineSerializer(required=False)
    role = serializers.CharField(source='security.role', required=False)

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active', 'role', 'security', 'password']
        read_only_fields = ['id']
        extra_kwargs = {'password': {'write_only': True, 'required': False}}

    def create(self, validated_data):
        role_data = validated_data.pop('security', {})
        role = role_data.get('role', 'salesperson')
        password = validated_data.pop('password', None)
        user = User.objects.create_user(**validated_data)
        if password:
            user.set_password(password)
        Security.objects.update_or_create(
            user=user,
            defaults={'role': role}
        )
        user.is_staff = True
        user.save()
        return user

    def update(self, instance, validated_data):
        role_data = validated_data.pop('security', None)
        password = validated_data.pop('password', None)

        for attr in ['username', 'email', 'first_name', 'last_name', 'is_staff', 'is_active']:
            if attr in validated_data:
                setattr(instance, attr, validated_data[attr])

        if password:
            instance.set_password(password)
        instance.save()

        if role_data is not None:
            role = role_data.get('role', instance.security.role if hasattr(instance, 'security') else 'salesperson')
            Security.objects.update_or_create(
                user=instance,
                defaults={'role': role}
            )

        return instance


class DealerSerializer(serializers.ModelSerializer):
    role = serializers.SerializerMethodField()

    class Meta:
        model = Dealer
        fields = ['id', 'name', 'city', 'phone', 'percentage', 'role', 'user']
        read_only_fields = ['user']

    def get_role(self, obj):
        try:
            return obj.user.security.role
        except Exception:
            return 'dealer'


class SalespersonSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = Salesperson
        fields = ['id', 'name', 'phone', 'dealer', 'dealer_name', 'user']
        read_only_fields = ['user']


class DriverSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)

    class Meta:
        model = Driver
        fields = ['id', 'name', 'phone', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name', 'user']
        read_only_fields = ['user']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name']


class WarehouseSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = Warehouse
        fields = ['id', 'location', 'dealer', 'dealer_name']


class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)

    class Meta:
        model = Product
        fields = [
            'id', 'name', 'category', 'category_name', 'coa_code',
            'price_per_unit', 'price_per_kg', 'image',
            'units_in_block', 'weight_per_block_kg',
            'blocks_in_box', 'weight_blocks_in_box',
            'manual_units_per_box', 'manual_weight_per_box',
            'units_per_box', 'weight_per_box',
        ]


class ShopSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)

    class Meta:
        model = Shop
        fields = [
            'id', 'name', 'owner_name', 'phone', 'coa_code', 'location',
            'initial_debt', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name',
            'client_uuid',
        ]
        # Дилеру/торговому дилер подставляется автоматически (ShopViewSet.perform_create)
        extra_kwargs = {'dealer': {'required': False}, 'client_uuid': {'read_only': True}}


class WarehouseProductSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.location', read_only=True)
    category = serializers.CharField(source='product.category.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = WarehouseProduct
        fields = [
            'id', 'product', 'product_name', 'warehouse', 'warehouse_name',
            'dealer', 'dealer_name', 'units_count', 'kg_count',
            'block_count', 'box_count', 'category', 'total_price', 'sent_at',
        ]


class VehicleProductSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    driver_name = serializers.CharField(source='driver.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    category = serializers.CharField(source='product.category.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = VehicleProduct
        fields = [
            'id', 'product', 'product_name', 'driver', 'driver_name',
            'salesperson', 'salesperson_name', 'dealer', 'dealer_name',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'category', 'total_price', 'sent_at',
        ]


class VehicleSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    driver_name = serializers.CharField(source='driver.name', read_only=True)

    class Meta:
        model = Vehicle
        fields = [
            'id', 'license_plate', 'dealer', 'dealer_name',
            'salesperson', 'salesperson_name', 'driver', 'driver_name',
        ]


def _default_qty(attrs):
    for f in ('units_count', 'block_count', 'box_count'):
        if attrs.get(f) is None:
            attrs[f] = 0
    if attrs.get('kg_count') is None:
        attrs['kg_count'] = 0
    if attrs.get('discount_percentage') is None and 'discount_percentage' in attrs:
        attrs['discount_percentage'] = 0
    return attrs


def _validate_product_type(attrs, product):
    """Валидация типа продукта: штучный — нельзя указывать кг, весовой — нельзя указывать штуки."""
    if not product:
        return attrs

    has_unit_price = bool(product.price_per_unit)
    has_kg_price = bool(product.price_per_kg)

    # Продукт только штучный (есть цена за штуку, нет цены за кг)
    if has_unit_price and not has_kg_price:
        kg_count = attrs.get('kg_count') or 0
        if kg_count:
            raise serializers.ValidationError({
                'kg_count': (
                    f'Продукт «{product.name}» является штучным '
                    f'(цена за штуку: {product.price_per_unit}). '
                    f'Нельзя указывать количество в кг. Используйте штуки, блоки или коробки.'
                )
            })

    # Продукт только весовой (есть цена за кг, нет цены за штуку)
    elif has_kg_price and not has_unit_price:
        units_count = attrs.get('units_count') or 0
        if units_count:
            raise serializers.ValidationError({
                'units_count': (
                    f'Продукт «{product.name}» продаётся по весу '
                    f'(цена за кг: {product.price_per_kg}). '
                    f'Нельзя указывать количество в штуках. Используйте кг, блоки или коробки.'
                )
            })

    return attrs


class ShopDeliverySerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    driver_name = serializers.CharField(source='driver.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = ShopDelivery
        fields = [
            'id', 'dealer', 'dealer_name', 'shop', 'shop_name', 'product', 'product_name',
            'salesperson', 'salesperson_name', 'driver', 'driver_name',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'total_price', 'discount_percentage', 'sent_at', 'coa_code', 'category',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'driver': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'discount_percentage': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'coa_code': {'read_only': True},
            'sent_at': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)
            
            # Дополнительная валидация блочных настроек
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

            block_count = attrs.get('block_count') or 0
            box_count = attrs.get('box_count') or 0

            if block_count > 0 and not has_block_settings:
                raise serializers.ValidationError({
                    'block_count': (
                        f'Продукт «{product.name}» не имеет настроек блоков '
                        f'(units_in_block, weight_per_block_kg). '
                        f'Нельзя указывать количество блоков.'
                    )
                })

            if box_count > 0 and not has_box_settings:
                raise serializers.ValidationError({
                    'box_count': (
                        f'Продукт «{product.name}» не имеет настроек коробок '
                        f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                        f'Нельзя указывать количество коробок.'
                    )
                })
        
        return attrs


class DeliverySerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.location', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    dealer_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, allow_null=True)

    class Meta:
        model = Delivery
        fields = [
            'id', 'dealer', 'dealer_name', 'warehouse', 'warehouse_name',
            'category', 'category_name', 'product', 'product_name',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'total_price', 'sent_at', 'dealer_percentage',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'warehouse': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'sent_at': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)
            
            # Дополнительная валидация блочных настроек (как в forms.py)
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

            block_count = attrs.get('block_count') or 0
            box_count = attrs.get('box_count') or 0

            if block_count > 0 and not has_block_settings:
                raise serializers.ValidationError({
                    'block_count': (
                        f'Продукт «{product.name}» не имеет настроек блоков '
                        f'(units_in_block, weight_per_block_kg). '
                        f'Нельзя указывать количество блоков.'
                    )
                })

            if box_count > 0 and not has_box_settings:
                raise serializers.ValidationError({
                    'box_count': (
                        f'Продукт «{product.name}» не имеет настроек коробок '
                        f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                        f'Нельзя указывать количество коробок.'
                    )
                })
        
        return attrs


class ReturnDeliverySerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.location', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    dealer_percentage = serializers.DecimalField(max_digits=5, decimal_places=2, required=False, allow_null=True)
    debt_reduction = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)

    class Meta:
        model = ReturnDelivery
        fields = [
            'id', 'dealer', 'dealer_name', 'warehouse', 'warehouse_name',
            'category', 'category_name', 'product', 'product_name',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'total_price', 'sent_at', 'dealer_percentage', 'debt_reduction',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'warehouse': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'sent_at': {'read_only': True},
            'debt_reduction': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)

            # Дополнительная валидация блочных настроек (как в forms.py)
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

            block_count = attrs.get('block_count') or 0
            box_count = attrs.get('box_count') or 0

            if block_count > 0 and not has_block_settings:
                raise serializers.ValidationError({
                    'block_count': (
                        f'Продукт «{product.name}» не имеет настроек блоков '
                        f'(units_in_block, weight_per_block_kg). '
                        f'Нельзя указывать количество блоков.'
                    )
                })

            if box_count > 0 and not has_box_settings:
                raise serializers.ValidationError({
                    'box_count': (
                        f'Продукт «{product.name}» не имеет настроек коробок '
                        f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                        f'Нельзя указывать количество коробок.'
                    )
                })

        return attrs


class VehicleDeliverySerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.location', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    driver_name = serializers.SerializerMethodField()
    vehicle_name = serializers.SerializerMethodField()
    vehicle_license_plate = serializers.SerializerMethodField()

    def get_driver_name(self, obj):
        return obj.driver.name if obj.driver else ''

    def get_vehicle_name(self, obj):
        return obj.vehicle.license_plate if obj.vehicle else ''

    def get_vehicle_license_plate(self, obj):
        return obj.vehicle.license_plate if obj.vehicle else ''

    class Meta:
        model = VehicleDelivery
        fields = [
            'id', 'dealer', 'dealer_name', 'warehouse', 'warehouse_name',
            'category', 'category_name', 'product', 'product_name',
            'salesperson', 'salesperson_name', 'driver', 'driver_name',
            'vehicle', 'vehicle_name', 'vehicle_license_plate',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'total_price', 'date_sent',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'warehouse': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'driver': {'required': False, 'allow_null': True},
            'vehicle': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'date_sent': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)

        # Если указан vehicle, находим соответствующего driver и salesperson
        vehicle = attrs.get('vehicle')
        if vehicle:
            # Vehicle имеет связь с driver через модель Vehicle
            if not attrs.get('driver') and hasattr(vehicle, 'driver') and vehicle.driver:
                attrs['driver'] = vehicle.driver
            # Vehicle имеет связь с salesperson через модель Vehicle
            if not attrs.get('salesperson') and hasattr(vehicle, 'salesperson') and vehicle.salesperson:
                attrs['salesperson'] = vehicle.salesperson
        
        # Валидация остатков на складе (с распаковкой).
        # Раньше всё сравнивалось в кг, и для штучных товаров (0 кг = 0 кг)
        # проверка остатка фактически не работала.
        warehouse = attrs.get('warehouse')
        product = attrs.get('product')

        if warehouse and product:
            wh_qs = WarehouseProduct.objects.filter(warehouse=warehouse, product=product)
            if warehouse.dealer_id:
                wh_qs = wh_qs.filter(dealer_id=warehouse.dealer_id)
            wh_product = wh_qs.first()
            if not wh_product:
                raise serializers.ValidationError({'product': 'Товар отсутствует на складе.'})

            calc = VehicleDelivery(product=product)
            if calc._is_weight_based_product():
                available = calc._convert_to_kg(
                    kg_count=wh_product.kg_count, block_count=wh_product.block_count,
                    box_count=wh_product.box_count, units_count=wh_product.units_count,
                )
                required = calc._convert_to_kg(
                    kg_count=attrs.get('kg_count') or 0, block_count=attrs.get('block_count') or 0,
                    box_count=attrs.get('box_count') or 0, units_count=attrs.get('units_count') or 0,
                )
                if available < required:
                    raise serializers.ValidationError({
                        'product': f'Недостаточно товара на складе! Всего: {available:.3f} кг, '
                                   f'требуется: {required:.3f} кг, нехватает: {required - available:.3f} кг'
                    })
            else:
                available = calc._convert_to_units(
                    units_count=wh_product.units_count, block_count=wh_product.block_count,
                    box_count=wh_product.box_count,
                )
                required = calc._convert_to_units(
                    units_count=attrs.get('units_count') or 0, block_count=attrs.get('block_count') or 0,
                    box_count=attrs.get('box_count') or 0,
                )
                if available < required:
                    raise serializers.ValidationError({
                        'product': f'Недостаточно товара на складе! Всего: {available} шт, '
                                   f'требуется: {required} шт, нехватает: {required - available} шт'
                    })

        return attrs


class ShopReturnSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    driver_name = serializers.CharField(source='driver.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = ShopReturn
        fields = [
            'id', 'dealer', 'dealer_name', 'shop', 'shop_name', 'product', 'product_name',
            'salesperson', 'salesperson_name', 'driver', 'driver_name',
            'units_count', 'kg_count', 'block_count', 'box_count',
            'total_price', 'discount_percentage', 'sent_at', 'category',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'driver': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'discount_percentage': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'sent_at': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)
            
            # Дополнительная валидация блочных настроек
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

            block_count = attrs.get('block_count') or 0
            box_count = attrs.get('box_count') or 0

            if block_count > 0 and not has_block_settings:
                raise serializers.ValidationError({
                    'block_count': (
                        f'Продукт «{product.name}» не имеет настроек блоков '
                        f'(units_in_block, weight_per_block_kg). '
                        f'Нельзя указывать количество блоков.'
                    )
                })

            if box_count > 0 and not has_box_settings:
                raise serializers.ValidationError({
                    'box_count': (
                        f'Продукт «{product.name}» не имеет настроек коробок '
                        f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                        f'Нельзя указывать количество коробок.'
                    )
                })
        
        return attrs


class ShopPaymentSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = ShopPayment
        fields = [
            'id', 'dealer', 'dealer_name', 'shop', 'shop_name',
            'salesperson', 'salesperson_name', 'amount', 'payment_method',
            'description', 'current_debt', 'shop_code', 'payment_date',
        ]
        read_only_fields = ['current_debt', 'shop_code', 'payment_date']
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'description': {'required': False, 'allow_blank': True},
        }


class VehicleReturnSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    warehouse_name = serializers.CharField(source='warehouse.location', read_only=True)
    driver_name = serializers.CharField(source='driver.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = VehicleReturn
        fields = [
            'id', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name',
            'warehouse', 'warehouse_name',
            'product', 'product_name', 'driver', 'driver_name', 'category',
            'units_count', 'kg_count', 'block_count', 'box_count', 'total_price', 'date_returned',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'driver': {'required': False, 'allow_null': True},
            'category': {'required': False, 'allow_null': True},
            'units_count': {'required': False, 'allow_null': True},
            'kg_count': {'required': False, 'allow_null': True},
            'block_count': {'required': False, 'allow_null': True},
            'box_count': {'required': False, 'allow_null': True},
            'total_price': {'read_only': True},
            'date_returned': {'read_only': True},
        }

    def validate(self, attrs):
        attrs = _default_qty(attrs)
        product = attrs.get('product')
        if product:
            attrs = _validate_product_type(attrs, product)
            
            # Дополнительная валидация блочных настроек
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

            block_count = attrs.get('block_count') or 0
            box_count = attrs.get('box_count') or 0

            if block_count > 0 and not has_block_settings:
                raise serializers.ValidationError({
                    'block_count': (
                        f'Продукт «{product.name}» не имеет настроек блоков '
                        f'(units_in_block, weight_per_block_kg). '
                        f'Нельзя указывать количество блоков.'
                    )
                })

            if box_count > 0 and not has_box_settings:
                raise serializers.ValidationError({
                    'box_count': (
                        f'Продукт «{product.name}» не имеет настроек коробок '
                        f'(manual_units_per_box, manual_weight_per_box, blocks_in_box). '
                        f'Нельзя указывать количество коробок.'
                    )
                })
        
        return attrs


class SalespersonDealerPaymentSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)

    class Meta:
        model = SalespersonDealerPayment
        fields = [
            'id', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name',
            'amount', 'payment_method', 'card_destination', 'description',
            'payment_date', 'is_processed',
        ]
        read_only_fields = ['payment_date', 'is_processed']
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'salesperson': {'required': False, 'allow_null': True},
            'card_destination': {'required': False, 'allow_null': True},
            'description': {'required': False, 'allow_blank': True},
        }


class ShopBalanceSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    shop_code = serializers.CharField(source='shop.coa_code', read_only=True)
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    status_label = serializers.SerializerMethodField()

    class Meta:
        model = ShopBalance
        fields = [
            'id', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name',
            'shop', 'shop_name', 'shop_code', 'balance_date',
            'debt_amount', 'credit_amount', 'current_balance',
            'deliveries_total', 'returns_total', 'payments_total',
            'description', 'status_label', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'id', 'dealer', 'dealer_name', 'salesperson', 'salesperson_name',
            'shop', 'shop_name', 'shop_code', 'balance_date',
            'debt_amount', 'credit_amount', 'current_balance',
            'deliveries_total', 'returns_total', 'payments_total',
            'description', 'status_label', 'created_at', 'updated_at',
        ]

    def get_status_label(self, obj):
        if obj.debt_amount and obj.debt_amount > 0:
            return 'Долг магазина'
        if obj.credit_amount and obj.credit_amount > 0:
            return 'Мы должны магазину'
        return 'Ноль'


class ExpenseTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExpenseType
        fields = ['id', 'name', 'is_system']


class DealerMoneySerializer(serializers.ModelSerializer):
    total_amount = serializers.SerializerMethodField()
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = DealerMoney
        fields = [
            'id', 'dealer', 'dealer_name', 'cash_amount', 'bank_amount', 'card_amount',
            'trading_pool', 'total_amount', 'sent_at',
        ]

    def get_total_amount(self, obj):
        return obj.total_amount()


class DealerExpenseSerializer(serializers.ModelSerializer):
    expense_type_name = serializers.CharField(source='expense_type.name', read_only=True)
    category_display = serializers.CharField(source='get_category_display', read_only=True)
    source_display = serializers.CharField(source='get_source_display', read_only=True)
    deduction_preview = serializers.SerializerMethodField()

    class Meta:
        model = DealerExpense
        fields = [
            'id', 'dealer', 'expense_type', 'expense_type_name', 'category',
            'category_display', 'salesperson', 'amount', 'source', 'source_display',
            'description', 'expense_date', 'is_processed', 'processed_date',
            'is_auto_record', 'deducted_from_trading', 'deducted_from_cash',
            'deducted_from_account', 'deduction_preview',
        ]
        read_only_fields = [
            'expense_date', 'is_processed', 'processed_date', 'is_auto_record',
            'deducted_from_trading', 'deducted_from_cash', 'deducted_from_account',
        ]
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
        }

    def get_deduction_preview(self, obj):
        if obj.pk and obj.is_processed:
            return {
                'from_trading': obj.deducted_from_trading,
                'from_cash': obj.deducted_from_cash,
                'from_account': obj.deducted_from_account,
            }
        return obj.get_deduction_preview()

    def validate(self, attrs):
        dealer = attrs.get('dealer') or getattr(self.instance, 'dealer', None)
        request = self.context.get('request')
        if request and hasattr(request.user, 'dealer'):
            if dealer and dealer.id != request.user.dealer.id:
                raise serializers.ValidationError({'dealer': 'Можно создавать расходы только для своего дилера'})
            if not dealer:
                attrs['dealer'] = request.user.dealer
        return attrs


class AccountWithdrawalSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()
    expense_id = serializers.IntegerField(source='expense.id', read_only=True, allow_null=True)

    class Meta:
        model = AccountWithdrawal
        fields = [
            'id', 'dealer', 'amount', 'bank_commission_percent',
            'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
            'description', 'withdrawal_date', 'is_processed', 'processed_date',
            'expense_id', 'preview',
        ]
        read_only_fields = [
            'dealer', 'bank_commission_amount', 'net_cash_amount', 'bank_balance_after',
            'withdrawal_date', 'is_processed', 'processed_date', 'expense_id',
        ]

    def get_preview(self, obj):
        if not obj.amount:
            return {}
        commission = obj.calculate_commission()
        net = obj.calculate_net_cash()
        try:
            bank = obj.dealer.money.bank_amount
        except DealerMoney.DoesNotExist:
            bank = Decimal('0.00')
        return {
            'commission': str(commission),
            'net_cash': str(net),
            'bank_balance_after': str(bank - obj.amount),
        }

    def validate(self, attrs):
        # Проверка прав доступа - dealer устанавливается автоматически из authenticated user
        request = self.context.get('request')
        if request and hasattr(request.user, 'dealer'):
            # Дилер будет установлен в view, здесь только проверяем что пользователь - дилер
            pass
        return attrs


class AccountDepositSerializer(serializers.ModelSerializer):
    preview = serializers.SerializerMethodField()
    expense_id = serializers.IntegerField(source='expense.id', read_only=True, allow_null=True)

    class Meta:
        model = AccountDeposit
        fields = [
            'id', 'dealer', 'cash_amount', 'bank_commission_percent',
            'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
            'description', 'deposit_date', 'is_processed', 'processed_date',
            'expense_id', 'preview',
        ]
        read_only_fields = [
            'dealer', 'bank_commission_amount', 'net_bank_amount', 'cash_balance_after',
            'deposit_date', 'is_processed', 'processed_date', 'expense_id',
        ]

    def get_preview(self, obj):
        if not obj.cash_amount:
            return {}
        commission = obj.calculate_commission()
        net = obj.calculate_net_bank()
        try:
            cash = obj.dealer.money.cash_amount
        except DealerMoney.DoesNotExist:
            cash = Decimal('0.00')
        return {
            'commission': str(commission),
            'net_bank': str(net),
            'cash_balance_after': str(cash - obj.cash_amount),
        }

    def validate(self, attrs):
        # Проверка прав доступа - dealer устанавливается автоматически из authenticated user
        request = self.context.get('request')
        if request and hasattr(request.user, 'dealer'):
            # Дилер будет установлен в view, здесь только проверяем что пользователь - дилер
            pass
        return attrs


class SalespersonMoneySerializer(serializers.ModelSerializer):
    salesperson_name = serializers.CharField(source='salesperson.name', read_only=True)

    class Meta:
        model = SalespersonMoney
        fields = [
            'id', 'salesperson', 'salesperson_name',
            'cash_amount', 'card_amount', 'bank_amount',
        ]


class FactoryPaymentSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    payment_method_display = serializers.CharField(source='get_payment_method_display', read_only=True)

    class Meta:
        model = FactoryPayment
        fields = [
            'id', 'dealer', 'dealer_name', 'amount', 'payment_method', 'payment_method_display',
            'description', 'payment_date', 'is_processed', 'processed_date',
        ]
        read_only_fields = ['payment_date', 'is_processed', 'processed_date']
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
            'description': {'required': False, 'allow_blank': True},
        }


class FactoryDebtSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)
    delivery_id = serializers.IntegerField(source='delivery.id', read_only=True, allow_null=True)

    class Meta:
        model = FactoryDebt
        fields = [
            'id', 'dealer', 'dealer_name', 'delivery', 'delivery_id',
            'amount_due', 'dealer_total_debt', 'date_created',
        ]
        read_only_fields = ['date_created']


class DealerBalanceReportSerializer(serializers.ModelSerializer):
    dealer_name = serializers.CharField(source='dealer.name', read_only=True)

    class Meta:
        model = DealerBalanceReport
        fields = [
            'id', 'dealer', 'dealer_name', 'report_date',
            'factory_debt_e3', 'shop_balance_f3', 'warehouse_balance_h3',
            'vehicle_balance_i3', 'dealer_cash_j3', 'dealer_bank_k3',
            'dealer_card', 'daily_shopdelivery_m3',
            'salesperson_percentage', 'dealer_percentage',
            'salesperson_percent_amount_f4', 'warehouse_percent_amount_h4',
            'vehicle_percent_amount_i4', 'result_amount',
            'previous_result_amount', 'difference_from_previous',
            'calculated_at',
        ]
        read_only_fields = ['calculated_at']
        extra_kwargs = {
            'dealer': {'required': False, 'allow_null': True},
        }


class ShopShelfSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    dealer_name = serializers.CharField(source='shop.dealer.name', read_only=True)

    class Meta:
        model = ShopShelf
        fields = ['id', 'shop', 'shop_name', 'dealer_name', 'name', 'quantity', 'client_uuid']
        extra_kwargs = {
            'shop': {'required': True},
            'client_uuid': {'read_only': True},
        }


class ShopFridgeSerializer(serializers.ModelSerializer):
    shop_name = serializers.CharField(source='shop.name', read_only=True)
    dealer_name = serializers.CharField(source='shop.dealer.name', read_only=True)

    class Meta:
        model = ShopFridge
        fields = ['id', 'shop', 'shop_name', 'dealer_name', 'quantity', 'description', 'client_uuid']
        extra_kwargs = {
            'shop': {'required': True},
            'description': {'required': False, 'allow_blank': True, 'allow_null': True},
            'client_uuid': {'read_only': True},
        }


class AuditLogSerializer(serializers.ModelSerializer):
    user_username = serializers.CharField(source='user.username', read_only=True, default=None)
    corrected_by_username = serializers.CharField(source='corrected_by.username', read_only=True, default=None)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    changed_fields_display = serializers.SerializerMethodField()
    api_endpoint = serializers.SerializerMethodField()

    # model_name -> frontend/API path for opening the record
    MODEL_ENDPOINT_MAP = {
        'ShopDelivery': '/shop-deliveries/',
        'ShopReturn': '/shop-returns/',
        'ShopPayment': '/shop-payments/',
        'VehicleReturn': '/vehicle-returns/',
        'SalespersonDealerPayment': '/salesperson-dealer-payments/',
        'Delivery': '/deliveries/',
        'FactoryPayment': '/factory-payments/',
        'FactoryDebt': '/factory-debt/',
        'Shop': '/shops/',
        'WarehouseProduct': '/warehouse-products/',
        'VehicleProduct': '/vehicle-products/',
        'DealerMoney': '/dealer-money/',
        'ShopBalance': '/shop-balances/',
        'Dealer': '/dealers/',
        'Salesperson': '/salespeople/',
        'Driver': '/drivers/',
        'Warehouse': '/warehouses/',
        'Vehicle': '/vehicles/',
        'Product': '/products/',
        'Category': '/categories/',
        'DealerBalanceReport': '/dealer-balance-reports/',
        'ShopShelf': '/shop-shelves/',
        'ShopFridge': '/shop-fridges/',
    }

    class Meta:
        model = AuditLog
        fields = [
            'id', 'user', 'user_username', 'user_role',
            'model_name', 'object_id', 'object_repr',
            'action', 'action_display', 'changed_fields', 'changed_fields_display',
            'description', 'timestamp', 'ip_address',
            'is_corrected', 'corrected_by', 'corrected_by_username',
            'corrected_at', 'correction_note', 'api_endpoint',
        ]
        read_only_fields = [
            'user', 'user_role', 'model_name', 'object_id', 'object_repr',
            'action', 'changed_fields', 'description', 'timestamp', 'ip_address',
            'corrected_by', 'corrected_at',
        ]

    def get_changed_fields_display(self, obj):
        return obj.get_changed_fields_display()

    def get_api_endpoint(self, obj):
        return self.MODEL_ENDPOINT_MAP.get(obj.model_name)
