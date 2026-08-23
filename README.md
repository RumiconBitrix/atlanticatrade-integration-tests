# Интеграционные тесты Atlantica Trade

Автономный репозиторий: поднимает стек микросервисов через Docker Compose, гоняет HTTP smoke-тесты через api-gateway и гасит контейнеры.

## Модель для CI (пустой сервер)

```text
clone this repo
→ ensure Docker + SSH agent (GitHub) for image builds
→ cp .env.example .env   # or provide .env
→ pip install -r requirements.txt
→ pytest                 # up --build → tests → down -v
```

## Требования

- Docker / Docker Compose v2
- Python 3.12+
- SSH-ключ с доступом к `RumiconBitrix/*` (для `docker compose build` из git)
- `DOCKER_BUILDKIT=1` (обычно по умолчанию)

## Быстрый старт

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
./scripts/test.sh
```

`pytest-docker` в session:

1. `docker compose down -v`
2. `docker compose up --build --wait`
3. тесты против `http://localhost:83`
4. `docker compose down -v`

## Структура

```
.
├── docker-compose.yml      # стек IT (self-contained)
├── .env.example
├── configs/                # rabbitmq.conf для брокера
├── scripts/test.sh
├── requirements.txt
├── pytest.ini
└── tests/
    ├── conftest.py
    ├── test_health.py
    ├── test_auth_flow.py
    ├── test_users_flow.py
    ├── test_content_flow.py
    ├── test_rabbitmq_events.py
    └── test_rabbitmq_rpc.py
```

## Переменные

| Env | Default | Назначение |
|-----|---------|------------|
| `GATEWAY_URL` | `http://localhost:83` | Base URL gateway |
| `INTEGRATION_SKIP_DOCKER` | unset | `1` — не поднимать compose (уже есть стек) |
| `RABBITMQ_HOST` | `localhost` | AMQP host (с хоста к compose) |
| `RABBITMQ_AMQP_PORT` / `RABBITMQ_PORT` | `5672` | AMQP port |
| `RABBITMQ_USER` | `guest` | AMQP user |
| `RABBITMQ_PASSWORD` | `guest` | AMQP password |
| `RABBITMQ_VHOST` | `/` | AMQP vhost |

## RabbitMQ integration tests

Проверяют messaging на живом IT compose:

- `test_rabbitmq_events.py` — подписка на `auth.user_logged_in` **до** login через gateway, затем assert события с `user_id`
- `test_rabbitmq_rpc.py` — RPC smoke `user.check_user_login_credentials` для `admin` / `password`

Требуют RabbitMQ на `localhost:5672` (guest/guest, vhost `/`) и поднятый auth + user-service.

Для локального monorepo (если `git+ssh` в `requirements.txt` медленный):

```bash
pip install -e ../rabbirmq/atlanticatrade-rabbitmq-schemas -e ../rabbirmq/atlanticatrade-rabbitmq-client
```

```bash
# только RMQ IT (стек уже поднят)
INTEGRATION_SKIP_DOCKER=1 pytest tests/test_rabbitmq_events.py tests/test_rabbitmq_rpc.py

# полный цикл compose + RMQ IT
pytest tests/test_rabbitmq_events.py tests/test_rabbitmq_rpc.py
```

Compose читает `.env` (Postgres credentials для `user-service` / `user-database`).

Build refs сервисов задаются в `docker-compose.yml` (`#tests` для auth/user, `#main` для gateway) — обновляйте при смене релизных веток.

## Ручной стек (отладка)

```bash
cp .env.example .env
docker compose up --build -d
docker compose ps
pytest
docker compose down -v
```

## Pact (контракты, Phase 4)

Полный прогон одной командой — см. [docs/pact.md](docs/pact.md) (версионирование, deprecated, v2 — там же):

```bash
cp -n .env.pact.example .env.pact   # прописать PACT_*_DIR
./scripts/pact-run.sh
```

## Troubleshooting

- **SSH build failed** — `ssh-add -l`, доступ к GitHub, `DOCKER_BUILDKIT=1`.
- **Port already allocated** — остановите другой стек на 83/8000/8001/8004/5672/6379/5433/5436/27717.
- **Gateway not ready** — смотрите `docker compose logs auth-service user-service content-service api-gateway`; timeout ожидания 300s.
- **Missing .env** — `cp .env.example .env`.
