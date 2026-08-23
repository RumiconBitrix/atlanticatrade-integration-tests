# Pact — инструкция

Один способ запуска: скрипт **`./scripts/pact-run.sh`** в этом репозитории.

Он поднимает Broker + IT, публикует контракты из frontend/auth/user в Broker и прогоняет live provider verify (auth, user, content).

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
git clone -b tests git@github.com:RumiconBitrix/atlantictrade-content-service.git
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
PACT_CONTENT_DIR=/home/YOU/atlantica/atlantictrade-content-service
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
| 1 | `pact-stack-up` — Broker `:9292` + gateway `:83` + сервисы (включая content) |
| 2 | frontend: `test:pact` → `pact:publish` |
| 3 | auth + user: `pact-publish-consumer.sh` (message-контракты) |
| 4 | auth + user + content: `pact-verify.sh` (чтение из Broker, удар в live gateway) |
| 5 | keep stack / `pact-stack-down` |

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
| `PACT_FRONTEND_DIR` / `PACT_AUTH_DIR` / `PACT_USER_DIR` / `PACT_CONTENT_DIR` | Пути к checkout (обязательны для `pact-run.sh`) |
| `GATEWAY_URL` | Live gateway |
| `PACT_BROKER_BASE_URL` | Broker |
| `PACT_BRANCH` | Ветка контрактов (default `tests`) |
| `PACT_CONSUMER_VERSION` / `PACT_PROVIDER_VERSION` | Версии publish/verify |
| `PACT_KEEP_STACK=1` | Не гасить стек в конце |
| `PACT_SKIP_STACK=1` | Не поднимать/гасить стек |

На CI — тот же `pact-run.sh` с путями workspace job'а, либо те же шаги 2–4 отдельными jobs при уже поднятом стеке (`PACT_SKIP_STACK=1`).

---

## Версионирование и breaking changes

Единый источник правды по контрактам — этот файл. В README сервисов — только ссылки сюда.

### HTTP-контракты (frontend → gateway)

| Переменная | Когда | Дефолт |
|------------|-------|--------|
| `PACT_CONSUMER_VERSION` | publish consumer (frontend) | `git rev-parse --short HEAD` или timestamp в `pact-run.sh` |
| `PACT_PROVIDER_VERSION` | provider verify (auth, user, content) | как consumer или `git rev-parse --short HEAD` |
| `PACT_BRANCH` | ветка контрактов в Broker | `tests` (на main — `main`) |

**Правила:**

- Broker хранит историю версий — **не перезаписывайте** уже опубликованную `PACT_CONSUMER_VERSION` другим содержимым pact JSON. Каждый publish — новая версия.
- Ветка `tests` — рабочая; `main` — после merge стабильных контрактов.
- Provider verify всегда читает контракты **из Broker**, не из локальных JSON.

### Message-контракты (RabbitMQ)

- Актуальные схемы и pact interactions — **только v1.0.0** (`atlanticatrade-rabbitmq-schemas`, `version: "1.0.0"` в теле, routing key `*.1.0.0`).
- Каталоги `v2/` в `rabbitmq-schemas` (`rpc/auth_service/v2`, `events/auth_service/v2`) — **пустые placeholder'ы**. Не публикуйте pact и не контрактуйте v2, пока там нет реальных схем.

### Процесс breaking change

1. **Добавить v2** — схемы в `rabbitmq-schemas`, новые pact interactions с `version: "2.0.0"` и routing keys `*.2.0.0` (или новый `event_type`, если меняется семантика).
2. **Оставить v1** опубликованным в Broker; пометить v1 как deprecated (см. ниже).
3. **Provider** обслуживает **обе** версии, пока все consumers не мигрируют.
4. **Удалить v1** из кода и снять deprecated-контракты из Broker только после подтверждённой миграции.

**Пометить v1 deprecated в Broker** (после публикации v2):

```bash
# UI: Pact Broker → consumer version → Tags → deprecated
# или CLI (пример для message consumer):
docker run --rm --network host pactfoundation/pact-cli:latest \
  create-version-tag \
  --pacticipant authentication-service \
  --version "<v1-consumer-version>" \
  --tag deprecated \
  --broker-base-url="$PACT_BROKER_BASE_URL" \
  --broker-username="$PACT_BROKER_USERNAME" \
  --broker-password="$PACT_BROKER_PASSWORD"
```

Can-i-deploy и CI должны смотреть на **не-deprecated** версии consumer'ов.

### Замороженная особенность v1 (не «чинить» в одиночку)

RPC `check_user_login_credentials`: в **теле** сообщения `event_type` = `rpc.user.check_user_login_credintials` (опечатка), в **routing key** и `x-event-type` — `rpc.user.check_user_login_credentials` (правильно). Зафиксировано в схеме v1 и pact-тестах.

Исправление — только скоординированно: новая схема v2 + сервисы + новые pact interactions. В v1 контракты не менять.

### HTTP write-контракты (admin)

Frontend pact покрывает read и write user-service (PUT/DELETE users, avatar, POST/PUT/DELETE roles). Ограничения:

- Provider state: логин под **admin** с `is_admin: true` в JWT.
- `CanWrite` / `CanRead` в user-service пропускают admin через `is_admin` bypass — без этого verify write падает с 403.
- Non-admin write-сценарии (role-based `Access.WRITE`) в контракты пока не входят — отдельный scope.
- Смена пароля другого пользователя (self-only) в pact не контрактуется.
- В provider state удаление по identity может идти через SQL (`gateway_helpers.delete_users_by_identity`) как fallback; HTTP DELETE для admin работает.
