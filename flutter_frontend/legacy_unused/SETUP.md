# Инструкция по установке и запуску Flutter Frontend

## Требования

1. **Flutter SDK** (версия 3.0 или выше)
   - Скачайте с https://flutter.dev/docs/get-started/install
   - Добавьте Flutter в PATH
   - Проверьте установку: `flutter doctor`

2. **Dart SDK** (входит в состав Flutter SDK)

3. **Django Backend** должен быть запущен на http://127.0.0.1:8000

## Установка

### 1. Клонирование или переход в папку проекта

```bash
cd C:\Users\Nitro\Desktop\tproekt\flutter_frontend
```

### 2. Установка зависимостей

```bash
flutter pub get
```

### 3. Проверка зависимостей

```bash
flutter doctor
```

Убедитесь, что все проверки пройдены успешно.

## Запуск приложения

### На эмуляторе Android/iOS

1. Запустите эмулятор:
   - Android: Android Studio -> AVD Manager -> Start
   - iOS: Xcode -> Open Device -> Выберите устройство

2. Запустите приложение:
```bash
flutter run
```

### На физическом устройстве

1. Подключите устройство через USB
2. Включите режим разработчика (Developer Mode)
3. Разрешите отладку по USB (USB Debugging)
4. Запустите приложение:
```bash
flutter run
```

### На Web

```bash
flutter run -d chrome
```

или

```bash
flutter run -d edge
```

### На Windows Desktop

```bash
flutter run -d windows
```

## Настройка API URL

По умолчанию приложение настроено на работу с локальным Django backend на `http://127.0.0.1:8000`.

Для изменения URL API:

1. Откройте `lib/services/auth_service.dart`
2. Измените значение `_baseUrl`:
```dart
final _baseUrl = 'http://your-api-url.com';
```

3. Откройте `lib/services/api_service.dart`
4. Измените значение `_baseUrl`:
```dart
final _baseUrl = 'http://your-api-url.com/api';
```

## Создание пользователей для тестирования

### В Django админке (http://127.0.0.1:8000/admin):

1. **Admin пользователь**:
   - Создайте пользователя в Django админке
   - В разделе Security выберите роль "admin"

2. **Dealer пользователь**:
   - Создайте пользователя в Django админке
   - Создайте Dealer объект
   - В разделе Security выберите роль "dealer"
   - Свяжите пользователя с Dealer объектом

3. **Salesperson пользователь**:
   - Создайте пользователя в Django админке
   - Создайте Salesperson объект
   - В разделе Security выберите роль "salesperson"
   - Свяжите пользователя с Salesperson объектом и Dealer объектом

## Тестирование системы ролей

1. Запустите Django backend
2. Запустите Flutter приложение
3. Войдите как Admin:
   - Должен увидеть полный доступ ко всем разделам
   - Статистика по всей системе
4. Выйдите и войдите как Dealer:
   - Должен увидеть только свои данные
   - Доступ к своим реализаторам, магазинам, складам
5. Выйдите и войдите как Salesperson:
   - Должен увидеть функционал для торговли
   - Отправка товара, возвраты, оплаты

## Сборка для релиза

### Android APK

```bash
flutter build apk --release
```

APK файл будет в `build/app/outputs/flutter-apk/app-release.apk`

### Android App Bundle

```bash
flutter build appbundle --release
```

Bundle будет в `build/app/outputs/bundle/release/app-release.aab`

### iOS

```bash
flutter build ios --release
```

Затем откройте Xcode и настройте签名 и публикацию.

### Windows

```bash
flutter build windows --release
```

### Web

```bash
flutter build web --release
```

Файлы будут в `build/web/`

## Устранение проблем

### Проблема: "Connection refused"

**Решение**: Убедитесь, что Django backend запущен на http://127.0.0.1:8000

### Проблема: "SSL certificate error"

**Решение**: Для разработки добавьте исключение или используйте HTTP вместо HTTPS

### Проблема: "Authentication failed"

**Решение**: Проверьте правильность логина и пароля, убедитесь что пользователь существует в Django

### Проблема: "Permission denied"

**Решение**: Убедитесь, что у пользователя правильно настроена роль в Security модели

### Проблема: Flutter не находит устройства

**Решение**: 
- `flutter devices` - показать доступные устройства
- `flutter doctor` - проверить состояние Flutter

## Дополнительные команды

```bash
# Очистка кэша
flutter clean

# Получение зависимостей
flutter pub get

# Обновление зависимостей
flutter pub upgrade

# Проверка кода
flutter analyze

# Форматирование кода
flutter format .

# Запуск тестов
flutter test
```

## Поддержка

При возникновении проблем:

1. Проверьте что Django backend запущен
2. Проверьте логи в терминале Flutter
3. Проверьте логи Django backend
4. Убедитесь что пользователь имеет правильную роль в Security модели
