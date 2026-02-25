# notify-bot

Telegram bot for tracking vehicle shipping statuses by VIN via [lubeavto.com.ua](https://shipping.lubeavto.com.ua).

The bot checks statuses twice a day and sends a notification whenever a status changes.

---

## Features

- Add VIN numbers to track
- View current vehicle status on demand
- Automatic notifications on status change (configurable morning/evening schedule)
- Paginated VIN list (up to 10 per page)
- Edit or delete tracked VINs

---

## Requirements

- Docker + Docker Compose **or** Python 3.12+

---

## Running with Docker (recommended)

**1. Clone the repository**

```bash
git clone <repo-url>
cd notify-bot
```

**2. Create `.env`**

```bash
cp .env.example .env
```

Edit `.env` and set your bot token:

```env
BOT_TOKEN=1234567890:AAxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
DATABASE_URL=sqlite+aiosqlite:///./data/bot.db
TIMEZONE=Europe/Kiev
```

Get a token from [@BotFather](https://t.me/BotFather) → `/newbot`.

**3. Start**

```bash
docker compose up -d --build
```

The bot is running. Data is stored in the `bot_data` Docker volume and persists across restarts.

**Useful commands:**

```bash
# Stream logs
docker compose logs -f bot

# Stop
docker compose down

# Rebuild and restart after code changes
docker compose up -d --build
```

---

## Running locally (without Docker)

**1. Install dependencies**

```bash
pip install -r requirements.txt
```

**2. Create `.env`**

```bash
cp .env.example .env
# edit .env and set BOT_TOKEN
```

**3. Start**

```bash
python -m app.main
```

---

## Running tests

```bash
# via Docker
docker compose --profile test run --rm test

# locally
pytest tests/ -v
```

---

## Project structure

```
app/
├── main.py              # entry point
├── config.py            # settings loaded from .env
├── bot/
│   ├── handlers/        # message and button handlers
│   ├── keyboards/       # reply and inline keyboards
│   ├── router.py        # router registration
│   └── states.py        # FSM states
├── database/
│   ├── models.py        # ORM models
│   ├── crud.py          # database operations
│   └── session.py       # async session setup
├── parser/
│   └── shipping.py      # lubeavto API client
└── scheduler/
    └── tasks.py         # scheduled status checks
```

---

## Environment variables

| Variable | Required | Default | Description |
|----------|:--------:|---------|-------------|
| `BOT_TOKEN` | ✅ | — | Token from @BotFather |
| `DATABASE_URL` | | `sqlite+aiosqlite:///./data/bot.db` | Database connection URL |
| `TIMEZONE` | | `Europe/Kiev` | Timezone for the scheduler |
