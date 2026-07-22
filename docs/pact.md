# Pact (Phase 4) — только live-режим

Один режим: consumer на фронте, provider verify против **реального** gateway + auth/user из IT compose. Заглушек нет.

## Компоненты

| Компонент | Где |
|-----------|-----|
| IT stack + Gateway | `docker-compose.yml` (`GATEWAY_URL=http://localhost:83`) |
| Pact Broker | `docker-compose.pact.yml` (`http://localhost:9292`) |
| HTTP consumer | `atlintic-trade-frontend` (`npm run test:pact`) |
| HTTP / message providers | `authentication-service`, `user-service` (`./scripts/pact-verify.sh`) |

## Полный прогон

```bash
# 1. Broker + IT (реальные сервисы)
cp .env.example .env   # если ещё нет
cp .env.pact.example .env.pact
./scripts/pact-stack-up.sh

# 2. Frontend consumer + publish
cd ../atlintic-trade-frontend
npm run test:pact
npm run pact:publish

# 3. Provider verify (требует живой gateway)
cd ../atlantictrade-authentication-service
export GATEWAY_URL=http://localhost:83
./scripts/pact-verify.sh

cd ../atlanticatrade-user-service
export GATEWAY_URL=http://localhost:83
./scripts/pact-verify.sh

# 4. Снести стек
cd ../atlanticatrade-integration-tests
./scripts/pact-stack-down.sh
```

Seed IT: пользователь `admin` / `password`.

Если gateway не поднят, `pact-verify.sh` завершится с ошибкой (fallback на stub нет).

## Версии и deprecated

- Consumer version / branch: `0.1.0` / `tests` (см. `pact:publish`).
- RabbitMQ schemas: `1.0.0`. Пустые `v2/` не контрактируются.
- Breaking v2: новый pact + tag `deprecated` на v1 в Broker UI.
