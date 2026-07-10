# Telegram Stars Auto Bot

Готовый Telegram-бот с Mini App-витриной для продажи **Telegram Stars** и
**Telegram Premium**. Пользователь выбирает пакет в Mini App, указывает
`@username`, оплачивает заказ в TON, а backend подтверждает платеж и запускает
доставку через Fragment.

Проект собран как рабочий MVP для реального магазина: бот, FastAPI backend,
React Mini App, платежная логика, админ-команды, база заказов и тесты.

> Важно: перед запуском нужно вставить свои ключи, токены, кошелек TON и данные
> Fragment-сессии. Все секреты хранятся только в локальном `.env`, который не
> должен попадать в GitHub.

## Что умеет

- Telegram-бот на **aiogram 3** с меню, заказами и админ-командами.
- Telegram Mini App на **React + Vite** с каталогом Stars/Premium.
- Backend на **FastAPI** для каталога, заказов, платежей и доставки.
- Прием оплаты в **TON** с уникальной суммой и комментарием для заказа.
- Автоматическая проверка входящих TON-платежей.
- Доставка Stars/Premium через авторизованную сессию **Fragment**.
- Админка в боте: статистика, наценка, повтор доставки, возвраты.
- Гибкое ценообразование: наценка, валюта отображения, TTL заказа.
- Vercel serverless proxy для Mini App, чтобы браузер ходил на `/api/...`
  без CORS-проблем.
- Тесты на pricing, security, TON payment и жизненный цикл заказа.

## Стек

| Часть | Технологии |
| --- | --- |
| Bot | Python, aiogram 3 |
| Backend | FastAPI, SQLAlchemy, SQLite, httpx |
| Mini App | React 18, TypeScript, Vite, Telegram WebApp SDK |
| Payments | TON, TonAPI/Toncenter |
| Delivery | Fragment session API |
| Deploy | Vercel для Mini App, VPS/локальный backend через HTTPS tunnel |
| Tests | pytest, pytest-asyncio |

## Архитектура

```text
Telegram user
  -> Telegram bot
  -> Mini App on Vercel
       -> /api/catalog, /api/orders, /api/payments
       -> Vercel serverless proxy
            -> FastAPI backend
                 -> SQLite
                 -> TON blockchain API
                 -> Fragment
```

Структура проекта:

```text
bot/                 Telegram-бот, клавиатуры, handlers, admin commands
backend/app/         FastAPI backend
backend/app/api/     API routes: catalog, orders, payments, admin
backend/app/services бизнес-логика заказов, цен, доставки, уведомлений
backend/app/payments платежные провайдеры TON / ЮKassa
backend/app/fragment клиент Fragment и TON wallet
miniapp/             React Mini App + Vercel API proxy
tests/               pytest-тесты
docs/                подробная инструкция владельцу
```

## Что нужно подготовить самому

Перед запуском владелец проекта должен получить и вставить:

