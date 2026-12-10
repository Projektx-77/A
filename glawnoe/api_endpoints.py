from decimal import Decimal
from rest_framework import viewsets, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework.exceptions import ValidationError
from django.db.models import Q, Sum
from django.utils import timezone
from .models import (
    Dealer, Salesperson, Driver, Warehouse, Product, Shop, Category,
    WarehouseProduct, VehicleProduct, Vehicle, ShopDelivery,
    ShopReturn, ShopPayment, Security, VehicleReturn, VehicleDelivery,
    SalespersonDealerPayment, DealerMoney, ShopBalance, Delivery, ReturnDelivery,
    FactoryPayment, FactoryDebt,
    DealerBalanceReport, ShopShelf, ShopFridge, AuditLog, DealerExpense,
    AccountWithdrawal, AccountDeposit,
)
from .serializers import (
    DealerSerializer, SalespersonSerializer, DriverSerializer,
    WarehouseSerializer, ProductSerializer, ShopSerializer, CategorySerializer,
    WarehouseProductSerializer, VehicleProductSerializer,
    VehicleSerializer, ShopDeliverySerializer, ShopReturnSerializer,
    ShopPaymentSerializer, VehicleReturnSerializer, VehicleDeliverySerializer,
    SalespersonDealerPaymentSerializer, DealerMoneySerializer,
    ShopBalanceSerializer, DeliverySerializer, ReturnDeliverySerializer,
    FactoryPaymentSerializer, FactoryDebtSerializer,
    DealerBalanceReportSerializer, ShopShelfSerializer, ShopFridgeSerializer,
    AuditLogSerializer, UserSerializer, DealerExpenseSerializer,
    AccountWithdrawalSerializer, AccountDepositSerializer,
)
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate


def get_role(user):
    if not user or not user.is_authenticated:
        return None
    if user.is_superuser:
        return 'admin'
    try:
        return Security.objects.get(user=user).role
    except Security.DoesNotExist:
        if user.is_staff:
            return 'admin'
        return None


def get_dealer_for_user(user):
    role = get_role(user)
    if role == 'dealer':
        try:
            return Dealer.objects.get(user=user)
        except Dealer.DoesNotExist:
            return None
    if role == 'salesperson':
        try:
            return Salesperson.objects.get(user=user).dealer
        except Salesperson.DoesNotExist:
            return None
    return None


def get_salesperson_for_user(user):
    try:
        return Salesperson.objects.get(user=user)
    except Salesperson.DoesNotExist:
        return None


def get_driver_for_salesperson(salesperson):
    if not salesperson:
        return None
    return Driver.objects.filter(salesperson=salesperson).first()


def format_django_validation_error(exc):
    if hasattr(exc, 'message_dict'):
        return {k: (v if isinstance(v, list) else [v]) for k, v in exc.message_dict.items()}
    if hasattr(exc, 'messages'):
        return {'detail': list(exc.messages)}
    return {'detail': [str(exc)]}


def apply_common_filters(qs, request, field_map=None):
    """Apply simple query-param filters used by the React frontend.

    field_map: {query_param: django_lookup}
    Special params: search/q handled only if 'search' key is in field_map.
    """
    field_map = field_map or {}
    params = request.query_params

    for param, lookup in field_map.items():
        if param in ('search', 'q'):
            continue
        value = params.get(param)
        if value not in (None, '', 'all'):
            qs = qs.filter(**{lookup: value})

    search = params.get('search') or params.get('q')
    if search and 'search' in field_map:
        qs = qs.filter(**{field_map['search']: search})

    return qs

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')

    user = authenticate(username=username, password=password)

    if user:
        refresh = RefreshToken.for_user(user)
        role = get_role(user) or 'salesperson'

        dealer_id = None
        salesperson_id = None

        if role == 'dealer':
            try:
                dealer = Dealer.objects.get(user=user)
                dealer_id = dealer.id
            except Dealer.DoesNotExist:
                pass
        elif role == 'salesperson':
            try:
                salesperson = Salesperson.objects.get(user=user)
                salesperson_id = salesperson.id
                dealer_id = salesperson.dealer.id
            except Salesperson.DoesNotExist:
                pass
        elif role == 'admin':
            pass

        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': user.id,
                'username': user.username,
                'role': role,
                'dealer_id': dealer_id,
                'salesperson_id': salesperson_id,
            }
        })

    return Response({'error': 'Invalid credentials'}, status=401)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_info(request):
    role = get_role(request.user) or 'salesperson'
    dealer_id = None
    salesperson_id = None
    percentage = None

    if role == 'dealer':
        try:
            dealer = Dealer.objects.get(user=request.user)
            dealer_id = dealer.id
            percentage = dealer.percentage
        except Dealer.DoesNotExist:
            pass
    elif role == 'salesperson':
        try:
            salesperson = Salesperson.objects.get(user=request.user)
            salesperson_id = salesperson.id
            dealer_id = salesperson.dealer.id
            percentage = salesperson.dealer.percentage
        except Salesperson.DoesNotExist:
            pass

    return Response({
        'id': request.user.id,
        'username': request.user.username,
        'role': role,
        'dealer_id': dealer_id,
        'salesperson_id': salesperson_id,
        'percentage': percentage,
    })


class RoleFilteredViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]

    def get_role(self):
        return get_role(self.request.user)

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except DjangoValidationError as e:
            return Response(format_django_validation_error(e), status=status.HTTP_400_BAD_REQUEST)
        except ValidationError:
            raise  # DRF сам вернёт {поле: [сообщения]}
        except Exception as e:
            msg = str(e)
            if 'ValidationError' in type(e).__name__ or 'недостаточно' in msg.lower() or 'отсутствует' in msg.lower():
                return Response({'detail': msg}, status=status.HTTP_400_BAD_REQUEST)
            raise

    def update(self, request, *args, **kwargs):
        try:
            return super().update(request, *args, **kwargs)
        except DjangoValidationError as e:
            return Response(format_django_validation_error(e), status=status.HTTP_400_BAD_REQUEST)

    def _role_extra_for_trade(self, serializer, need_driver=False):
        """Auto-fill dealer / salesperson / driver for non-admin roles."""
        role = self.get_role()
        data = serializer.validated_data
        extra = {}

        if role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            if sp:
                extra['salesperson'] = sp
                extra['dealer'] = sp.dealer
                if need_driver and not data.get('driver'):
                    driver = get_driver_for_salesperson(sp)
                    if driver:
                        extra['driver'] = driver
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                extra['dealer'] = dealer
                if not data.get('salesperson') and data.get('shop') and getattr(data['shop'], 'salesperson', None):
                    extra['salesperson'] = data['shop'].salesperson
                if need_driver and not data.get('driver'):
                    sp = data.get('salesperson') or extra.get('salesperson')
                    driver = get_driver_for_salesperson(sp)
                    if driver:
                        extra['driver'] = driver
        else:
            # admin: still fill missing dealer/salesperson from shop when possible
            shop = data.get('shop')
            if shop:
                if not data.get('dealer') and shop.dealer_id:
                    extra['dealer'] = shop.dealer
                if not data.get('salesperson') and shop.salesperson_id:
                    extra['salesperson'] = shop.salesperson

        # category from product if missing
        product = data.get('product')
        if product and not data.get('category') and getattr(product, 'category_id', None):
            extra['category'] = product.category

        # quantity defaults
        for field in ('units_count', 'block_count', 'box_count'):
            if field in serializer.fields and data.get(field) is None:
                extra[field] = 0
        if 'kg_count' in serializer.fields and data.get('kg_count') is None:
            extra['kg_count'] = 0

        return extra


class WarehouseProductViewSet(RoleFilteredViewSet):
    serializer_class = WarehouseProductSerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = WarehouseProduct.objects.select_related(
            'product', 'warehouse', 'dealer', 'product__category'
        )
        if role == 'admin':
            pass
        elif role in ('dealer', 'salesperson'):
            dealer = get_dealer_for_user(self.request.user)
            if not dealer:
                return qs.none()
            qs = qs.filter(dealer=dealer)
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'product': 'product_id',
            'warehouse': 'warehouse_id',
            'dealer': 'dealer_id',
            'category': 'product__category_id',
            'search': 'product__name__icontains',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })


class VehicleProductViewSet(RoleFilteredViewSet):
    serializer_class = VehicleProductSerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = VehicleProduct.objects.select_related(
            'product', 'driver', 'salesperson', 'dealer', 'product__category'
        )
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if not dealer:
                return qs.none()
            qs = qs.filter(dealer=dealer)
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            if not sp:
                return qs.none()
            qs = qs.filter(Q(salesperson=sp) | Q(dealer=sp.dealer, salesperson__isnull=True))
            driver = get_driver_for_salesperson(sp)
            if driver:
                qs = qs.filter(Q(driver=driver) | Q(salesperson=sp))
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'product': 'product_id',
            'driver': 'driver_id',
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'category': 'product__category_id',
            'search': 'product__name__icontains',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })


class ShopViewSet(RoleFilteredViewSet):
    serializer_class = ShopSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = Shop.objects.select_related('dealer', 'salesperson')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(name__icontains=search) |
                Q(coa_code__icontains=search) |
                Q(phone__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'dealer': 'dealer_id',
            'salesperson': 'salesperson_id',
        })

    def perform_create(self, serializer):
        role = self.get_role()
        extra = {}
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                extra['dealer'] = dealer
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            if sp:
                extra['salesperson'] = sp
                extra['dealer'] = sp.dealer
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Укажите дилера'})
        serializer.save(**extra)


class ShopDeliveryViewSet(RoleFilteredViewSet):
    serializer_class = ShopDeliverySerializer

    def get_queryset(self):
        role = self.get_role()
        qs = ShopDelivery.objects.select_related('shop', 'product', 'salesperson', 'driver', 'dealer')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(shop__name__icontains=search) |
                Q(product__name__icontains=search) |
                Q(coa_code__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'shop': 'shop_id',
            'product': 'product_id',
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'driver': 'driver_id',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=True)
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        if not extra.get('driver') and not serializer.validated_data.get('driver'):
            raise DjangoValidationError({
                'driver': 'Не найден водитель для торгового. Назначьте водителя в админке.'
            })
        serializer.save(**extra)


