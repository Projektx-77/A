from django.http import JsonResponse
from django.views.decorators.http import require_GET
from django.contrib.admin.views.decorators import staff_member_required
from decimal import Decimal
from .models import Product, VehicleDelivery,Dealer,Shop,WarehouseProduct
from .api_endpoints import login_view, user_info, admin_stats, dealer_stats, salesperson_stats




 # flutter ucin importlar
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework import serializers
from django.contrib.auth.models import User



#######pul sistema 
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import DealerMoney
from .forms import DealerMoneyForm

    
from django.contrib import messages
from django.views.decorators.http import require_POST


from django.views.decorators.csrf import csrf_exempt





@require_GET
def test_view(request):
    """Тестовое представление."""
    return JsonResponse({"status": "ok"})






#shop knopka 
def get_next_shop_code(request):
    """Генерация следующего кода магазина"""
    try:
        next_code = Shop().generate_new_code()
        return JsonResponse({'coa_code': next_code})
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)









#shopdelivery + shopreturn kod magazyn
def get_shop_code(request, shop_id):
    try:
        shop = Shop.objects.get(pk=shop_id)
        return JsonResponse({
            'coa_code': shop.coa_code,
            'shop_name': shop.name,
            'dealer': shop.dealer.name if shop.dealer else ''
        })
    except Shop.DoesNotExist:
        return JsonResponse({'error': 'Shop not found'}, status=404)



def get_product_data(request):
    product_id = request.GET.get('product_id')
    dealer_id = request.GET.get('dealer_id')

    try:
        product = Product.objects.get(id=product_id)
    except Product.DoesNotExist:
        return JsonResponse({"success": False, "error": "Product not found"})

    try:
        dealer = Dealer.objects.get(id=dealer_id) if dealer_id else None
    except Dealer.DoesNotExist:
        dealer = None

    data = {
        "success": True,
        "price_per_unit": product.price_per_unit,
        "price_per_kg": product.price_per_kg,
        "units_in_block": product.units_in_block,
        "weight_per_block_kg": product.weight_per_block_kg,
        "blocks_in_box": product.blocks_in_box,
        "dealer_percentage": dealer.percentage if dealer else 0,
    }
    return JsonResponse(data)

@require_GET
def get_vehicle_products(request, vehicle_id):
    """Возвращает список продуктов, загруженных в указанную машину."""
    deliveries = VehicleDelivery.objects.filter(vehicle_id=vehicle_id)
    product_ids = deliveries.values_list('product_id', flat=True).distinct()
    products = [
        {'id': p.id, 'name': p.name}
        for p in Product.objects.filter(id__in=product_ids)
    ]
    return JsonResponse({'products': products})


@require_GET
@staff_member_required
def product_info_api(request):
    """API-доступ к данным о товаре — только для сотрудников, с актуальными расчётами."""
    product_id = request.GET.get('product_id')
    if not product_id:
        return JsonResponse({'error': 'No product_id provided'}, status=400)

    try:
        product = Product.objects.get(pk=product_id)
        product.calculate_fields()
        data = {
            'units_in_block': product.units_in_block or '',
            'blocks_in_box': product.blocks_in_box or '',
            'weight_per_block_kg': str(product.weight_per_block_kg or ''),
            'price_per_unit': str(product.price_per_unit or ''),
            'price_per_kg': str(product.price_per_kg or ''),
            'box_price': str(product.box_price or ''),
            'box_price_by_weight': str(product.box_price_by_weight or ''),
        }
        return JsonResponse(data)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)


@require_GET
def product_data_by_id(request, product_id):
    """Подробные данные по товару по URL-параметру product_id — упаковка и цены с расчётами."""
    try:
        product = Product.objects.get(pk=product_id)
        product.calculate_fields()
        data = {
            "price_per_unit": str(product.price_per_unit or ''),
            "price_per_kg": str(product.price_per_kg or ''),
            "units_in_block": product.units_in_block or '',
            "weight_per_block_kg": str(product.weight_per_block_kg or ''),
            "blocks_in_box": product.blocks_in_box or '',
            "manual_units_per_box": product.manual_units_per_box or '',
            "manual_weight_per_box": str(product.manual_weight_per_box or ''),
            "units_per_box": product.units_per_box or '',
            "weight_per_box": str(product.weight_per_box or ''),
            "box_price": str(product.box_price or ''),
            "box_price_by_weight": str(product.box_price_by_weight or ''),
        }
        return JsonResponse(data)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'Product not found'}, status=404)




























# В views.py добавляем:
#pul sistema
















#targowy magazyndan pul alyar




