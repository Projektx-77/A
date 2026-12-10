# Система ролей - Руководство

## Созданные пользователи (для тестирования)

Для создания тестовых пользователей запустите:
```bash
python manage.py shell
```

И выполните код из `create_test_data.py` или используйте Django Admin.

### Тестовые пользователи:
- **Admin**: `admin` / `admin123`
- **Dealer**: `dealer` / `dealer123`
- **Salesperson**: `salesperson` / `salesperson123`

## API Endpoints

### Аутентификация
- `POST /api/token/` - Вход в систему (возвращает JWT токен и информацию о роли)
- `GET /api/user/` - Получение информации о текущем пользователе

### Статистика
- `GET /api/admin/stats/` - Статистика для админа (все данные)
- `GET /api/dealer/stats/` - Статистика для дилера (свой бизнес)
- `GET /api/salesperson/stats/` - Статистика для торгового (свои данные)

### Основные CRUD операции
- `GET/POST /api/dealers/` - Дилеры
- `GET/POST /api/salespeople/` - Торговые представители
- `GET/POST /api/drivers/` - Водители
- `GET/POST /api/warehouses/` - Склады
- `GET/POST /api/products/` - Продукты
- `GET/POST /api/vehicles/` - Машины
- `GET/POST /api/shops/` - Магазины
- `GET/POST /api/warehouse-products/` - Остатки на складе
- `GET/POST /api/vehicle-products/` - Остатки в машине
- `GET/POST /api/deliveries/` - Поставки в магазины
- `GET/POST /api/returns/` - Возвраты от магазинов
- `GET/POST /api/payments/` - Платежи от магазинов

## Права доступа

### Admin (Админ)
- Полный доступ ко всем данным
- Может создавать, редактировать, удалять всё
- Видит статистику по всей системе
- URL: `/admin/*`

### Dealer (Дилер)
- Доступ только к своему диллерству
- Видит только своих торговых, магазины, финансовые данные
- Не видит данные других дилеров
- URL: `/dealer/*`

### Salesperson (Торговый)
- Доступ к операциям с товарами и деньгами
- Видит свои магазины, остатки на складе и в машине
- Функции:
  - 📦 Склад - просмотр остатков на складе
  - 🚚 Машина - просмотр остатков в машине
  - 🏪 Магазины - просмотр своих магазинов
  - 📤 Поставки - отправка товара в магазины
  - 📥 Возвраты - получение возвратов от магазинов
  - 💰 Платежи - получение платежей от магазинов
- URL: `/salesperson/*`

## React Frontend

### Структура
- `/admin` - Панель администратора
- `/dealer` - Панель дилера
- `/salesperson` - Панель торгового

### Языки
- 🇷🇺 Русский
- 🇹🇲 Туркменский

### Автоматическое перенаправление
После входа система автоматически перенаправляет пользователя на соответствующую панель в зависимости от роли.

## Django Admin

Для создания пользователей с ролями через Django Admin:

1. Перейдите в `/admin/auth/user/add/`
2. Создайте пользователя
3. В разделе "Security" выберите роль:
   - admin - Администратор
   - dealer - Дилер
   - salesperson - Торговый представитель

Для дилеров и торговых также создайте соответствующие записи в разделах:
- Dealers (для роли dealer)
- Salespeople (для роли salesperson)

## Пример использования API

### Вход в систему
```bash
curl -X POST http://127.0.0.1:8000/api/token/ \
  -H "Content-Type: application/json" \
  -d '{"username": "dealer", "password": "dealer123"}'
```

Ответ:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 2,
    "username": "dealer",
    "role": "dealer",
    "dealer_id": 1,
    "salesperson_id": null
  }
}
```

### Получение данных с авторизацией
```bash
curl -X GET http://127.0.0.1:8000/api/dealers/ \
  -H "Authorization: Bearer <access_token>"
```

## Запуск проекта

### Backend
```bash
cd C:\Users\Nitro\Desktop\tproekt
python manage.py runserver
```

### Frontend
```bash
cd C:\Users\Nitro\Desktop\tproekt\frontend
npm run dev
```

## Примечания

- Все API endpoints требуют авторизации (JWT токен)
- Каждый пользователь видит только данные, соответствующие его роли
- Система автоматически фильтрует данные на основе прав доступа
- Frontend автоматически перенаправляет пользователя на соответствующую панель