class VehicleDeliveryViewSet(RoleFilteredViewSet):
    serializer_class = VehicleDeliverySerializer

    def get_queryset(self):
        try:
            role = self.get_role()
            qs = VehicleDelivery.objects.select_related('dealer', 'warehouse', 'product', 'category', 'salesperson', 'driver', 'vehicle')
            if role == 'admin':
                pass
            elif role == 'dealer':
                dealer = get_dealer_for_user(self.request.user)
                qs = qs.filter(dealer=dealer) if dealer else qs.none()
            elif role == 'salesperson':
                sp = get_salesperson_for_user(self.request.user)
                qs = qs.filter(salesperson=sp) if sp else qs.none()
            else:
                return qs.none()
            search = self.request.query_params.get('search') or self.request.query_params.get('q')
            if search:
                qs = qs.filter(
                    Q(product__name__icontains=search) |
                    Q(warehouse__location__icontains=search) |
                    Q(vehicle__license_plate__icontains=search)
                )
            return apply_common_filters(qs, self.request, {
                'warehouse': 'warehouse_id',
                'product': 'product_id',
                'dealer': 'dealer_id',
                'category': 'product__category_id',
                'salesperson': 'salesperson_id',
                'driver': 'driver_id',
                'vehicle': 'vehicle_id',
                'date_from': 'date_sent__date__gte',
                'date_to': 'date_sent__date__lte',
            })
        except Exception as e:
            print(f"Error in get_queryset: {e}")
            import traceback
            traceback.print_exc()
            raise

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=False)
        data = serializer.validated_data
        
        # Если salesperson уже определен в validated_data (из vehicle), не перезаписываем его
        if data.get('salesperson'):
            extra.pop('salesperson', None)
        
        if not extra.get('dealer') and not data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        
        # Проверяем, что salesperson определен
        salesperson = data.get('salesperson') or extra.get('salesperson')
        if not salesperson:
            raise DjangoValidationError({'salesperson': 'Не указан торговый представитель.'})

        # Без водителя товар не попадал в машину (остатки не менялись) —
        # берём водителя торгового, машину — по водителю/торговому.
        driver = data.get('driver') or extra.get('driver')
        if not driver:
            driver = get_driver_for_salesperson(salesperson)
            if not driver:
                raise DjangoValidationError({
                    'driver': 'Не найден водитель для торгового. Назначьте водителя в админке.'
                })
            extra['driver'] = driver
        if not data.get('vehicle'):
            vehicle = (Vehicle.objects.filter(driver=driver).first()
                       or Vehicle.objects.filter(salesperson=salesperson).first())
            if vehicle:
                extra['vehicle'] = vehicle
        
        serializer.save(**extra)


class DeliveryViewSet(RoleFilteredViewSet):
    serializer_class = DeliverySerializer
    http_method_names = ['get', 'head', 'options', 'post']

    def get_queryset(self):
        role = self.get_role()
        qs = Delivery.objects.select_related('dealer', 'warehouse', 'product', 'category')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'warehouse': 'warehouse_id',
            'product': 'product_id',
            'dealer': 'dealer_id',
            'category': 'product__category_id',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })

    def perform_create(self, serializer):
        role = self.get_role()
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
            else:
                raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        else:
            serializer.save()


class ReturnDeliveryViewSet(RoleFilteredViewSet):
    serializer_class = ReturnDeliverySerializer
    http_method_names = ['get', 'head', 'options', 'post']

    def get_queryset(self):
        role = self.get_role()
        qs = ReturnDelivery.objects.select_related('dealer', 'warehouse', 'product', 'category')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'warehouse': 'warehouse_id',
            'product': 'product_id',
            'dealer': 'dealer_id',
            'category': 'product__category_id',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })

    def perform_create(self, serializer):
        role = self.get_role()
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
            else:
                raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        else:
            serializer.save()


class FactoryPaymentViewSet(RoleFilteredViewSet):
    serializer_class = FactoryPaymentSerializer
    http_method_names = ['get', 'head', 'options', 'post']

    def get_queryset(self):
        role = self.get_role()
        qs = FactoryPayment.objects.select_related('dealer')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'dealer': 'dealer_id',
            'payment_method': 'payment_method',
            'date_from': 'payment_date__date__gte',
            'date_to': 'payment_date__date__lte',
        })

    def perform_create(self, serializer):
        role = self.get_role()
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
            else:
                raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        else:
            serializer.save()


class FactoryDebtViewSet(RoleFilteredViewSet):
    serializer_class = FactoryDebtSerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = FactoryDebt.objects.select_related('dealer', 'delivery')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        
        # Фильтрация по дате создания
        date_from = self.request.query_params.get('date_from')
        date_to = self.request.query_params.get('date_to')
        
        if date_from:
            qs = qs.filter(date_created__date__gte=date_from)
        if date_to:
            qs = qs.filter(date_created__date__lte=date_to)
        
        return apply_common_filters(qs, self.request, {
            'dealer': 'dealer_id',
        })


class ShopReturnViewSet(RoleFilteredViewSet):
    serializer_class = ShopReturnSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = ShopReturn.objects.select_related('shop', 'product', 'salesperson', 'driver', 'dealer')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(shop__name__icontains=search) |
                Q(product__name__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'shop': 'shop_id',
            'product': 'product_id',
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'date_from': 'sent_at__date__gte',
            'date_to': 'sent_at__date__lte',
        })

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=True)
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер. Проверьте привязку пользователя.'})
        serializer.save(**extra)


class ShopPaymentViewSet(RoleFilteredViewSet):
    serializer_class = ShopPaymentSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = ShopPayment.objects.select_related('shop', 'salesperson', 'dealer')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(shop__name__icontains=search) |
                Q(shop_code__icontains=search) |
                Q(description__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'shop': 'shop_id',
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'payment_method': 'payment_method',
            'date_from': 'payment_date__date__gte',
            'date_to': 'payment_date__date__lte',
        })

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=False)
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер.'})
        if not extra.get('salesperson') and not serializer.validated_data.get('salesperson'):
            # payment requires salesperson
            shop = serializer.validated_data.get('shop')
            if shop and shop.salesperson_id:
                extra['salesperson'] = shop.salesperson
            else:
                raise DjangoValidationError({'salesperson': 'Не указан торговый представитель.'})
        serializer.save(**extra)


class VehicleReturnViewSet(RoleFilteredViewSet):
    serializer_class = VehicleReturnSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = VehicleReturn.objects.select_related(
            'product', 'warehouse', 'driver', 'salesperson', 'dealer'
        )
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(product__name__icontains=search) |
                Q(warehouse__location__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'product': 'product_id',
            'warehouse': 'warehouse_id',
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'date_from': 'date_returned__gte',
            'date_to': 'date_returned__lte',
        })

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=True)
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер.'})
        if not extra.get('driver') and not serializer.validated_data.get('driver'):
            raise DjangoValidationError({
                'driver': 'Не найден водитель для торгового. Назначьте водителя в админке.'
            })
        if not extra.get('salesperson') and not serializer.validated_data.get('salesperson'):
            raise DjangoValidationError({'salesperson': 'Не указан торговый.'})
        serializer.save(**extra)


class SalespersonDealerPaymentViewSet(RoleFilteredViewSet):
    serializer_class = SalespersonDealerPaymentSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = SalespersonDealerPayment.objects.select_related('dealer', 'salesperson')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'salesperson': 'salesperson_id',
            'dealer': 'dealer_id',
            'payment_method': 'payment_method',
            'date_from': 'payment_date__date__gte',
            'date_to': 'payment_date__date__lte',
        })

    def perform_create(self, serializer):
        extra = self._role_extra_for_trade(serializer, need_driver=False)
        if not extra.get('dealer') and not serializer.validated_data.get('dealer'):
            raise DjangoValidationError({'dealer': 'Не указан дилер.'})
        if not extra.get('salesperson') and not serializer.validated_data.get('salesperson'):
            raise DjangoValidationError({'salesperson': 'Не указан торговый.'})
        serializer.save(**extra)


class ShopBalanceViewSet(RoleFilteredViewSet):
    """Остатки магазинов: долг нам / мы должны им. Только чтение (расчёт в Django)."""
    serializer_class = ShopBalanceSerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = ShopBalance.objects.select_related('shop', 'dealer', 'salesperson')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            qs = qs.filter(salesperson=sp) if sp else qs.none()
        else:
            return qs.none()

        # latest=1 — только последняя запись по каждому магазину
        # При latest=1 игнорируем фильтр по дате, чтобы показывать все магазины с остатками
        if self.request.query_params.get('latest') in ('1', 'true', 'True'):
            from django.db.models import Max
            latest_dates = qs.values('shop_id').annotate(max_date=Max('balance_date'))
            shop_date_pairs = [(x['shop_id'], x['max_date']) for x in latest_dates]
            if not shop_date_pairs:
                return qs.none()
            q = Q()
            for shop_id, max_date in shop_date_pairs:
                q |= Q(shop_id=shop_id, balance_date=max_date)
            qs = qs.filter(q)
        # Фильтрация по дате применяется через apply_common_filters ниже
        # (убираем дублирование фильтрации)

        search = self.request.query_params.get('search') or self.request.query_params.get('q')
        if search:
            qs = qs.filter(
                Q(shop__name__icontains=search) |
                Q(shop__coa_code__icontains=search) |
                Q(dealer__name__icontains=search)
            )
        return apply_common_filters(qs, self.request, {
            'shop': 'shop_id',
            'dealer': 'dealer_id',
            'salesperson': 'salesperson_id',
            'date_from': 'balance_date__gte',
            'date_to': 'balance_date__lte',
        })


class DealerExpenseViewSet(RoleFilteredViewSet):
    serializer_class = DealerExpenseSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = DealerExpense.objects.select_related('dealer', 'expense_type')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'dealer': 'dealer_id',
            'expense_type': 'expense_type_id',
            'source': 'source',
            'date_from': 'expense_date__date__gte',
            'date_to': 'expense_date__date__lte',
            'search': 'description__icontains',
        })

    def perform_create(self, serializer):
        role = self.get_role()
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
            else:
                raise DjangoValidationError({'dealer': 'Не найден дилер для пользователя.'})
        else:
            serializer.save()

    def perform_update(self, serializer):
        role = self.get_role()
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
            else:
                raise DjangoValidationError({'dealer': 'Не найден дилер для пользователя.'})
        else:
            serializer.save()


class DealerMoneyViewSet(RoleFilteredViewSet):
    serializer_class = DealerMoneySerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = DealerMoney.objects.select_related('dealer')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        return qs.none()


class AccountWithdrawalViewSet(RoleFilteredViewSet):
    serializer_class = AccountWithdrawalSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = AccountWithdrawal.objects.select_related('dealer')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        return qs.none()

    def get_serializer_context(self):
        return {'request': self.request}


class AccountDepositViewSet(RoleFilteredViewSet):
    serializer_class = AccountDepositSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = AccountDeposit.objects.select_related('dealer')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        return qs.none()

    def get_serializer_context(self):
        return {'request': self.request}


class UserViewSet(RoleFilteredViewSet):
    """CRUD для пользователей с назначением ролей.

    - admin: видит всех, может создавать/редактировать/удалять пользователей и назначать роли
    - dealer: видит только себя
    - salesperson: видит только себя
    """
    serializer_class = UserSerializer
    http_method_names = ['get', 'head', 'options', 'post', 'patch', 'put', 'delete']

    def get_queryset(self):
        role = get_role(self.request.user)
        if role == 'admin' or self.request.user.is_superuser:
            return User.objects.select_related('security').all()
        # Дилеры и торговые видят только себя
        return User.objects.filter(id=self.request.user.id)

    def get_serializer_context(self):
        return {'request': self.request}

    def perform_create(self, serializer):
        user = serializer.save()
        # Назначаем стандартную роль если не передана
        if not hasattr(user, 'security'):
            Security.objects.create(user=user, role='salesperson')
        user.is_staff = True
        user.save()

    def perform_destroy(self, instance):
        # Админ не может удалить себя
        if instance == self.request.user:
            raise ValidationError({'detail': 'Нельзя удалить самого себя'})
        instance.delete()


