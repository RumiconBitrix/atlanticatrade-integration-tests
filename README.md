# Интеграционные тесты Atlantica Trade

Автономный репозиторий: поднимает стек микросервисов через Docker Compose, гоняет HTTP smoke-тесты через api-gateway и гасит контейнеры. **Не зависит** от checkout `atlanticatrade-deploy` рядом.

Это не lib-тесты RabbitMQ (`atlanticatrade-rabbitmq-tests`) и не unit-тесты сервисов.

## Модель для CI (пустой сервер)

```text
clone this repo
→ ensure Docker + SSH agent (GitHub) for image builds
→ cp .env.example .env   # or provide .env
→ pip install -r requirements.txt
→ pytest                 # up --build → tests → down -v
```

Sibling-репозитории на диске не нужны. Образы `auth-service`, `user-service`, `api-gateway` собираются из Git по SSH (`build.context` в `docker-compose.yml`).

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
    └── test_users_flow.py
```

## Переменные

| Env | Default | Назначение |
|-----|---------|------------|
| `GATEWAY_URL` | `http://localhost:83` | Base URL gateway |
| `INTEGRATION_SKIP_DOCKER` | unset | `1` — не поднимать compose (уже есть стек) |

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

## Отличия от других репо

| Репо | Роль |
|------|------|
| `atlanticatrade-integration-tests` | IT сервисов end-to-end через gateway |
| `atlanticatrade-rabbitmq-tests` | lib-тесты client/schemas на dedicated RabbitMQ |
| `atlanticatrade-deploy` | локальный/прод deploy, не нужен для IT CI |

## Troubleshooting

- **SSH build failed** — `ssh-add -l`, доступ к GitHub, `DOCKER_BUILDKIT=1`.
- **Port already allocated** — остановите другой стек на 83/8000/8001/5672/6379/5433/27717.
- **Gateway not ready** — смотрите `docker compose logs auth-service user-service api-gateway`; timeout ожидания 300s.
- **Missing .env** — `cp .env.example .env`.
