# React Frontend для Django Dealer Management System

## Инструкция по установке и запуску

### 1. Создание React проекта

Откройте терминал в папке `C:\Users\Nitro\Desktop\tproekt` и выполните:

```bash
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

### 2. Установка дополнительных зависимостей

```bash
npm install antd @ant-design/icons react-router-dom axios i18next react-i18next
npm install -D @types/node
```

### 3. Копирование файлов

Скопируйте все файлы из описания выше в соответствующие папки созданного React проекта:

- `package.json` → `frontend/package.json`
- `tsconfig.json` → `frontend/tsconfig.json`
- `tsconfig.node.json` → `frontend/tsconfig.node.json`
- `vite.config.ts` → `frontend/vite.config.ts`
- `index.html` → `frontend/index.html`
- `src/main.tsx` → `frontend/src/main.tsx`
- `src/index.css` → `frontend/src/index.css`
- `src/App.tsx` → `frontend/src/App.tsx`
- `src/contexts/AuthContext.tsx` → `frontend/src/contexts/AuthContext.tsx`
- `src/pages/Login.tsx` → `frontend/src/pages/Login.tsx`
- `src/pages/Login.css` → `frontend/src/pages/Login.css`
- `src/i18n/ru.json` → `frontend/src/i18n/ru.json`
- `src/i18n/tk.json` → `frontend/src/i18n/tk.json`
- `src/i18n/index.ts` → `frontend/src/i18n/index.ts`
- `src/pages/admin/Dashboard.tsx` → `frontend/src/pages/admin/Dashboard.tsx`
- `src/pages/admin/Dashboard.css` → `frontend/src/pages/admin/Dashboard.css`
- `src/pages/admin/DashboardHome.tsx` → `frontend/src/pages/admin/DashboardHome.tsx`
- `src/pages/dealer/Dashboard.tsx` → `frontend/src/pages/dealer/Dashboard.tsx`
- `src/pages/dealer/Dashboard.css` → `frontend/src/pages/dealer/Dashboard.css`
- `src/pages/salesperson/Dashboard.tsx` → `frontend/src/pages/salesperson/Dashboard.tsx`
- `src/pages/salesperson/Dashboard.css` → `frontend/src/pages/salesperson/Dashboard.css`
- `src/pages/salesperson/DashboardHome.tsx` → `frontend/src/pages/salesperson/DashboardHome.tsx`
- `src/pages/salesperson/Warehouse.tsx` → `frontend/src/pages/salesperson/Warehouse.tsx`
- `src/pages/salesperson/Vehicle.tsx` → `frontend/src/pages/salesperson/Vehicle.tsx`

### 4. Настройка Django Backend

Добавьте в `glawnoe/api_views.py`:

```python
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from .models import Security, Dealer, Salesperson

@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    
    user = authenticate(username=username, password=password)
    
    if user:
        refresh = RefreshToken.for_user(user)
        
        try:
            security = Security.objects.get(user=user)
            role = security.role
        except Security.DoesNotExist:
            role = 'salesperson'
        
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
        
        return Response({
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': {
                'id': user.id,
                'username': user.username,
                'role': role,
                'dealer_id': dealer_id,
                'salesperson_id': salesperson_id
            }
        })
    
    return Response({'error': 'Invalid credentials'}, status=401)

@api_view(['GET'])
def user_info(request):
    if not request.user.is_authenticated:
        return Response({'error': 'Not authenticated'}, status=401)
    
    try:
        security = Security.objects.get(user=request.user)
        role = security.role
    except Security.DoesNotExist:
        role = 'salesperson'
    
    dealer_id = None
    salesperson_id = None
    
    if role == 'dealer':
        try:
            dealer = Dealer.objects.get(user=request.user)
            dealer_id = dealer.id
        except Dealer.DoesNotExist:
            pass
    elif role == 'salesperson':
        try:
            salesperson = Salesperson.objects.get(user=request.user)
            salesperson_id = salesperson.id
            dealer_id = salesperson.dealer.id
        except Salesperson.DoesNotExist:
            pass
    
    return Response({
        'id': request.user.id,
        'username': request.user.username,
        'role': role,
        'dealer_id': dealer_id,
        'salesperson_id': salesperson_id
    })
```

Добавьте в `glawnoe/urls.py`:

```python
from . import api_views

# Добавьте в urlpatterns:
path('api/token/', api_views.login_view, name='token_obtain'),
path('api/user/', api_views.user_info, name='user_info'),
```

Добавьте в `settings.py`:

```python
INSTALLED_APPS = [
    # ... existing apps ...
    'corsheaders',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    # ... other middleware ...
]

CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

CORS_ALLOW_CREDENTIALS = True
```

Установите django-cors-headers:

```bash
pip install django-cors-headers
```

### 5. Запуск проектов

**Django Backend:**
```bash
cd C:\Users\Nitro\Desktop\tproekt
python manage.py runserver
```

**React Frontend:**
```bash
cd C:\Users\Nitro\Desktop\tproekt\frontend
npm run dev
```

### 6. Использование

1. Откройте браузер и перейдите на `http://localhost:3000`
2. Войдите в систему с учетными данными пользователя Django
3. Интерфейс автоматически перенаправит вас на соответствующий дашборд в зависимости от роли

## Особенности системы

### Роли пользователей:

1. **Admin** - Полный доступ ко всем данным и функциям
2. **Dealer** - Доступ только к своему диллерству
3. **Salesperson** - Доступ к складу, машине, поставкам, возвратам и платежам

### Функционал торгового представителя:

- **Склад** - Просмотр остатков на складе
- **Машина** - Просмотр остатков в машине
- **Магазины** - Просмотр своих магазинов и остатков
- **Поставки** - Отправка товара в магазины
- **Возвраты** - Получение возвратов от магазинов
- **Платежи** - Получение платежей от магазинов

### Двуязычность:

Система поддерживает два языка:
- Русский (🇷🇺)
- Туркменский (🇹🇲)

Переключение языка доступно в правом верхнем углу интерфейса.

### Адаптивный дизайн:

Интерфейс оптимизирован для работы на:
- Desktop компьютерах
- Планшетах
- Мобильных устройствах

## Структура React проекта

```
frontend/
├── src/
│   ├── pages/
│   │   ├── admin/          # Интерфейс администратора
│   │   ├── dealer/         # Интерфейс дилера
│   │   ├── salesperson/    # Интерфейс торгового
│   │   └── Login.tsx       # Страница входа
│   ├── contexts/
│   │   └── AuthContext.tsx # Контекст аутентификации
│   ├── i18n/
│   │   ├── ru.json         # Русский перевод
│   │   ├── tk.json         # Туркменский перевод
│   │   └── index.ts        # Конфигурация i18n
│   ├── App.tsx             # Главный компонент
│   ├── main.tsx            # Точка входа
│   └── index.css           # Глобальные стили
├── package.json
├── tsconfig.json
├── vite.config.ts
└── index.html
```

## API endpoints

- `POST /api/token/` - Получение JWT токена
- `GET /api/user/` - Получение информации о пользователе
- `GET /api/warehouse-products/` - Получение остатков на складе (для реализации)
- `GET /api/vehicle-products/` - Получение остатков в машине (для реализации)

## Замечания

1. Некоторые API endpoints еще нужно реализовать в Django backend
2. Демо данные используются для демонстрации интерфейса
3. Система готова для дальнейшего расширения функционала