class DealerViewSet(RoleFilteredViewSet):
    serializer_class = DealerSerializer

    def get_queryset(self):
        role = self.get_role()
        if role == 'admin':
            return Dealer.objects.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return Dealer.objects.filter(id=dealer.id) if dealer else Dealer.objects.none()
        return Dealer.objects.none()


class DealerBalanceReportViewSet(RoleFilteredViewSet):
    serializer_class = DealerBalanceReportSerializer
    http_method_names = ['get', 'head', 'options']

    def get_queryset(self):
        role = self.get_role()
        qs = DealerBalanceReport.objects.select_related('dealer')
        if role == 'admin':
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            qs = qs.filter(dealer=dealer) if dealer else qs.none()
        else:
            return qs.none()
        return apply_common_filters(qs, self.request, {
            'dealer': 'dealer_id',
            'date_from': 'report_date__gte',
            'date_to': 'report_date__lte',
        })


class SalespersonViewSet(RoleFilteredViewSet):
    serializer_class = SalespersonSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = Salesperson.objects.select_related('dealer')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            return qs.filter(id=sp.id) if sp else qs.none()
        return qs.none()

    def perform_create(self, serializer):
        if self.get_role() == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
                return
        serializer.save()


class DriverViewSet(RoleFilteredViewSet):
    serializer_class = DriverSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = Driver.objects.select_related('dealer', 'salesperson')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            return qs.filter(salesperson=sp) if sp else qs.none()
        return qs.none()

    def perform_create(self, serializer):
        if self.get_role() == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
                return
        serializer.save()


class WarehouseViewSet(RoleFilteredViewSet):
    serializer_class = WarehouseSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = Warehouse.objects.select_related('dealer')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        return qs.none()

    def perform_create(self, serializer):
        if self.get_role() == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                serializer.save(dealer=dealer)
                return
        serializer.save()


class ProductViewSet(RoleFilteredViewSet):
    serializer_class = ProductSerializer

    def get_queryset(self):
        role = self.get_role()
        if role not in ['admin', 'dealer', 'salesperson']:
            return Product.objects.none()
        qs = Product.objects.select_related('category').all()
        return apply_common_filters(qs, self.request, {
            'category': 'category_id',
            'search': 'name__icontains',
        })


class CategoryViewSet(RoleFilteredViewSet):
    serializer_class = CategorySerializer

    def get_queryset(self):
        role = self.get_role()
        if role in ['admin', 'dealer', 'salesperson']:
            return Category.objects.all()
        return Category.objects.none()


class VehicleViewSet(RoleFilteredViewSet):
    serializer_class = VehicleSerializer

    def get_queryset(self):
        role = self.get_role()
        qs = Vehicle.objects.select_related('dealer', 'salesperson', 'driver')
        if role == 'admin':
            return qs.all()
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            return qs.filter(dealer=dealer) if dealer else qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            return qs.filter(salesperson=sp) if sp else qs.none()
        return qs.none()

    def perform_create(self, serializer):
        role = self.get_role()
        extra = {}
        if role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if dealer:
                extra['dealer'] = dealer
        elif role == 'salesperson':
            sp = get_salesperson_for_user(self.request.user)
            if sp:
                extra['salesperson'] = sp
                extra['dealer'] = sp.dealer
        serializer.save(**extra)


