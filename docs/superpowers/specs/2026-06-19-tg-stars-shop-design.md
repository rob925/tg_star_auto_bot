# Telegram Stars & Premium Shop — Дизайн

Дата: 2026-06-19

## Цель

Telegram-бот с Mini App для продажи Telegram Stars и Telegram Premium конечным
пользователям. Закупка у источника (Fragment) происходит дешевле рыночной
розницы за счёт оплаты в TON; разница между ценой закупки и ценой продажи —
маржа. Оплата от клиента принимается криптовалютой (TON) сразу и картами
РФ / СБП (после подключения провайдера владельцем).

## Решения (зафиксированы)

- **Доставка:** Fragment.com через собственный TON-кошелёк (автоматическая).
- **Стек:** Python 3.11+ / aiogram 3.x (бот) + FastAPI (backend) + React+Vite (Mini App).
- **Крипто-оплата:** собственный TON-кошелёк, мониторинг входящих транзакций.
- **Карты РФ / СБП:** интерфейс `PaymentProvider` + заглушка ЮKassa; реальная
  активация после получения ключей владельцем (инструкция отдельно).
- **Объём сейчас:** рабочий MVP (каталог, корзина, крипто-оплата реальная,
  Mini App, БД, админка). Fragment-доставка и карты — с понятными точками
  подключения и пошаговой инструкцией владельцу.

## Архитектура

```
                ┌─────────────────────────────┐
   Telegram ───►│  Bot (aiogram 3.x)          │
                │  меню, заказы, уведомления   │
                └──────────────┬──────────────┘
                               │ HTTP
   Mini App (React) ──────────►│
   (витрина в Telegram)        ▼
                ┌─────────────────────────────┐
                │  Backend (FastAPI)          │
                │  /api: catalog, orders,      │
                │  payments, delivery, admin   │
                └───┬───────────┬───────────┬──┘
                    │           │           │
              ┌─────▼────┐ ┌────▼─────┐ ┌───▼──────────┐
              │ DB       │ │ Payments │ │ Fragment     │
              │ SQLite   │ │ TON /    │ │ delivery via │
              │ +Alembic │ │ ЮKassa   │ │ TON wallet   │
              └──────────┘ └──────────┘ └──────────────┘
```

Бот и Mini App общаются с одним backend. Backend владеет всей бизнес-логикой
(цены, заказы, платежи, доставка). Бот — тонкий клиент для Telegram UI;
Mini App — тонкий клиент-витрина.

## Компоненты

### 1. Backend (FastAPI) — `backend/`
- `app/main.py` — сборка приложения, CORS, роутеры.
- `app/config.py` — настройки из `.env` (pydantic-settings).
- `app/db/` — модели SQLAlchemy, сессии, миграции (Alembic).
  - Модели: `User`, `Order`, `Payment`, `DeliveryLog`, `Setting`.
- `app/services/`
  - `pricing.py` — расчёт цены: база Fragment (TON) → наценка % → итог в TON/RUB/USDT по курсу.
  - `rates.py` — курсы валют (TON↔USD↔RUB) с кэшем.
  - `orders.py` — жизненный цикл заказа.
  - `delivery.py` — постановка в очередь и вызов FragmentClient.
- `app/payments/`
  - `base.py` — интерфейс `PaymentProvider` (create_invoice, check_status).
  - `ton.py` — приём TON: уникальная сумма+комментарий (order_id), polling tonapi/toncenter.
  - `yookassa.py` — заглушка с реальным интерфейсом (карты РФ/СБП).
- `app/fragment/`
  - `client.py` — `FragmentClient`: searchRecipient, buyStars, buyPremium через Fragment API + подпись TON-кошельком.
  - `wallet.py` — работа с TON-кошельком (mnemonic из .env), подпись/отправка транзакций.
- `app/api/` — роутеры: `catalog`, `orders`, `payments`, `delivery`, `admin`, `auth` (валидация initData).
- `app/security.py` — проверка Telegram `initData` (HMAC), проверка admin.

