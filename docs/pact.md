# Pact — инструкция

Один способ запуска: скрипт **`./scripts/pact-run.sh`** в этом репозитории.

Он поднимает Broker + IT, публикует контракты из frontend/auth/user в Broker и прогоняет live provider verify.

---

## Что нужно на сервере

- Docker + Compose, SSH-доступ к GitHub (сборка образов IT)
- Node.js, npm
- Python 3.12+
- Свободные порты: `83`, `9292` и порты из `.env` IT-стека

---

## Первый запуск на пустой машине

### 1. Клонировать ветку `tests`

```bash
mkdir -p ~/atlantica && cd ~/atlantica

git clone -b tests git@github.com:RumiconBitrix/atlanticatrade-integration-tests.git
git clone -b tests git@github.com:RumiconBitrix/atlintic-trade-frontend.git
git clone -b tests git@github.com:RumiconBitrix/atlantictrade-authentication-service.git
git clone -b tests git@github.com:RumiconBitrix/atlanticatrade-user-service.git
```

### 2. Указать пути к репо

```bash
cd ~/atlantica/atlanticatrade-integration-tests
cp -n .env.example .env
cp -n .env.pact.example .env.pact
```

В `.env.pact` раскомментируйте и пропишите **абсолютные** пути:

```bash
PACT_FRONTEND_DIR=/home/YOU/atlantica/atlintic-trade-frontend
PACT_AUTH_DIR=/home/YOU/atlantica/atlantictrade-authentication-service
PACT_USER_DIR=/home/YOU/atlantica/atlanticatrade-user-service
```

Остальное (`GATEWAY_URL`, Broker) уже с дефолтами для локального стека.

### 3. Запустить

```bash
./scripts/pact-run.sh
```

Готово. В конце стек гасится сам.

Оставить стек: `PACT_KEEP_STACK=1 ./scripts/pact-run.sh`  
Стек уже поднят: `PACT_SKIP_STACK=1 ./scripts/pact-run.sh`

---

## Что делает скрипт

| Шаг | Действие |
|-----|----------|
| 1 | `pact-stack-up` — Broker `:9292` + gateway `:83` + сервисы |
| 2 | frontend: `test:pact` → `pact:publish` |
| 3 | auth + user: `pact-publish-consumer.sh` (message-контракты) |
| 4 | auth + user: `pact-verify.sh` (чтение из Broker, удар в live gateway) |
| 5 | `pact-stack-down` (если не `PACT_KEEP_STACK`) |

Контракты для verify всегда из Broker. Соседние папки нужны только чтобы скрипт знал, **где лежат** репозитории (`PACT_*_DIR`).

---

## Проверки вручную

```bash
curl -sf http://localhost:83/health
curl -sf -u pact:pact http://localhost:9292/diagnostic/status/heartbeat
```

Broker UI: http://localhost:9292  

Basic Auth: `pact` / `pact` (см. `PACT_BROKER_BASIC_AUTH_*` в `docker-compose.pact.yml`).

---

## Env

| Переменная | Назначение |
|------------|------------|
| `PACT_FRONTEND_DIR` / `PACT_AUTH_DIR` / `PACT_USER_DIR` | Пути к checkout (обязательны для `pact-run.sh`) |
| `GATEWAY_URL` | Live gateway |
| `PACT_BROKER_BASE_URL` | Broker |
| `PACT_BRANCH` | Ветка контрактов (default `tests`) |
| `PACT_CONSUMER_VERSION` / `PACT_PROVIDER_VERSION` | Версии publish/verify |
| `PACT_KEEP_STACK=1` | Не гасить стек в конце |
| `PACT_SKIP_STACK=1` | Не поднимать/гасить стек |

На CI — тот же `pact-run.sh` с путями workspace job’а, либо те же шаги 2–4 отдельными jobs при уже поднятом стеке (`PACT_SKIP_STACK=1`).
