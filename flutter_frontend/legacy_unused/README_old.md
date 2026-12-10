# Flutter Frontend для Торговой Системы

Flutter frontend приложение для Django backend с системой ролей и разграничением доступа.

## Система ролей

Приложение поддерживает три роли пользователей:

### 1. Admin (Администратор)
- Полный доступ ко всем данным системы
- Управление дилерами, реализаторами, водителями
- Управление складами, продуктами, магазинами, машинами
- Просмотр всех поставок, возвратов и платежей
- Общая статистика по всей системе

### 2. Dealer (Дилер)
- Доступ только к своим данным
- Управление своими реализаторами
- Просмотр своих магазинов, складов и машин
- Просмотр поставок и возвратов своего дилерства
- Статистика по своему бизнесу

### 3. Salesperson (Торговый/Реализатор)
- Доступ к остаткам на складе
- Доступ к остаткам в машине
- Отправка товара в магазины
- Получение возвратов от магазинов
- Получение оплат от магазинов (наличные, карта, счет)
- Передача денег дилеру
- Просмотр своих магазинов и остатков

## Требования

- Flutter SDK 3.0+
- Dart 3.0+
- Django backend должен быть запущен на http://127.0.0.1:8000

## Установка

1. Убедитесь, что Flutter установлен:
```bash
flutter doctor
```

2. Перейдите в папку проекта:
```bash
cd flutter_frontend
```

3. Установите зависимости:
```bash
flutter pub get
```

## Запуск

### Запуск на эмуляторе/устройстве:

```bash
flutter run
```

### Запуск на web:

```bash
flutter run -d chrome
```

### Запуск на Windows:

```bash
flutter run -d windows
```

## Структура проекта

```
lib/
├── main.dart                    # Точка входа и маршрутизация
├── services/
│   ├── auth_service.dart        # Сервис аутентификации и JWT
│   └── api_service.dart         # API сервис для всех запросов
├── screens/
│   ├── auth/
│   │   └── login_screen.dart    # Экран входа
│   ├── admin/
│   │   ├── admin_dashboard.dart          # Главная панель админа
│   │   ├── statistics_screen.dart        # Статистика
│   │   ├── dealers_screen.dart           # Управление дилерами
│   │   ├── salespeople_screen.dart       # Управление реализаторами
│   │   ├── drivers_screen.dart          # Управление водителями
│   │   ├── warehouses_screen.dart       # Управление складами
│   │   ├── products_screen.dart         # Управление продуктами
│   │   ├── shops_screen.dart            # Управление магазинами
│   │   ├── vehicles_screen.dart         # Управление машинами
│   │   ├── deliveries_screen.dart       # Поставки
│   │   ├── returns_screen.dart          # Возвраты
│   │   └── payments_screen.dart          # Платежи
│   ├── dealer/
│   │   ├── dealer_dashboard.dart         # Главная панель дилера
│   │   ├── dealer_statistics_screen.dart # Статистика дилера
│   │   ├── dealer_salespeople_screen.dart # Реализаторы дилера
│   │   ├── dealer_shops_screen.dart      # Магазины дилера
│   │   ├── dealer_warehouses_screen.dart # Склады дилера
│   │   ├── dealer_vehicles_screen.dart   # Машины дилера
│   │   ├── dealer_deliveries_screen.dart # Поставки дилера
│   │   ├── dealer_returns_screen.dart   # Возвраты дилера
│   │   └── dealer_payments_screen.dart  # Платежи дилера
│   └── salesperson/
│       ├── salesperson_dashboard.dart            # Главная панель реализатора
│       ├── salesperson_statistics_screen.dart   # Статистика реализатора
│       ├── salesperson_warehouse_screen.dart    # Остатки на складе
│       ├── salesperson_vehicle_screen.dart      # Остатки в машине
│       ├── salesperson_shops_screen.dart        # Магазины реализатора
│       ├── salesperson_deliveries_screen.dart   # Отправка товара
│       ├── salesperson_returns_screen.dart      # Возвраты от магазинов
│       ├── salesperson_payments_screen.dart     # Оплаты от магазинов
│       └── salesperson_dealer_payments_screen.dart # Платежи дилеру
```

## API Интеграция

Приложение использует REST API Django backend:

### Аутентификация
- `POST /api/token/` - Вход в систему (получение JWT токена)
- `GET /api/user/` - Получение информации о пользователе
- `POST /api/token/refresh/` - Обновление токена

### Основные endpoints
- `/api/dealers/` - Дилеры
- `/api/salespeople/` - Реализаторы
- `/api/drivers/` - Водители
- `/api/warehouses/` - Склады
- `/api/products/` - Продукты
- `/api/categories/` - Категории
- `/api/vehicles/` - Машины
- `/api/shops/` - Магазины
- `/api/warehouse-products/` - Остатки на складе
- `/api/vehicle-products/` - Остатки в машине
- `/api/shop-deliveries/` - Поставки в магазины
- `/api/shop-returns/` - Возвраты от магазинов
- `/api/shop-payments/` - Оплаты от магазинов
- `/api/vehicle-returns/` - Возвраты на склад
- `/api/salesperson-dealer-payments/` - Платежи реализатора дилеру
- `/api/dealer-money/` - Деньги дилера

### Статистика
- `/api/admin/stats/` - Статистика для админа
- `/api/dealer/stats/` - Статистика для дилера
- `/api/salesperson/stats/` - Статистика для реализатора

## Безопасность

- JWT токены хранятся в secure storage
- Автоматическое обновление токенов
- Проверка прав доступа на сервере
- Фильтрация данных по ролям

## Примечания

1. Убедитесь, что Django backend запущен и доступен по адресу http://127.0.0.1:8000
2. Для производства измените URL API в `api_service.dart` и `auth_service.dart`
3. Приложение автоматически определяет роль пользователя и показывает соответствующий интерфейс
4. Все данные фильтруются на сервере согласно правам доступа пользователя

## Тестирование

Для тестирования создайте пользователей с разными ролями в Django админке:

1. **Admin**: Пользователь с ролью "admin"
2. **Dealer**: Пользователь с ролью "dealer" и связанным Dealer объектом
3. **Salesperson**: Пользователь с ролью "salesperson" и связанным Salesperson объектом

Войдите в систему с разными пользователями, чтобы увидеть соответствующие интерфейсы и возможности.