from django.db.models import Sum, F, Q
from django.db.models.functions import Coalesce
import datetime
from django.utils.dateparse import parse_date


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def warehouse_balance_by_date(request):
    """Получить остатки склада на конкретную дату (23:59:59)

    Логика:
    - Delivery (поставки от завода) увеличивают остаток
    - ReturnDelivery (возвраты на завод) уменьшают остаток
    - VehicleDelivery (доставки на машины) уменьшают остаток
    - VehicleReturn (возвраты с машины на склад) увеличивают остаток
    """
    role = get_role(request.user)
    if role not in ('admin', 'dealer', 'salesperson'):
        return Response({'error': 'Permission denied'}, status=403)
    
    # Получаем дату из параметров запроса
    date_str = request.query_params.get('date')
    if date_str:
        target_date = parse_date(date_str)
        if not target_date:
            return Response({'error': 'Invalid date format'}, status=400)
    else:
        target_date = timezone.now().date()
    
    # Конец дня (23:59:59.999999)
    tz = timezone.get_current_timezone()
    end_of_day = timezone.make_aware(
        datetime.datetime.combine(target_date, datetime.time(23, 59, 59, 999999)), tz
    )
    
    # Получаем дилера
    dealer = None
    if role == 'dealer':
        dealer = get_dealer_for_user(request.user)
    elif role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        if sp:
            dealer = sp.dealer

    # Фильтр по дилеру
    dealer_filter = {}
    if dealer:
        dealer_filter = {'dealer': dealer}

    # Дополнительные фильтры из параметров запроса
    warehouse_id = request.query_params.get('warehouse')
    product_id = request.query_params.get('product')

    extra_filter = {}
    if warehouse_id and warehouse_id != 'all':
        extra_filter['warehouse_id'] = warehouse_id
    if product_id and product_id != 'all':
        extra_filter['product_id'] = product_id

    # Объединяем фильтры
    combined_filter = {**dealer_filter, **extra_filter}

    # 1. Агрегируем поставки от завода (увеличивают остаток)
    deliveries_agg = Delivery.objects.filter(
        sent_at__lte=end_of_day, **combined_filter
    ).values('product_id', 'warehouse_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 2. Агрегируем возвраты на завод (уменьшают остаток)
    returns_agg = ReturnDelivery.objects.filter(
        sent_at__lte=end_of_day, **combined_filter
    ).values('product_id', 'warehouse_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 3. Агрегируем доставки на машины (уменьшают остаток)
    vehicle_del_agg = VehicleDelivery.objects.filter(
        date_sent__lte=end_of_day, **combined_filter
    ).values('product_id', 'warehouse_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 4. Агрегируем возвраты с машины на склад (увеличивают остаток)
    vehicle_return_agg = VehicleReturn.objects.filter(
        date_returned__lte=target_date, **combined_filter
    ).values('product_id', 'warehouse_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # Собираем остатки в словарь
    from collections import defaultdict
    
    balances = defaultdict(lambda: {
        'units_count': 0,
        'kg_count': Decimal('0.000'),
        'block_count': 0,
        'box_count': 0,
        'total_price': Decimal('0.00'),
    })
    
    # Добавляем поставки
    for d in deliveries_agg:
        key = (d['product_id'], d['warehouse_id'], d['dealer_id'])
        balances[key]['units_count'] += (d['units_count'] or 0)
        balances[key]['kg_count'] += Decimal(str(d['kg_count'] or 0))
        balances[key]['block_count'] += (d['block_count'] or 0)
        balances[key]['box_count'] += (d['box_count'] or 0)
        balances[key]['total_price'] += Decimal(str(d['total_price'] or 0))
    
    # Вычитаем возвраты
    for r in returns_agg:
        key = (r['product_id'], r['warehouse_id'], r['dealer_id'])
        balances[key]['units_count'] -= (r['units_count'] or 0)
        balances[key]['kg_count'] -= Decimal(str(r['kg_count'] or 0))
        balances[key]['block_count'] -= (r['block_count'] or 0)
        balances[key]['box_count'] -= (r['box_count'] or 0)
        balances[key]['total_price'] -= Decimal(str(r['total_price'] or 0))
    
    # Вычитаем доставки на машины
    for vd in vehicle_del_agg:
        key = (vd['product_id'], vd['warehouse_id'], vd['dealer_id'])
        balances[key]['units_count'] -= (vd['units_count'] or 0)
        balances[key]['kg_count'] -= Decimal(str(vd['kg_count'] or 0))
        balances[key]['block_count'] -= (vd['block_count'] or 0)
        balances[key]['box_count'] -= (vd['box_count'] or 0)
        balances[key]['total_price'] -= Decimal(str(vd['total_price'] or 0))

    # Добавляем возвраты с машины на склад
    for vr in vehicle_return_agg:
        key = (vr['product_id'], vr['warehouse_id'], vr['dealer_id'])
        balances[key]['units_count'] += (vr['units_count'] or 0)
        balances[key]['kg_count'] += Decimal(str(vr['kg_count'] or 0))
        balances[key]['block_count'] += (vr['block_count'] or 0)
        balances[key]['box_count'] += (vr['box_count'] or 0)
        balances[key]['total_price'] += Decimal(str(vr['total_price'] or 0))

    # Формируем результат
    result = []
    product_ids = set()
    warehouse_ids = set()
    dealer_ids = set()
    
    for (product_id, warehouse_id, dealer_id), bal in balances.items():
        # Пропускаем нулевые или отрицательные остатки
        if bal['units_count'] <= 0 and bal['kg_count'] <= 0 and bal['block_count'] <= 0 and bal['box_count'] <= 0:
            continue
        product_ids.add(product_id)
        warehouse_ids.add(warehouse_id)
        dealer_ids.add(dealer_id)
    
    # Получаем связанные объекты
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    warehouses = {w.id: w for w in Warehouse.objects.filter(id__in=warehouse_ids)}
    dealers = {d.id: d for d in Dealer.objects.filter(id__in=dealer_ids)}
    
    for (product_id, warehouse_id, dealer_id), bal in balances.items():
        if bal['units_count'] <= 0 and bal['kg_count'] <= 0 and bal['block_count'] <= 0 and bal['box_count'] <= 0:
            continue
        
        product = products.get(product_id)
        warehouse = warehouses.get(warehouse_id)
        dealer_obj = dealers.get(dealer_id)
        
        if not product or not warehouse:
            continue
        
        result.append({
            'id': f"{product_id}_{warehouse_id}_{dealer_id}",
            'product': product_id,
            'product_name': product.name,
            'product_id': product_id,
            'warehouse': warehouse_id,
            'warehouse_name': warehouse.location,
            'dealer': dealer_id,
            'dealer_name': dealer_obj.name if dealer_obj else '',
            'category': product.category.name if product.category else '',
            'units_count': max(0, int(bal['units_count'])),
            'kg_count': float(max(Decimal('0'), bal['kg_count'])),
            'block_count': max(0, int(bal['block_count'])),
            'box_count': max(0, int(bal['box_count'])),
            'total_price': float(max(Decimal('0'), bal['total_price'])),
            'price_per_unit': float(product.price_per_unit or 0),
            'price_per_kg': float(product.price_per_kg or 0),
            'units_in_block': product.units_in_block,
            'weight_per_block_kg': float(product.weight_per_block_kg or 0),
            'blocks_in_box': product.blocks_in_box,
        })
    
    return Response({
        'date': target_date.isoformat(),
        'count': len(result),
        'results': result,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def vehicle_balance_by_date(request):
    """Получить остатки машины на конкретную дату (23:59:59)

    Логика:
    - VehicleDelivery (доставки на машины) увеличивают остаток машины
    - VehicleReturn (возвраты с машины на склад) уменьшают остаток машины
    - ShopDelivery (доставки в магазины) уменьшают остаток машины
    - ShopReturn (возвраты из магазинов) увеличивают остаток машины
    """
    role = get_role(request.user)
    if role not in ('admin', 'dealer', 'salesperson'):
        return Response({'error': 'Permission denied'}, status=403)

    # Получаем дату из параметров запроса
    date_str = request.query_params.get('date')
    if date_str:
        target_date = parse_date(date_str)
        if not target_date:
            return Response({'error': 'Invalid date format'}, status=400)
    else:
        target_date = timezone.now().date()

    # Конец дня (23:59:59.999999)
    tz = timezone.get_current_timezone()
    end_of_day = timezone.make_aware(
        datetime.datetime.combine(target_date, datetime.time(23, 59, 59, 999999)), tz
    )

    # Получаем дилера
    dealer = None
    if role == 'dealer':
        dealer = get_dealer_for_user(request.user)
    elif role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        if sp:
            dealer = sp.dealer

    # Фильтр по дилеру
    dealer_filter = {}
    if dealer:
        dealer_filter = {'dealer': dealer}

    # Дополнительные фильтры из параметров запроса
    salesperson_id = request.query_params.get('salesperson')
    driver_id = request.query_params.get('driver')
    product_id = request.query_params.get('product')

    extra_filter = {}
    if salesperson_id and salesperson_id != 'all':
        extra_filter['salesperson_id'] = salesperson_id
    if driver_id and driver_id != 'all':
        extra_filter['driver_id'] = driver_id
    if product_id and product_id != 'all':
        extra_filter['product_id'] = product_id

    # Объединяем фильтры
    combined_filter = {**dealer_filter, **extra_filter}

    # 1. Агрегируем доставки на машины (увеличивают остаток машины)
    vehicle_del_agg = VehicleDelivery.objects.filter(
        date_sent__lte=end_of_day, **combined_filter
    ).values('product_id', 'driver_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 2. Агрегируем возвраты с машины (уменьшают остаток машины)
    vehicle_return_agg = VehicleReturn.objects.filter(
        date_returned__lte=target_date, **combined_filter
    ).values('product_id', 'driver_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 3. Агрегируем доставки в магазины (уменьшают остаток машины)
    shop_del_agg = ShopDelivery.objects.filter(
        sent_at__lte=end_of_day, **combined_filter
    ).values('product_id', 'driver_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # 4. Агрегируем возвраты из магазинов (увеличивают остаток машины)
    shop_return_agg = ShopReturn.objects.filter(
        sent_at__lte=end_of_day, **combined_filter
    ).values('product_id', 'driver_id', 'dealer_id').annotate(
        units_count=Coalesce(Sum('units_count'), 0),
        kg_count=Coalesce(Sum('kg_count'), Decimal('0.000')),
        block_count=Coalesce(Sum('block_count'), 0),
        box_count=Coalesce(Sum('box_count'), 0),
        total_price=Coalesce(Sum('total_price'), Decimal('0.00')),
    )

    # Собираем остатки в словарь
    from collections import defaultdict

    balances = defaultdict(lambda: {
        'units_count': 0,
        'kg_count': Decimal('0.000'),
        'block_count': 0,
        'box_count': 0,
        'total_price': Decimal('0.00'),
    })

    # Добавляем доставки на машины
    for d in vehicle_del_agg:
        key = (d['product_id'], d['driver_id'], d['dealer_id'])
        balances[key]['units_count'] += (d['units_count'] or 0)
        balances[key]['kg_count'] += Decimal(str(d['kg_count'] or 0))
        balances[key]['block_count'] += (d['block_count'] or 0)
        balances[key]['box_count'] += (d['box_count'] or 0)
        balances[key]['total_price'] += Decimal(str(d['total_price'] or 0))

    # Вычитаем возвраты с машины
    for r in vehicle_return_agg:
        key = (r['product_id'], r['driver_id'], r['dealer_id'])
        balances[key]['units_count'] -= (r['units_count'] or 0)
        balances[key]['kg_count'] -= Decimal(str(r['kg_count'] or 0))
        balances[key]['block_count'] -= (r['block_count'] or 0)
        balances[key]['box_count'] -= (r['box_count'] or 0)
        balances[key]['total_price'] -= Decimal(str(r['total_price'] or 0))

    # Вычитаем доставки в магазины
    for sd in shop_del_agg:
        key = (sd['product_id'], sd['driver_id'], sd['dealer_id'])
        balances[key]['units_count'] -= (sd['units_count'] or 0)
        balances[key]['kg_count'] -= Decimal(str(sd['kg_count'] or 0))
        balances[key]['block_count'] -= (sd['block_count'] or 0)
        balances[key]['box_count'] -= (sd['box_count'] or 0)
        balances[key]['total_price'] -= Decimal(str(sd['total_price'] or 0))

    # Добавляем возвраты из магазинов
    for sr in shop_return_agg:
        key = (sr['product_id'], sr['driver_id'], sr['dealer_id'])
        balances[key]['units_count'] += (sr['units_count'] or 0)
        balances[key]['kg_count'] += Decimal(str(sr['kg_count'] or 0))
        balances[key]['block_count'] += (sr['block_count'] or 0)
        balances[key]['box_count'] += (sr['box_count'] or 0)
        balances[key]['total_price'] += Decimal(str(sr['total_price'] or 0))

    # Формируем результат
    result = []
    product_ids = set()
    driver_ids = set()
    dealer_ids = set()

    for (product_id, driver_id, dealer_id), bal in balances.items():
        if bal['units_count'] <= 0 and bal['kg_count'] <= 0 and bal['block_count'] <= 0 and bal['box_count'] <= 0:
            continue
        product_ids.add(product_id)
        driver_ids.add(driver_id)
        dealer_ids.add(dealer_id)

    # Получаем связанные объекты
    products = {p.id: p for p in Product.objects.filter(id__in=product_ids)}
    drivers = {d.id: d for d in Driver.objects.filter(id__in=driver_ids)}
    dealers = {d.id: d for d in Dealer.objects.filter(id__in=dealer_ids)}

    for (product_id, driver_id, dealer_id), bal in balances.items():
        if bal['units_count'] <= 0 and bal['kg_count'] <= 0 and bal['block_count'] <= 0 and bal['box_count'] <= 0:
            continue

        product = products.get(product_id)
        driver = drivers.get(driver_id)
        dealer_obj = dealers.get(dealer_id)

        if not product or not driver:
            continue

        result.append({
            'id': f"{product_id}_{driver_id}_{dealer_id}",
            'product': product_id,
            'product_name': product.name,
            'product_id': product_id,
            'driver': driver_id,
            'driver_name': driver.name,
            'dealer': dealer_id,
            'dealer_name': dealer_obj.name if dealer_obj else '',
            'category': product.category.name if product.category else '',
            'units_count': max(0, int(bal['units_count'])),
            'kg_count': float(max(Decimal('0'), bal['kg_count'])),
            'block_count': max(0, int(bal['block_count'])),
            'box_count': max(0, int(bal['box_count'])),
            'total_price': float(max(Decimal('0'), bal['total_price'])),
            'price_per_unit': float(product.price_per_unit or 0),
            'price_per_kg': float(product.price_per_kg or 0),
            'units_in_block': product.units_in_block,
            'weight_per_block_kg': float(product.weight_per_block_kg or 0),
            'blocks_in_box': product.blocks_in_box,
        })

    return Response({
        'date': target_date.isoformat(),
        'count': len(result),
        'results': result,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def shop_balance_by_date(request):
    """Получить остатки магазинов на конкретную дату (23:59:59)

    Логика расчета баланса магазина:
    - Начальный долг магазина (initial_debt)
    - Плюс все доставки до конца дня
    - Минус все возвраты до конца дня
    - Минус все платежи до конца дня
    - Баланс = initial_debt + deliveries - returns - payments
    """
    role = get_role(request.user)
    if role not in ('admin', 'dealer', 'salesperson'):
        return Response({'error': 'Permission denied'}, status=403)

    # Получаем дату из параметров запроса
    date_str = request.query_params.get('date')
    if date_str:
        target_date = parse_date(date_str)
        if not target_date:
            return Response({'error': 'Invalid date format'}, status=400)
    else:
        target_date = timezone.now().date()

    # Конец дня (23:59:59.999999)
    tz = timezone.get_current_timezone()
    end_of_day = timezone.make_aware(
        datetime.datetime.combine(target_date, datetime.time(23, 59, 59, 999999)), tz
    )

    # Получаем дилера
    dealer = None
    if role == 'dealer':
        dealer = get_dealer_for_user(request.user)
    elif role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        if sp:
            dealer = sp.dealer

    # Фильтр по дилеру
    dealer_filter = {}
    if dealer:
        dealer_filter = {'dealer': dealer}

    # Дополнительные фильтры из параметров запроса
    salesperson_id = request.query_params.get('salesperson')
    shop_id = request.query_params.get('shop')

    extra_filter = {}
    if salesperson_id and salesperson_id != 'all':
        extra_filter['salesperson_id'] = salesperson_id
    if shop_id and shop_id != 'all':
        extra_filter['shop_id'] = shop_id

    # Получаем все магазины
    shops_qs = Shop.objects.filter(**dealer_filter, **extra_filter)
    shops = {s.id: s for s in shops_qs}

    result = []

    for shop_id, shop in shops.items():
        # Начальный долг магазина
        initial_debt = shop.initial_debt or Decimal('0.00')

        # Все доставки до конца дня
        total_deliveries = ShopDelivery.objects.filter(
            shop=shop,
            sent_at__lte=end_of_day
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        # Все возвраты до конца дня
        total_returns = ShopReturn.objects.filter(
            shop=shop,
            sent_at__lte=end_of_day
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        # Все платежи до конца дня
        total_payments = ShopPayment.objects.filter(
            shop=shop,
            payment_date__lte=end_of_day
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        # Вычисляем баланс
        current_balance = initial_debt + total_deliveries - total_returns - total_payments

        # Статистик за день (доставки, возвраты, платежи за выбранную день)
        day_start = timezone.make_aware(
            datetime.datetime.combine(target_date, datetime.time.min), tz
        )
        day_end = end_of_day

        deliveries_today = ShopDelivery.objects.filter(
            shop=shop,
            sent_at__range=(day_start, day_end)
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        returns_today = ShopReturn.objects.filter(
            shop=shop,
            sent_at__range=(day_start, day_end)
        ).aggregate(total=Sum('total_price'))['total'] or Decimal('0.00')

        payments_today = ShopPayment.objects.filter(
            shop=shop,
            payment_date__range=(day_start, day_end)
        ).aggregate(total=Sum('amount'))['total'] or Decimal('0.00')

        # Определяем долг и переплату
        debt_amount = Decimal('0.00')
        credit_amount = Decimal('0.00')
        if current_balance > 0:
            debt_amount = current_balance
        elif current_balance < 0:
            credit_amount = abs(current_balance)

        result.append({
            'id': f"{shop_id}_{target_date.isoformat()}",
            'shop': shop_id,
            'shop_name': shop.name,
            'dealer': shop.dealer_id,
            'dealer_name': shop.dealer.name if shop.dealer else '',
            'salesperson': shop.salesperson_id,
            'salesperson_name': shop.salesperson.name if shop.salesperson else '',
            'balance_date': target_date.isoformat(),
            'debt_amount': float(debt_amount),
            'credit_amount': float(credit_amount),
            'current_balance': float(current_balance),
            'deliveries_total': float(deliveries_today),
            'returns_total': float(returns_today),
            'payments_total': float(payments_today),
        })

    return Response({
        'date': target_date.isoformat(),
        'count': len(result),
        'results': result,
    })


def get_target_date(request):
    date_str = request.GET.get('date')
    if date_str:
        d = parse_date(date_str)
        if d:
            return d
    return timezone.now().date()


def get_day_range(target_date):
    tz = timezone.get_current_timezone()
    start_dt = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.min), tz)
    end_dt = timezone.make_aware(datetime.datetime.combine(target_date, datetime.time.max), tz)
    return start_dt, end_dt


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def admin_stats(request):
    if get_role(request.user) != 'admin':
        return Response({'error': 'Permission denied'}, status=403)

    target_date = get_target_date(request)
    start_dt, end_dt = get_day_range(target_date)

    deliveries_qs = ShopDelivery.objects.filter(sent_at__range=(start_dt, end_dt))
    returns_qs = ShopReturn.objects.filter(sent_at__range=(start_dt, end_dt))
    payments_qs = ShopPayment.objects.filter(payment_date__range=(start_dt, end_dt))
    vreturns_qs = VehicleReturn.objects.filter(date_returned=target_date)
    dpayments_qs = SalespersonDealerPayment.objects.filter(payment_date__range=(start_dt, end_dt))

    deliveries_sum = float(deliveries_qs.aggregate(s=Sum('total_price'))['s'] or 0)
    returns_sum = float(returns_qs.aggregate(s=Sum('total_price'))['s'] or 0)
    payments_sum = float(payments_qs.aggregate(s=Sum('amount'))['s'] or 0)
    vreturns_sum = float(vreturns_qs.aggregate(s=Sum('total_price'))['s'] or 0)

    activities = []
    for d in deliveries_qs.select_related('shop', 'product', 'salesperson', 'dealer'):
        activities.append({
            'id': f'del-{d.id}',
            'type': 'delivery',
            'type_display': 'Доставка в магазин',
            'title': f"{d.shop.name if d.shop else 'Магазин'} — {d.product.name if d.product else 'Продукт'}",
            'amount': float(d.total_price or 0),
            'user_info': f"Торговый: {d.salesperson.name if d.salesperson else '—'}, Дилер: {d.dealer.name if d.dealer else '—'}",
            'time': d.sent_at.strftime('%H:%M') if d.sent_at else '',
        })
    for r in returns_qs.select_related('shop', 'product', 'salesperson', 'dealer'):
        activities.append({
            'id': f'ret-{r.id}',
            'type': 'return',
            'type_display': 'Возврат от магазина',
            'title': f"{r.shop.name if r.shop else 'Магазин'} — {r.product.name if r.product else 'Продукт'}",
            'amount': float(r.total_price or 0),
            'user_info': f"Торговый: {r.salesperson.name if r.salesperson else '—'}, Дилер: {r.dealer.name if r.dealer else '—'}",
            'time': r.sent_at.strftime('%H:%M') if r.sent_at else '',
        })
    for p in payments_qs.select_related('shop', 'salesperson', 'dealer'):
        method_map = {'cash': 'Наличные', 'card': 'Карта', 'bank': 'Счёт'}
        activities.append({
            'id': f'pay-{p.id}',
            'type': 'payment',
            'type_display': 'Оплата от магазина',
            'title': f"{p.shop.name if p.shop else 'Магазин'} ({method_map.get(p.payment_method, p.payment_method)})",
            'amount': float(p.amount or 0),
            'user_info': f"Торговый: {p.salesperson.name if p.salesperson else '—'}, Дилер: {p.dealer.name if p.dealer else '—'}",
            'time': p.payment_date.strftime('%H:%M') if hasattr(p.payment_date, 'strftime') else str(p.payment_date or ''),
        })
    for vr in vreturns_qs.select_related('warehouse', 'product', 'salesperson', 'dealer'):
        activities.append({
            'id': f'vret-{vr.id}',
            'type': 'vehicle_return',
            'type_display': 'Возврат на склад',
            'title': f"{vr.warehouse.location if vr.warehouse else 'Склад'} — {vr.product.name if vr.product else 'Продукт'}",
            'amount': float(vr.total_price or 0),
            'user_info': f"Торговый: {vr.salesperson.name if vr.salesperson else '—'}, Дилер: {vr.dealer.name if vr.dealer else '—'}",
            'time': str(vr.date_returned or ''),
        })
    for dp in dpayments_qs.select_related('salesperson', 'dealer'):
        activities.append({
            'id': f'dpay-{dp.id}',
            'type': 'dealer_payment',
            'type_display': 'Передача денег дилеру',
            'title': f"От {dp.salesperson.name if dp.salesperson else 'Торгового'} к {dp.dealer.name if dp.dealer else 'Дилеру'}",
            'amount': float(dp.amount or 0),
            'user_info': f"Способ: {dp.payment_method}",
            'time': dp.payment_date.strftime('%H:%M') if hasattr(dp.payment_date, 'strftime') else str(dp.payment_date or ''),
        })

    # Calculate total stock values across all dealers
    total_shop_stock = 0
    total_warehouse_stock = 0
    total_vehicle_stock = 0
    total_cash = 0
    total_bank = 0
    
    for dealer in Dealer.objects.all():
        # Shop stock: initial_debt + deliveries - returns - payments
        total_initial_debt = float(Shop.objects.filter(dealer=dealer).aggregate(s=Sum('initial_debt'))['s'] or 0)
        total_deliveries = float(ShopDelivery.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_returns = float(ShopReturn.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_shop_payments = float(ShopPayment.objects.filter(dealer=dealer).aggregate(s=Sum('amount'))['s'] or 0)
        shop_stock = float(max(Decimal('0.00'), Decimal(str(total_initial_debt + total_deliveries - total_returns - total_shop_payments))))
        total_shop_stock += shop_stock
        
        # Warehouse stock
        warehouse_stock = float(WarehouseProduct.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_warehouse_stock += warehouse_stock
        
        # Vehicle stock
        vehicle_stock = float(VehicleProduct.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_vehicle_stock += vehicle_stock
        
        # Cash and bank
        try:
            money = DealerMoney.objects.get(dealer=dealer)
            total_cash += float(money.cash_amount)
            total_bank += float(money.bank_amount)
        except DealerMoney.DoesNotExist:
            pass

    stats = {
        'selected_date': target_date.strftime('%Y-%m-%d'),
        'total_dealers': Dealer.objects.count(),
        'total_salespeople': Salesperson.objects.count(),
        'total_shops': Shop.objects.count(),
        'total_warehouses': Warehouse.objects.count(),
        'total_vehicles': Vehicle.objects.count(),
        'total_products': Product.objects.count(),
        'total_deliveries': ShopDelivery.objects.count(),
        'total_payments': ShopPayment.objects.count(),
        'today_deliveries_count': deliveries_qs.count(),
        'today_deliveries_sum': deliveries_sum,
        'today_returns_count': returns_qs.count(),
        'today_returns_sum': returns_sum,
        'today_payments_count': payments_qs.count(),
        'today_payments_sum': payments_sum,
        'today_vehicle_returns_count': vreturns_qs.count(),
        'today_vehicle_returns_sum': vreturns_sum,
        'total_shop_stock': total_shop_stock,
        'total_warehouse_stock': total_warehouse_stock,
        'total_vehicle_stock': total_vehicle_stock,
        'total_cash': total_cash,
        'total_bank': total_bank,
        'activities': activities,
    }
    return Response(stats)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dealer_stats(request):
    role = get_role(request.user)
    if role not in ['admin', 'dealer']:
        return Response({'error': 'Permission denied'}, status=403)

    target_date = get_target_date(request)
    start_dt, end_dt = get_day_range(target_date)

    if role == 'dealer':
        dealer = get_dealer_for_user(request.user)
        if not dealer:
            return Response({'error': 'Dealer not found'}, status=404)
        dealers = [dealer]
    else:
        dealers = list(Dealer.objects.all())

    stats = []
    for dealer in dealers:
        money = None
        try:
            money = dealer.money
        except Exception:
            pass

        deliveries_qs = ShopDelivery.objects.filter(dealer=dealer, sent_at__range=(start_dt, end_dt))
        returns_qs = ShopReturn.objects.filter(dealer=dealer, sent_at__range=(start_dt, end_dt))
        payments_qs = ShopPayment.objects.filter(dealer=dealer, payment_date__range=(start_dt, end_dt))
        vreturns_qs = VehicleReturn.objects.filter(dealer=dealer, date_returned=target_date)
        dpayments_qs = SalespersonDealerPayment.objects.filter(dealer=dealer, payment_date__range=(start_dt, end_dt))

        deliveries_sum = float(deliveries_qs.aggregate(s=Sum('total_price'))['s'] or 0)
        returns_sum = float(returns_qs.aggregate(s=Sum('total_price'))['s'] or 0)
        payments_sum = float(payments_qs.aggregate(s=Sum('amount'))['s'] or 0)
        vreturns_sum = float(vreturns_qs.aggregate(s=Sum('total_price'))['s'] or 0)

        activities = []
        for d in deliveries_qs.select_related('shop', 'product', 'salesperson'):
            activities.append({
                'id': f'del-{d.id}',
                'type': 'delivery',
                'type_display': 'Доставка в магазин',
                'title': f"{d.shop.name if d.shop else 'Магазин'} — {d.product.name if d.product else 'Продукт'}",
                'amount': float(d.total_price or 0),
                'user_info': f"Торговый: {d.salesperson.name if d.salesperson else '—'}",
                'time': d.sent_at.strftime('%H:%M') if d.sent_at else '',
            })
        for r in returns_qs.select_related('shop', 'product', 'salesperson'):
            activities.append({
                'id': f'ret-{r.id}',
                'type': 'return',
                'type_display': 'Возврат от магазина',
                'title': f"{r.shop.name if r.shop else 'Магазин'} — {r.product.name if r.product else 'Продукт'}",
                'amount': float(r.total_price or 0),
                'user_info': f"Торговый: {r.salesperson.name if r.salesperson else '—'}",
                'time': r.sent_at.strftime('%H:%M') if r.sent_at else '',
            })
        for p in payments_qs.select_related('shop', 'salesperson'):
            method_map = {'cash': 'Наличные', 'card': 'Карта', 'bank': 'Счёт'}
            activities.append({
                'id': f'pay-{p.id}',
                'type': 'payment',
                'type_display': 'Оплата от магазина',
                'title': f"{p.shop.name if p.shop else 'Магазин'} ({method_map.get(p.payment_method, p.payment_method)})",
                'amount': float(p.amount or 0),
                'user_info': f"Торговый: {p.salesperson.name if p.salesperson else '—'}",
                'time': p.payment_date.strftime('%H:%M') if hasattr(p.payment_date, 'strftime') else str(p.payment_date or ''),
            })
        for vr in vreturns_qs.select_related('warehouse', 'product', 'salesperson'):
            activities.append({
                'id': f'vret-{vr.id}',
                'type': 'vehicle_return',
                'type_display': 'Возврат на склад',
                'title': f"{vr.warehouse.location if vr.warehouse else 'Склад'} — {vr.product.name if vr.product else 'Продукт'}",
                'amount': float(vr.total_price or 0),
                'user_info': f"Торговый: {vr.salesperson.name if vr.salesperson else '—'}",
                'time': str(vr.date_returned or ''),
            })
        for dp in dpayments_qs.select_related('salesperson'):
            activities.append({
                'id': f'dpay-{dp.id}',
                'type': 'dealer_payment',
                'type_display': 'Передача денег от торгового',
                'title': f"От {dp.salesperson.name if dp.salesperson else 'Торгового'}",
                'amount': float(dp.amount or 0),
                'user_info': f"Способ: {dp.payment_method}",
                'time': dp.payment_date.strftime('%H:%M') if hasattr(dp.payment_date, 'strftime') else str(dp.payment_date or ''),
            })

        # Calculate stock totals - correct formula: initial_debt + deliveries - returns - payments
        total_initial_debt = float(Shop.objects.filter(dealer=dealer).aggregate(s=Sum('initial_debt'))['s'] or 0)
        total_deliveries = float(ShopDelivery.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_returns = float(ShopReturn.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        total_shop_payments = float(ShopPayment.objects.filter(dealer=dealer).aggregate(s=Sum('amount'))['s'] or 0)

        shop_stock_total = float(max(Decimal('0.00'), Decimal(str(total_initial_debt + total_deliveries - total_returns - total_shop_payments))))

        vehicle_stock_total = float(VehicleProduct.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)
        
        warehouse_stock_total = float(WarehouseProduct.objects.filter(dealer=dealer).aggregate(s=Sum('total_price'))['s'] or 0)

        stats.append({
            'id': dealer.id,
            'name': dealer.name,
            'selected_date': target_date.strftime('%Y-%m-%d'),
            'salespeople_count': Salesperson.objects.filter(dealer=dealer).count(),
            'shops_count': Shop.objects.filter(dealer=dealer).count(),
            'warehouses_count': Warehouse.objects.filter(dealer=dealer).count(),
            'vehicles_count': Vehicle.objects.filter(dealer=dealer).count(),
            'cash_amount': float(money.cash_amount) if money else 0,
            'bank_amount': float(money.bank_amount) if money else 0,
            'card_amount': float(money.card_amount) if money else 0,
            'total_money': float(money.total_amount()) if money else 0,
            'shop_stock_total': shop_stock_total,
            'vehicle_stock_total': vehicle_stock_total,
            'warehouse_stock_total': warehouse_stock_total,
            'today_deliveries_count': deliveries_qs.count(),
            'today_deliveries_sum': deliveries_sum,
            'today_returns_count': returns_qs.count(),
            'today_returns_sum': returns_sum,
            'today_payments_count': payments_qs.count(),
            'today_payments_sum': payments_sum,
            'today_vehicle_returns_count': vreturns_qs.count(),
            'today_vehicle_returns_sum': vreturns_sum,
            'activities': activities,
        })
    return Response(stats)


class ShopShelfViewSet(viewsets.ModelViewSet):
    serializer_class = ShopShelfSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role = get_role(user)
        qs = ShopShelf.objects.select_related('shop', 'shop__dealer').all()

        shop_id = self.request.query_params.get('shop')
        if shop_id:
            qs = qs.filter(shop=shop_id)

        if role == 'admin':
            return qs
        elif role == 'dealer':
            dealer = get_dealer_for_user(user)
            if dealer:
                return qs.filter(shop__dealer=dealer)
            return qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(user)
            if sp:
                return qs.filter(shop__salesperson=sp)
            return qs.none()
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        role = get_role(user)
        shop = serializer.validated_data.get('shop')
        if role == 'salesperson':
            sp = get_salesperson_for_user(user)
            if sp and shop and shop.salesperson != sp:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Можно добавлять полки только к своим магазинам')
        elif role == 'dealer':
            dealer = get_dealer_for_user(user)
            if dealer and shop and shop.dealer != dealer:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Можно добавлять полки только к магазинам своего дилера')
        serializer.save()

    def perform_update(self, serializer):
        self.perform_create(serializer)


class ShopFridgeViewSet(viewsets.ModelViewSet):
    serializer_class = ShopFridgeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        role = get_role(user)
        qs = ShopFridge.objects.select_related('shop', 'shop__dealer').all()

        shop_id = self.request.query_params.get('shop')
        if shop_id:
            qs = qs.filter(shop=shop_id)

        if role == 'admin':
            return qs
        elif role == 'dealer':
            dealer = get_dealer_for_user(user)
            if dealer:
                return qs.filter(shop__dealer=dealer)
            return qs.none()
        elif role == 'salesperson':
            sp = get_salesperson_for_user(user)
            if sp:
                return qs.filter(shop__salesperson=sp)
            return qs.none()
        return qs.none()

    def perform_create(self, serializer):
        user = self.request.user
        role = get_role(user)
        shop = serializer.validated_data.get('shop')
        if role == 'salesperson':
            sp = get_salesperson_for_user(user)
            if sp and shop and shop.salesperson != sp:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Можно добавлять холодильники только к своим магазинам')
        elif role == 'dealer':
            dealer = get_dealer_for_user(user)
            if dealer and shop and shop.dealer != dealer:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied('Можно добавлять холодильники только к магазинам своего дилера')
        serializer.save()

    def perform_update(self, serializer):
        self.perform_create(serializer)


# Карта model_name -> Django model для исправления записей админом/дилером
EDITABLE_MODELS = {
    'ShopDelivery': ShopDelivery,
    'ShopReturn': ShopReturn,
    'ShopPayment': ShopPayment,
    'VehicleReturn': VehicleReturn,
    'SalespersonDealerPayment': SalespersonDealerPayment,
    'Delivery': Delivery,
    'FactoryPayment': FactoryPayment,
    'FactoryDebt': FactoryDebt,
    'Shop': Shop,
    'WarehouseProduct': WarehouseProduct,
    'VehicleProduct': VehicleProduct,
    'DealerMoney': DealerMoney,
    'ShopBalance': ShopBalance,
    'Dealer': Dealer,
    'Salesperson': Salesperson,
    'Driver': Driver,
    'Warehouse': Warehouse,
    'Vehicle': Vehicle,
    'Product': Product,
    'Category': Category,
    'ShopShelf': ShopShelf,
    'ShopFridge': ShopFridge,
}

# Поля, которые дилер может править (не всё подряд)
DEALER_EDITABLE_MODELS = {
    'ShopDelivery', 'ShopReturn', 'ShopPayment', 'VehicleReturn',
    'SalespersonDealerPayment', 'Shop', 'ShopShelf', 'ShopFridge',
    'Delivery', 'FactoryPayment',
}


class AuditLogViewSet(viewsets.ModelViewSet):
    """Журнал изменений: кто что изменил + отметки об исправлении.

    - admin: видит всё, может править любые связанные объекты
    - dealer: видит свои и торговых, может править ключевые операции
    - salesperson: только чтение своих логов
    """
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'head', 'options', 'patch', 'post']

    def get_queryset(self):
        role = get_role(self.request.user)
        qs = AuditLog.objects.select_related('user', 'corrected_by').all()

        if role == 'admin' or self.request.user.is_superuser:
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if not dealer:
                return qs.none()
            user_ids = [self.request.user.id]
            sp_ids = list(
                Salesperson.objects.filter(dealer=dealer).values_list('user_id', flat=True)
            )
            user_ids.extend([uid for uid in sp_ids if uid])
            driver_ids = list(
                Driver.objects.filter(dealer=dealer).values_list('user_id', flat=True)
            )
            user_ids.extend([uid for uid in driver_ids if uid])
            qs = qs.filter(user_id__in=user_ids)
        elif role == 'salesperson':
            qs = qs.filter(user=self.request.user)
        else:
            return qs.none()

        params = self.request.query_params
        if params.get('action'):
            qs = qs.filter(action=params['action'])
        if params.get('model_name'):
            qs = qs.filter(model_name=params['model_name'])
        if params.get('user_role'):
            qs = qs.filter(user_role=params['user_role'])
        if params.get('is_corrected') in ('true', '1', 'false', '0'):
            qs = qs.filter(is_corrected=params['is_corrected'] in ('true', '1'))
        if params.get('user'):
            qs = qs.filter(user_id=params['user'])
        if params.get('object_id'):
            qs = qs.filter(object_id=params['object_id'])
        if params.get('date_from'):
            qs = qs.filter(timestamp__date__gte=params['date_from'])
        if params.get('date_to'):
            qs = qs.filter(timestamp__date__lte=params['date_to'])
        search = params.get('search') or params.get('q')
        if search:
            qs = qs.filter(
                Q(user__username__icontains=search) |
                Q(model_name__icontains=search) |
                Q(object_repr__icontains=search) |
                Q(description__icontains=search)
            )
        return qs

    def create(self, request, *args, **kwargs):
        return Response({'detail': 'Логи создаются автоматически'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        """Админ/дилер может отметить лог как исправленный."""
        role = get_role(request.user)
        if role not in ('admin', 'dealer') and not request.user.is_superuser:
            return Response({'detail': 'Нет прав'}, status=status.HTTP_403_FORBIDDEN)

        instance = self.get_object()
        note = request.data.get('correction_note', instance.correction_note)
        is_corrected = request.data.get('is_corrected', True)
        if isinstance(is_corrected, str):
            is_corrected = is_corrected.lower() in ('true', '1', 'yes')

        instance.is_corrected = bool(is_corrected)
        instance.correction_note = note or ''
        if instance.is_corrected:
            instance.corrected_by = request.user
            instance.corrected_at = timezone.now()
        else:
            instance.corrected_by = None
            instance.corrected_at = None
        instance.save(update_fields=[
            'is_corrected', 'correction_note', 'corrected_by', 'corrected_at'
        ])
        return Response(AuditLogSerializer(instance).data)

    @api_view  # placeholder to avoid import issues — real actions below via decorator on methods
    def _noop(self):
        pass


from rest_framework.decorators import action as drf_action


# Re-bind decorator properly — rewrite AuditLogViewSet actions cleanly
class AuditLogViewSet(viewsets.ModelViewSet):
    """Журнал изменений: кто что изменил + исправление записей."""
    serializer_class = AuditLogSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'head', 'options', 'patch', 'post']

    def get_queryset(self):
        role = get_role(self.request.user)
        qs = AuditLog.objects.select_related('user', 'corrected_by').all()

        if role == 'admin' or self.request.user.is_superuser:
            pass
        elif role == 'dealer':
            dealer = get_dealer_for_user(self.request.user)
            if not dealer:
                return qs.none()
            user_ids = [self.request.user.id]
            sp_ids = list(
                Salesperson.objects.filter(dealer=dealer).values_list('user_id', flat=True)
            )
            user_ids.extend([uid for uid in sp_ids if uid])
            driver_ids = list(
                Driver.objects.filter(dealer=dealer).values_list('user_id', flat=True)
            )
            user_ids.extend([uid for uid in driver_ids if uid])
            qs = qs.filter(user_id__in=user_ids)
        elif role == 'salesperson':
            qs = qs.filter(user=self.request.user)
        else:
            return qs.none()

        params = self.request.query_params
        if params.get('action'):
            qs = qs.filter(action=params['action'])
        if params.get('model_name'):
            qs = qs.filter(model_name=params['model_name'])
        if params.get('user_role'):
            qs = qs.filter(user_role=params['user_role'])
        if params.get('is_corrected') in ('true', '1', 'false', '0'):
            qs = qs.filter(is_corrected=params['is_corrected'] in ('true', '1'))
        if params.get('user'):
            qs = qs.filter(user_id=params['user'])
        if params.get('object_id'):
            qs = qs.filter(object_id=params['object_id'])
        if params.get('date_from'):
            qs = qs.filter(timestamp__date__gte=params['date_from'])
        if params.get('date_to'):
            qs = qs.filter(timestamp__date__lte=params['date_to'])
        search = params.get('search') or params.get('q')
        if search:
            qs = qs.filter(
                Q(user__username__icontains=search) |
                Q(model_name__icontains=search) |
                Q(object_repr__icontains=search) |
                Q(description__icontains=search)
            )
        return qs

    def create(self, request, *args, **kwargs):
        return Response({'detail': 'Логи создаются автоматически'}, status=status.HTTP_405_METHOD_NOT_ALLOWED)

    def partial_update(self, request, *args, **kwargs):
        role = get_role(request.user)
        if role not in ('admin', 'dealer') and not request.user.is_superuser:
            return Response({'detail': 'Нет прав'}, status=status.HTTP_403_FORBIDDEN)

        instance = self.get_object()
        note = request.data.get('correction_note', instance.correction_note)
        is_corrected = request.data.get('is_corrected', True)
        if isinstance(is_corrected, str):
            is_corrected = is_corrected.lower() in ('true', '1', 'yes')

        instance.is_corrected = bool(is_corrected)
        instance.correction_note = note or ''
        if instance.is_corrected:
            instance.corrected_by = request.user
            instance.corrected_at = timezone.now()
        else:
            instance.corrected_by = None
            instance.corrected_at = None
        instance.save(update_fields=[
            'is_corrected', 'correction_note', 'corrected_by', 'corrected_at'
        ])
        return Response(AuditLogSerializer(instance).data)

    @drf_action(detail=False, methods=['get'])
    def models(self, request):
        """Список моделей, доступных для просмотра/исправления."""
        role = get_role(request.user)
        labels = {
            'ShopDelivery': 'Доставки в магазины',
            'ShopReturn': 'Возвраты от магазинов',
            'ShopPayment': 'Оплаты магазинов',
            'VehicleReturn': 'Возврат на склад',
            'SalespersonDealerPayment': 'Передачи от торговых',
            'Delivery': 'Получение с завода',
            'FactoryPayment': 'Оплата заводу',
            'FactoryDebt': 'Долг заводу',
            'Shop': 'Магазины',
            'WarehouseProduct': 'Остатки склада',
            'VehicleProduct': 'Остатки машины',
            'DealerMoney': 'Деньги дилеров',
            'ShopBalance': 'Остатки магазинов',
            'Dealer': 'Дилеры',
            'Salesperson': 'Торговые',
            'Driver': 'Водители',
            'Warehouse': 'Склады',
            'Vehicle': 'Машины',
            'Product': 'Продукты',
            'Category': 'Категории',
            'ShopShelf': 'Полки магазинов',
            'ShopFridge': 'Холодильники',
        }
        if role == 'admin' or request.user.is_superuser:
            names = list(EDITABLE_MODELS.keys())
        elif role == 'dealer':
            names = list(DEALER_EDITABLE_MODELS)
        else:
            names = []
        return Response([
            {
                'model_name': n,
                'label': labels.get(n, n),
                'endpoint': AuditLogSerializer.MODEL_ENDPOINT_MAP.get(n),
            }
            for n in names
            if AuditLogSerializer.MODEL_ENDPOINT_MAP.get(n)
        ])

    @drf_action(detail=True, methods=['post'])
    def correct(self, request, pk=None):
        """Исправить связанный объект и отметить лог как исправленный.

        Body:
          fields: {field: new_value, ...}  — поля объекта для обновления
          correction_note: str
        """
        role = get_role(request.user)
        if role not in ('admin', 'dealer') and not request.user.is_superuser:
            return Response({'detail': 'Нет прав'}, status=status.HTTP_403_FORBIDDEN)

        log = self.get_object()
        model_cls = EDITABLE_MODELS.get(log.model_name)
        if not model_cls:
            return Response(
                {'detail': f'Модель {log.model_name} нельзя исправить через API'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if role == 'dealer' and log.model_name not in DEALER_EDITABLE_MODELS:
            return Response({'detail': 'Дилер не может править эту модель'}, status=status.HTTP_403_FORBIDDEN)

        if not log.object_id:
            return Response({'detail': 'Нет ID объекта (возможно, запись удалена)'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            obj = model_cls.objects.get(pk=log.object_id)
        except model_cls.DoesNotExist:
            return Response({'detail': 'Объект не найден (удалён?)'}, status=status.HTTP_404_NOT_FOUND)

        # Дилер: только свои объекты
        if role == 'dealer':
            dealer = get_dealer_for_user(request.user)
            if dealer and hasattr(obj, 'dealer_id') and obj.dealer_id and obj.dealer_id != dealer.id:
                return Response({'detail': 'Это не ваш объект'}, status=status.HTTP_403_FORBIDDEN)
            if dealer and hasattr(obj, 'shop') and getattr(obj, 'shop', None):
                if obj.shop.dealer_id != dealer.id:
                    return Response({'detail': 'Это не ваш объект'}, status=status.HTTP_403_FORBIDDEN)

        fields = request.data.get('fields') or {}
        if not isinstance(fields, dict) or not fields:
            return Response({'detail': 'Передайте fields: {поле: значение}'}, status=status.HTTP_400_BAD_REQUEST)

        # Не даём менять служебные / чужие ключи
        blocked = {'id', 'pk', 'created_at', 'updated_at'}
        applied = {}
        errors = {}
        for key, value in fields.items():
            if key in blocked or key.startswith('_'):
                continue
            if not hasattr(obj, key):
                errors[key] = 'Поле не существует'
                continue
            # FK: принимать id
            field = model_cls._meta.get_field(key) if key in [f.name for f in model_cls._meta.get_fields()] else None
            try:
                if field is not None and getattr(field, 'is_relation', False) and not getattr(field, 'many_to_many', False):
                    if value in (None, '', 'null'):
                        setattr(obj, key, None)
                    else:
                        setattr(obj, f'{key}_id', int(value))
                else:
                    setattr(obj, key, value)
                applied[key] = value
            except Exception as e:
                errors[key] = str(e)

        if errors and not applied:
            return Response({'detail': 'Не удалось применить поля', 'errors': errors}, status=status.HTTP_400_BAD_REQUEST)

        try:
            obj.save()
        except DjangoValidationError as e:
            return Response(format_django_validation_error(e), status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        note = request.data.get('correction_note') or f"Исправлено поля: {', '.join(applied.keys())}"
        log.is_corrected = True
        log.corrected_by = request.user
        log.corrected_at = timezone.now()
        log.correction_note = note
        log.save(update_fields=['is_corrected', 'corrected_by', 'corrected_at', 'correction_note'])

        return Response({
            'ok': True,
            'applied': applied,
            'errors': errors or None,
            'audit_log': AuditLogSerializer(log).data,
        })

    @drf_action(detail=True, methods=['get'])
    def object_data(self, request, pk=None):
        """Текущие данные связанного объекта (для формы исправления)."""
        log = self.get_object()
        model_cls = EDITABLE_MODELS.get(log.model_name)
        if not model_cls or not log.object_id:
            return Response({'detail': 'Объект недоступен'}, status=status.HTTP_404_NOT_FOUND)
        try:
            obj = model_cls.objects.get(pk=log.object_id)
        except model_cls.DoesNotExist:
            return Response({'detail': 'Объект удалён'}, status=status.HTTP_404_NOT_FOUND)

        role = get_role(request.user)
        if role == 'dealer':
            dealer = get_dealer_for_user(request.user)
            if dealer and hasattr(obj, 'dealer_id') and obj.dealer_id and obj.dealer_id != dealer.id:
                return Response({'detail': 'Нет доступа'}, status=status.HTTP_403_FORBIDDEN)

        data = {}
        for f in model_cls._meta.fields:
            name = f.name
            if getattr(f, 'is_relation', False) and f.many_to_one:
                data[name] = getattr(obj, f'{name}_id', None)
            else:
                val = getattr(obj, name, None)
                if hasattr(val, 'isoformat'):
                    val = val.isoformat()
                elif isinstance(val, Decimal):
                    val = str(val)
                data[name] = val
        data['__str__'] = str(obj)
        data['__model__'] = log.model_name
        data['__endpoint__'] = AuditLogSerializer.MODEL_ENDPOINT_MAP.get(log.model_name)
        return Response(data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def salesperson_stats(request):
    role = get_role(request.user)
    if role not in ['admin', 'dealer', 'salesperson']:
        return Response({'error': 'Permission denied'}, status=403)

    target_date = get_target_date(request)
    start_dt, end_dt = get_day_range(target_date)

    if role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        if not sp:
            return Response({'error': 'Salesperson not found'}, status=404)
        salespeople = [sp]
    elif role == 'dealer':
        dealer = get_dealer_for_user(request.user)
        if not dealer:
            return Response({'error': 'Dealer not found'}, status=404)
        salespeople = list(Salesperson.objects.filter(dealer=dealer))
    else:
        salespeople = list(Salesperson.objects.select_related('dealer').all())

    stats = []
    for sp in salespeople:
        col_cash = float(ShopPayment.objects.filter(salesperson=sp, payment_method='cash').aggregate(s=Sum('amount'))['s'] or 0)
        col_bank = float(ShopPayment.objects.filter(salesperson=sp).exclude(payment_method='cash').aggregate(s=Sum('amount'))['s'] or 0)
        paid_cash = float(SalespersonDealerPayment.objects.filter(salesperson=sp, payment_method='cash').aggregate(s=Sum('amount'))['s'] or 0)
        paid_bank = float(SalespersonDealerPayment.objects.filter(salesperson=sp).exclude(payment_method='cash').aggregate(s=Sum('amount'))['s'] or 0)

        cash_on_hand = col_cash - paid_cash

        deliveries_qs = ShopDelivery.objects.filter(salesperson=sp, sent_at__range=(start_dt, end_dt))
        returns_qs = ShopReturn.objects.filter(salesperson=sp, sent_at__range=(start_dt, end_dt))
        payments_qs = ShopPayment.objects.filter(salesperson=sp, payment_date__range=(start_dt, end_dt))
        vreturns_qs = VehicleReturn.objects.filter(salesperson=sp, date_returned=target_date)
        dpayments_qs = SalespersonDealerPayment.objects.filter(salesperson=sp, payment_date__range=(start_dt, end_dt))

        deliveries_sum = float(deliveries_qs.aggregate(s=Sum('total_price'))['s'] or 0)
        returns_sum = float(returns_qs.aggregate(s=Sum('total_price'))['s'] or 0)
        payments_sum = float(payments_qs.aggregate(s=Sum('amount'))['s'] or 0)
        vreturns_sum = float(vreturns_qs.aggregate(s=Sum('total_price'))['s'] or 0)
        dpayments_sum = float(dpayments_qs.aggregate(s=Sum('amount'))['s'] or 0)

        activities = []
        for d in deliveries_qs.select_related('shop', 'product'):
            activities.append({
                'id': f'del-{d.id}',
                'type': 'delivery',
                'type_display': 'Доставка в магазин',
                'title': f"{d.shop.name if d.shop else 'Магазин'} — {d.product.name if d.product else 'Продукт'}",
                'amount': float(d.total_price or 0),
                'user_info': f"Шт: {d.units_count or 0}, Кг: {d.kg_count or 0}",
                'time': d.sent_at.strftime('%H:%M') if d.sent_at else '',
            })
        for r in returns_qs.select_related('shop', 'product'):
            activities.append({
                'id': f'ret-{r.id}',
                'type': 'return',
                'type_display': 'Возврат от магазина',
                'title': f"{r.shop.name if r.shop else 'Магазин'} — {r.product.name if r.product else 'Продукт'}",
                'amount': float(r.total_price or 0),
                'user_info': f"Шт: {r.units_count or 0}, Кг: {r.kg_count or 0}",
                'time': r.sent_at.strftime('%H:%M') if r.sent_at else '',
            })
        for p in payments_qs.select_related('shop'):
            method_map = {'cash': 'Наличные', 'card': 'Карта', 'bank': 'Счёт'}
            activities.append({
                'id': f'pay-{p.id}',
                'type': 'payment',
                'type_display': 'Оплата от магазина',
                'title': f"{p.shop.name if p.shop else 'Магазин'} ({method_map.get(p.payment_method, p.payment_method)})",
                'amount': float(p.amount or 0),
                'user_info': p.description or 'Оплата магазина',
                'time': p.payment_date.strftime('%H:%M') if hasattr(p.payment_date, 'strftime') else str(p.payment_date or ''),
            })
        for vr in vreturns_qs.select_related('warehouse', 'product'):
            activities.append({
                'id': f'vret-{vr.id}',
                'type': 'vehicle_return',
                'type_display': 'Возврат на склад',
                'title': f"{vr.warehouse.location if vr.warehouse else 'Склад'} — {vr.product.name if vr.product else 'Продукт'}",
                'amount': float(vr.total_price or 0),
                'user_info': f"Шт: {vr.units_count or 0}, Кг: {vr.kg_count or 0}",
                'time': str(vr.date_returned or ''),
            })
        for dp in dpayments_qs.select_related('dealer'):
            activities.append({
                'id': f'dpay-{dp.id}',
                'type': 'dealer_payment',
                'type_display': 'Передача денег дилеру',
                'title': f"Дилеру {dp.dealer.name if dp.dealer else ''}",
                'amount': float(dp.amount or 0),
                'user_info': f"Способ: {dp.payment_method}",
                'time': dp.payment_date.strftime('%H:%M') if hasattr(dp.payment_date, 'strftime') else str(dp.payment_date or ''),
            })

        # Сумма долгов всех магазинов торгового
        shops_debt_sum = float(ShopBalance.objects.filter(salesperson=sp).aggregate(s=Sum('debt_amount'))['s'] or 0)
        
        # Общая стоимость товаров в машинах торгового
        vehicle_stock_sum = float(VehicleProduct.objects.filter(salesperson=sp).aggregate(s=Sum('total_price'))['s'] or 0)
        
        stats.append({
            'id': sp.id,
            'name': sp.name,
            'dealer_name': sp.dealer.name if sp.dealer else '',
            'selected_date': target_date.strftime('%Y-%m-%d'),
            'shops_count': Shop.objects.filter(salesperson=sp).count(),
            'shops_debt_sum': shops_debt_sum,
            'warehouse_stock': WarehouseProduct.objects.filter(dealer=sp.dealer).count(),
            'vehicle_stock': VehicleProduct.objects.filter(salesperson=sp).count(),
            'vehicle_stock_sum': vehicle_stock_sum,
            'deliveries_count': ShopDelivery.objects.filter(salesperson=sp).count(),
            'payments_count': ShopPayment.objects.filter(salesperson=sp).count(),
            'cash_on_hand': cash_on_hand,
            'collected_cash': col_cash,
            'collected_bank': col_bank,
            'paid_dealer_cash': paid_cash,
            'paid_dealer_bank': paid_bank,
            'today_deliveries_count': deliveries_qs.count(),
            'today_deliveries_sum': deliveries_sum,
            'today_returns_count': returns_qs.count(),
            'today_returns_sum': returns_sum,
            'today_payments_count': payments_qs.count(),
            'today_payments_sum': payments_sum,
            'today_vehicle_returns_count': vreturns_qs.count(),
            'today_vehicle_returns_sum': vreturns_sum,
            'today_dealer_payments_count': dpayments_qs.count(),
            'today_dealer_payments_sum': dpayments_sum,
            'activities': activities,
        })
    return Response(stats)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def shop_balance_history(request, shop_id):
    """История баланса магазина: все доставки, возвраты и оплаты с расчётом остатка."""
    role = get_role(request.user)
    
    try:
        shop = Shop.objects.select_related('dealer', 'salesperson').get(pk=shop_id)
    except Shop.DoesNotExist:
        return Response({'detail': 'Магазин не найден'}, status=404)
    
    # Проверка прав
    if role == 'admin' or request.user.is_superuser:
        pass
    elif role == 'dealer':
        dealer = get_dealer_for_user(request.user)
        if not dealer or shop.dealer_id != dealer.id:
            return Response({'detail': 'Нет доступа'}, status=403)
    elif role == 'salesperson':
        sp = get_salesperson_for_user(request.user)
        if not sp or shop.salesperson_id != sp.id:
            return Response({'detail': 'Нет доступа'}, status=403)
    else:
        return Response({'detail': 'Нет доступа'}, status=403)
    
    # Получаем все действия для магазина
    deliveries = ShopDelivery.objects.filter(shop=shop).select_related('product', 'salesperson', 'dealer').order_by('sent_at')
    returns = ShopReturn.objects.filter(shop=shop).select_related('product', 'salesperson', 'dealer').order_by('sent_at')
    payments = ShopPayment.objects.filter(shop=shop).select_related('salesperson', 'dealer').order_by('payment_date')
    
    # Начальный долг магазина
    initial_debt = shop.initial_debt or Decimal('0.00')
    
    # Собираем все события в один timeline
    events = []
    
    for d in deliveries:
        events.append({
            'id': f'del-{d.id}',
            'type': 'delivery',
            'type_display': 'Доставка',
            'date': d.sent_at.isoformat() if d.sent_at else None,
            'salesperson': d.salesperson.name if d.salesperson else '—',
            'dealer': d.dealer.name if d.dealer else '—',
            'product': d.product.name if d.product else '—',
            'amount': float(d.total_price or 0),
            'amount_display': f"{(d.total_price or 0):.2f} TMT",
            'description': f"Доставка: {d.product.name if d.product else 'Продукт'}",
        })
    
    for r in returns:
        events.append({
            'id': f'ret-{r.id}',
            'type': 'return',
            'type_display': 'Возврат',
            'date': r.sent_at.isoformat() if r.sent_at else None,
            'salesperson': r.salesperson.name if r.salesperson else '—',
            'dealer': r.dealer.name if r.dealer else '—',
            'product': r.product.name if r.product else '—',
            'amount': float(r.total_price or 0),
            'amount_display': f"{(r.total_price or 0):.2f} TMT",
            'description': f"Возврат: {r.product.name if r.product else 'Продукт'}",
        })
    
    for p in payments:
        method_map = {'cash': 'Наличные', 'card': 'Карта', 'bank': 'Банковский счёт'}
        events.append({
            'id': f'pay-{p.id}',
            'type': 'payment',
            'type_display': 'Оплата',
            'date': p.payment_date.isoformat() if p.payment_date else None,
            'salesperson': p.salesperson.name if p.salesperson else '—',
            'dealer': p.dealer.name if p.dealer else '—',
            'product': '—',
            'amount': float(p.amount or 0),
            'amount_display': f"{(p.amount or 0):.2f} TMT ({method_map.get(p.payment_method, p.payment_method)})",
            'description': p.description or f"Оплата ({method_map.get(p.payment_method, p.payment_method)})",
        })
    
    # Сортируем по дате
    events.sort(key=lambda x: x['date'] or '')
    
    # Рассчитываем баланс после каждого события
    running_balance = float(initial_debt)
    for event in events:
        if event['type'] == 'delivery':
            running_balance += event['amount']
        elif event['type'] == 'return':
            running_balance -= event['amount']
        elif event['type'] == 'payment':
            running_balance -= event['amount']
        event['balance_after'] = running_balance
        event['balance_after_display'] = f"{running_balance:.2f} TMT"
    
    # Получаем последний ShopBalance
    latest_balance = ShopBalance.objects.filter(shop=shop).order_by('-balance_date').first()
    
    return Response({
        'shop': {
            'id': shop.id,
            'name': shop.name,
            'code': shop.coa_code,
            'dealer': shop.dealer.name if shop.dealer else '—',
            'salesperson': shop.salesperson.name if shop.salesperson else '—',
            'initial_debt': float(initial_debt),
        },
        'latest_balance': {
            'debt_amount': float(latest_balance.debt_amount) if latest_balance else 0,
            'credit_amount': float(latest_balance.credit_amount) if latest_balance else 0,
            'current_balance': float(latest_balance.current_balance) if latest_balance else 0,
        } if latest_balance else None,
        'events': events,
        'total_events': len(events),
    })