@csrf_exempt
@require_GET
def get_shop_info(request, shop_id):
    """AJAX view для получения информации о магазине (долг и код)"""
    from .models import Shop, Debt
    from django.db.models import Sum

    try:
        shop = Shop.objects.get(id=shop_id)
        # Правильно считаем общий долг с учетом initial_debt
        debt_amount = shop.total_debt()

        return JsonResponse({
            'success': True,
            'debt': str(debt_amount),
            'shop_code': shop.coa_code or '',
            'shop_name': shop.name
        })
    except Shop.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Магазин не найден'
        })


@require_GET
def warehouse_product_api(request):
    """API для получения остатков на складе по складу и продукту"""
    warehouse_id = request.GET.get('warehouse_id')
    product_id = request.GET.get('product_id')

    if not warehouse_id or not product_id:
        return JsonResponse({'success': False, 'error': 'Не указаны warehouse_id или product_id'})

    try:
        wp = WarehouseProduct.objects.get(warehouse_id=warehouse_id, product_id=product_id)
        return JsonResponse({
            'success': True,
            'box_count': wp.box_count or 0,
            'block_count': wp.block_count or 0,
            'units_count': wp.units_count or 0,
            'kg_count': float(wp.kg_count or 0),
        })
    except WarehouseProduct.DoesNotExist:
        return JsonResponse({
            'success': False,
            'error': 'Товар отсутствует на складе'
        })
    


















    # FLutter ucin dealer reg





class DealerTokenSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        # Добавляем данные о дилере
        if hasattr(self.user, 'dealer'):
            dealer = self.user.dealer
            data['dealer'] = {
                'id': dealer.id,
                'name': dealer.name,
                'dealer_percentage': dealer.dealer_percentage,
            }
        else:
            raise serializers.ValidationError("Этот пользователь не является дилером.")

        return data


class DealerLoginView(TokenObtainPairView):
    serializer_class = DealerTokenSerializer


# --- API для Flutter: расходы и вывод со счёта ---

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from .models import ExpenseType, DealerExpense, AccountWithdrawal, AccountDeposit, DealerMoney
from .serializers import (
    ExpenseTypeSerializer, DealerExpenseSerializer,
    AccountWithdrawalSerializer, AccountDepositSerializer, DealerMoneySerializer,
)


class DealerRequiredMixin:
    """Проверка что пользователь — дилер."""

    def get_dealer(self, request):
        if not hasattr(request.user, 'dealer'):
            return None
        return request.user.dealer


class ExpenseTypeListCreateView(DealerRequiredMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        types = ExpenseType.objects.all()
        return Response(ExpenseTypeSerializer(types, many=True).data)

    def post(self, request):
        if not self.get_dealer(request):
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        serializer = ExpenseTypeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if ExpenseType.objects.filter(name=serializer.validated_data['name']).exists():
            return Response({'error': 'Такой тип уже существует'}, status=status.HTTP_400_BAD_REQUEST)
        expense_type = ExpenseType.objects.create(name=serializer.validated_data['name'])
        return Response(ExpenseTypeSerializer(expense_type).data, status=status.HTTP_201_CREATED)


class DealerExpenseListCreateView(DealerRequiredMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        expenses = DealerExpense.objects.filter(dealer=dealer)
        return Response(DealerExpenseSerializer(expenses, many=True, context={'request': request}).data)

    def post(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        serializer = DealerExpenseSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        try:
            expense = serializer.save(dealer=dealer)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            DealerExpenseSerializer(expense, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class AccountWithdrawalListCreateView(DealerRequiredMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        withdrawals = AccountWithdrawal.objects.filter(dealer=dealer)
        return Response(AccountWithdrawalSerializer(withdrawals, many=True, context={'request': request}).data)

    def post(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        serializer = AccountWithdrawalSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        try:
            withdrawal = serializer.save(dealer=dealer)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            AccountWithdrawalSerializer(withdrawal, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class AccountDepositListCreateView(DealerRequiredMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        deposits = AccountDeposit.objects.filter(dealer=dealer)
        return Response(AccountDepositSerializer(deposits, many=True, context={'request': request}).data)

    def post(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        serializer = AccountDepositSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        try:
            deposit = serializer.save(dealer=dealer)
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            AccountDepositSerializer(deposit, context={'request': request}).data,
            status=status.HTTP_201_CREATED,
        )


class DealerMoneyDetailView(DealerRequiredMixin, APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        dealer = self.get_dealer(request)
        if not dealer:
            return Response({'error': 'Только для дилеров'}, status=status.HTTP_403_FORBIDDEN)
        money, _ = DealerMoney.objects.get_or_create(
            dealer=dealer,
            defaults={
                'cash_amount': 0,
                'bank_amount': 0,
                'card_amount': 0,
                'trading_pool': 0,
            },
        )
        return Response(DealerMoneySerializer(money).data)

# API endpoints для role-based system
api_login = login_view
user_info_endpoint = user_info
admin_stats_endpoint = admin_stats
dealer_stats_endpoint = dealer_stats
salesperson_stats_endpoint = salesperson_stats
