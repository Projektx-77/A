# Dealer Management System - Frontend

React frontend для системы управления дилерами с ролевым доступом.

## Установка зависимостей

```bash
cd frontend
npm install
```

## Запуск приложения

```bash
npm run dev
```

Приложение будет доступно по адресу: http://localhost:3000

## Особенности

- Ролевой доступ: Admin, Dealer, Salesperson
- Двуязычный интерфейс: Русский / Туркменский
- Адаптивный дизайн для мобильных устройств
- JWT аутентификация
- Современный минималистичный дизайн с Ant Design

## Структура проекта

- `src/pages/` - Страницы приложения
  - `admin/` - Интерфейс администратора
  - `dealer/` - Интерфейс дилера
  - `salesperson/` - Интерфейс торгового представителя
- `src/contexts/` - React контексты (AuthContext)
- `src/i18n/` - Файлы локализации
- `src/components/` - Переиспользуемые компоненты

## Интеграция с Django backend

Frontend настроен для работы с Django backend по адресу: http://127.0.0.1:8000

API endpoints:
- `POST /api/token/` - Получение JWT токена
- `GET /api/user/` - Получение информации о пользователе