### 2. Bot (aiogram) — `bot/`
- `bot/main.py` — запуск (polling для dev / webhook для prod).
- `bot/handlers/` — `start` (приветствие + кнопка Mini App), `catalog` (текстовый fallback-каталог), `orders` (мои заказы), `admin` (статистика, заказы, наценка, ручное подтверждение/возврат).
- `bot/keyboards/` — inline-клавиатуры, кнопка запуска WebApp.
- `bot/notifications.py` — уведомления о статусе заказа (вызывается backend через внутренний хук).

### 3. Mini App (React + Vite) — `miniapp/`
- Витрина: каталог звёзд (пакеты) и Premium (3/6/12 мес).
- Экран товара: количество/срок, поле `@username` получателя (+ «себе»).
- Корзина / оформление, выбор способа оплаты.
- Экран оплаты: для TON — адрес+сумма+комментарий и таймер/статус; для карт — редирект (когда подключено).
- «Мои заказы» со статусами.
- Тема Telegram (`themeParams`), `@twa-dev/sdk` для initData и кнопок.

## Поток заказа

1. Пользователь открывает Mini App → выбирает товар, количество, получателя.
2. Mini App → `POST /api/orders` (с `initData`) → создаётся `Order(status=pending)`, считается цена.
3. Пользователь выбирает оплату:
   - **TON:** `POST /api/payments/ton` → возвращается адрес кошелька, точная сумма, комментарий=order_id. Mini App показывает QR/кнопку «Открыть в кошельке».
   - **Карта/СБП:** `POST /api/payments/card` → (когда подключено) ссылка ЮKassa.
4. Backend мониторит оплату (TON: polling входящих транзакций; ЮKassa: webhook).
5. Платёж подтверждён → `Order(status=paid)` → постановка в очередь доставки.
6. `delivery.py` → `FragmentClient.buyStars/buyPremium(recipient, qty)` → подпись TON-кошельком → отправка.
7. Успех → `Order(status=delivered)`, лог в `DeliveryLog`, уведомление в боте.
   Ошибка → `Order(status=failed)`, уведомление владельцу, возможность ручного возврата.

## Ценообразование

```
final_price = fragment_base_ton * (1 + markup_pct/100)
```
- `fragment_base_ton` — фактическая цена закупки на Fragment.
- `markup_pct` — наценка владельца (из `Setting`, правится в админке; дефолт в .env).
- Отображение в выбранной валюте (RUB/USDT) через `rates.py`.

## Обработка ошибок

- Платёж не пришёл в TTL (напр. 30 мин) → заказ `expired`, средства не списаны.
- Fragment-доставка упала → ретраи (экспоненциальные) → при исчерпании `failed` + алерт владельцу; клиенту предложен возврат/повтор.
- Недостаточно TON на кошельке закупки → алерт владельцу, заказ в `paid`-очереди до пополнения.
- Невалидный `@username` получателя → проверка ещё на этапе оформления (Fragment searchRecipient).

## Безопасность

- Все запросы Mini App несут Telegram `initData`; backend проверяет HMAC-подпись и срок.
- Seed-фраза TON-кошелька и Fragment-сессия — только в `.env` (не в репозитории; `.env.example` без секретов).
- Админ-команды доступны только Telegram ID из allowlist.

## Тестирование

- Unit: `pricing` (расчёты), `security` (валидация initData), `ton` (парсинг транзакций — на фикстурах).
- Интеграционные: жизненный цикл заказа (моки платежа и Fragment).
- Мануальная проверка Mini App в Telegram (dev-туннель).

## Требует действий владельца (отдельная инструкция)

- Создать/пополнить TON-кошелёк, дать seed-фразу боту (закупка + приём оплаты).
- Получить Fragment-сессию (cookie/hash авторизованного аккаунта).
- Зарегистрировать ЮKassa (карты РФ/СБП): юрлицо/ИП, ключи, webhook.
- Захостить backend + Mini App (HTTPS-домен), задать webhook бота.

## Вне объёма (YAGNI сейчас)

- Реферальная программа, промокоды, мультиязычность, мультивалютные кошельки,
  автоматический возврат криптой. Закладываем расширяемость, но не реализуем.