| Переменная | Где взять | Зачем нужна |
| --- | --- | --- |
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) | токен Telegram-бота |
| `ADMIN_IDS` | [@userinfobot](https://t.me/userinfobot) | Telegram ID администраторов |
| `INTERNAL_SECRET` | сгенерировать локально | защита внутренних bot -> backend запросов |
| `MINIAPP_URL` | URL Mini App на Vercel или HTTPS tunnel | ссылка на витрину в кнопках бота |
| `BACKEND_URL` | локальный/backend URL | адрес backend для бота |
| `CORS_ORIGINS` | домен Mini App | разрешенные origins для backend |
| `TON_WALLET_MNEMONIC` | новый TON-кошелек | подпись Fragment/TON-операций |
| `TON_WALLET_ADDRESS` | адрес этого кошелька | прием оплат от клиентов |
| `TON_API_KEY` | TonAPI или Toncenter | чтение blockchain без жестких лимитов |
| `FRAGMENT_COOKIE` | DevTools на fragment.com | авторизованная Fragment-сессия |
| `FRAGMENT_HASH` | DevTools на fragment.com | API hash Fragment-сессии |
| `YOOKASSA_*` | личный кабинет ЮKassa | опционально для карт/СБП |

Подробная пошаговая инструкция находится в
[docs/SETUP_OWNER.md](docs/SETUP_OWNER.md).

## Быстрый старт локально

Нужны:

- Python 3.11+
- Node.js 18+
- npm
- Telegram bot token

Клонируйте проект:

```bash
git clone https://github.com/rob925/tg_star_auto_bot.git
cd tg_star_auto_bot
```

Создайте Python-окружение:

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -r requirements.txt
```

Создайте `.env`:

```bash
copy .env.example .env
```

На Linux/macOS:

```bash
cp .env.example .env
```

Заполните минимум:

```env
BOT_TOKEN=your_botfather_token
ADMIN_IDS=123456789
INTERNAL_SECRET=your_random_internal_secret
MINIAPP_URL=https://your-miniapp-domain.example
BACKEND_URL=http://localhost:8000
CORS_ORIGINS=https://your-miniapp-domain.example,http://localhost:5173
```

Сгенерировать `INTERNAL_SECRET` можно так:

```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

## Запуск backend

Из корня проекта:

```bash
cd backend
uvicorn app.main:app --reload
```

Backend будет доступен на:

```text
http://localhost:8000
```

Проверка:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/api/catalog
```

## Запуск бота

В новом терминале из корня проекта:

```bash
.venv/Scripts/activate
python -m bot.main
```

На Linux/macOS:

```bash
source .venv/bin/activate
python -m bot.main
```

Если `BOT_TOKEN` заполнен правильно, бот начнет polling.

## Запуск Mini App локально

В новом терминале:

```bash
cd miniapp
npm install
npm run dev
```

Локальная витрина:

```text
http://localhost:5173
```

Для Telegram Mini App нужен публичный HTTPS URL. Для локальной разработки можно
использовать tunnel, например localtunnel:

```bash
npx localtunnel --port 5173 --local-host 127.0.0.1
```

Полученный `https://...` нужно вставить в:

```env
MINIAPP_URL=https://your-tunnel-url
CORS_ORIGINS=https://your-tunnel-url,http://localhost:5173
```

После изменения `.env` перезапустите бота.

## Production-схема с Vercel

В этом проекте Mini App рассчитан на деплой в Vercel. Frontend вызывает API по
same-origin путям:

```text
/api/catalog
/api/orders
/api/payments
```

Vercel serverless functions из `miniapp/api/` проксируют эти запросы в backend.
Для этого в Vercel Production Environment Variables нужно задать:

```env
BACKEND_URL=https://your-public-backend-url
```

Если backend запущен локально, его нужно открыть через HTTPS tunnel:

```bash
npx localtunnel --port 8000 --local-host 127.0.0.1
```

Тогда:

- в `miniapp/.env.production` указывается только `BACKEND_URL=https://...loca.lt`;
- в Vercel Production env тоже указывается `BACKEND_URL`;
- `MINIAPP_URL` в корневом `.env` должен быть URL фронтенда на Vercel, а не tunnel.

Пример:

```env
MINIAPP_URL=https://miniapp-roan-nu.vercel.app
CORS_ORIGINS=https://miniapp-roan-nu.vercel.app
BACKEND_URL=http://localhost:8000
```

Деплой Mini App:

```bash
cd miniapp
npm install
npm run build
vercel --prod
```

## Настройка BotFather

В [@BotFather](https://t.me/BotFather):

1. `/mybots`
2. выбрать своего бота
3. `Bot Settings`
4. `Menu Button`
5. `Configure menu button`
6. вставить `MINIAPP_URL`

Также можно оформить:

- `/setdescription`
- `/setabouttext`
- `/setuserpic`
- `/setcommands`

## TON и Fragment

Для реального приема платежей:

1. Создайте отдельный TON-кошелек под магазин.
2. Вставьте seed-фразу в `TON_WALLET_MNEMONIC`.
3. Вставьте адрес кошелька в `TON_WALLET_ADDRESS`.
4. Получите `TON_API_KEY` в TonAPI/Toncenter.
5. Авторизуйтесь на [fragment.com](https://fragment.com).
6. Через DevTools скопируйте `FRAGMENT_COOKIE` и `FRAGMENT_HASH`.
7. Пополните кошелек TON для закупки Stars/Premium.

Без Fragment-сессии заказ может быть принят и оплачен, но автоматическая
доставка не пройдет.

## Переменные окружения

Полный шаблон находится в [.env.example](.env.example).

Минимум для запуска бота и backend:

```env
BOT_TOKEN=
ADMIN_IDS=
MINIAPP_URL=
BACKEND_URL=http://localhost:8000
INTERNAL_SECRET=
CORS_ORIGINS=
DATABASE_URL=sqlite+aiosqlite:///./shop.db
```

Для TON:

```env
TON_WALLET_MNEMONIC=
TON_WALLET_ADDRESS=
TON_API_PROVIDER=tonapi
TON_API_KEY=
```

Для Fragment:

```env
FRAGMENT_COOKIE=
FRAGMENT_HASH=
```

Для ЮKassa:

```env
YOOKASSA_SHOP_ID=
YOOKASSA_SECRET_KEY=
YOOKASSA_ENABLED=false
```

## Тесты

```bash
pytest
```

Что покрыто:

- расчет цен и наценки;
- проверка Telegram `initData`;
- создание и проверка TON-инвойсов;
- жизненный цикл заказа.

## Типичные проблемы

| Симптом | Что проверить |
| --- | --- |
| Mini App не грузит каталог | `/api/catalog` на Vercel и актуальный `BACKEND_URL` |
| `Failed to fetch` в Telegram WebView | CORS, HTTPS, Vercel proxy, tunnel |
| Vercel `/api/catalog` возвращает `503` | переменная `BACKEND_URL` в Vercel stale/missing |
| Tunnel открывает HTML вместо JSON | проверь `miniapp/vercel.json` и rewrite `/api/*` |
| Бот не стартует | `BOT_TOKEN`, зависимости, `python -m bot.main` |
| Админка не работает | `ADMIN_IDS` и `INTERNAL_SECRET` |
| Платеж не подтверждается | `TON_WALLET_ADDRESS`, `TON_API_KEY`, комментарий платежа |
| Доставка не идет | `FRAGMENT_COOKIE`, `FRAGMENT_HASH`, баланс TON |

## Безопасность

- Никогда не коммитьте `.env`.
- Не публикуйте `BOT_TOKEN`, seed-фразу, Fragment cookie/hash и ЮKassa secret.
- Для магазина используйте отдельный TON-кошелек.
- Если секрет случайно попал в GitHub, сразу перевыпустите его.
- `FRAGMENT_COOKIE` и `FRAGMENT_HASH` периодически протухают, их нужно обновлять.

## Статус

MVP готов для тестового запуска:

- бот, backend, Mini App и каталог работают;
- TON-платежи реализованы;
- Fragment-доставка реализована через сессию владельца;
- ЮKassa оставлена как подключаемый провайдер;
- production Mini App поддерживает Vercel proxy.

## License

Проект опубликован как исходный код для владельца магазина. Перед коммерческим
использованием проверьте правила Telegram, Fragment, TON-провайдеров и платежных
систем в вашей юрисдикции.
