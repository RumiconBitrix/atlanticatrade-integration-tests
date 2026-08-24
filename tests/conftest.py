import os
import time
from pathlib import Path

import httpx
import pytest
from atlanticatrade_rabbitmq_client import ClientConfig, ConnectionManager, RPCClient

DEFAULT_RABBITMQ_HOST = "localhost"
DEFAULT_RABBITMQ_PORT = 5672
DEFAULT_RABBITMQ_USER = "guest"
DEFAULT_RABBITMQ_PASSWORD = "guest"
DEFAULT_RABBITMQ_VHOST = "/"

INTEGRATION_TESTS_ROOT = Path(__file__).resolve().parent.parent
COMPOSE_FILE = INTEGRATION_TESTS_ROOT / "docker-compose.yml"
DEFAULT_GATEWAY_URL = "http://localhost:83"
STARTUP_TIMEOUT = 300.0
STARTUP_PAUSE = 2.0
RATE_LIMIT_RETRY_ATTEMPTS = 8
RATE_LIMIT_RETRY_BACKOFF = 1.0


@pytest.fixture(scope="session")
def docker_compose_file() -> str:
    return str(COMPOSE_FILE)


@pytest.fixture(scope="session")
def docker_compose_project_name() -> str:
    return "atlantictrade-it"


@pytest.fixture(scope="session")
def docker_compose_command() -> str:
    return f'docker compose --project-directory "{INTEGRATION_TESTS_ROOT}"'


@pytest.fixture(scope="session")
def docker_setup():
    return ["down -v", "up --build --wait"]


@pytest.fixture(scope="session")
def docker_cleanup():
    return ["down -v"]


def _skip_docker() -> bool:
    return os.environ.get("INTEGRATION_SKIP_DOCKER", "").lower() in ("1", "true", "yes")


def post_with_retry(client: httpx.Client, url: str, **kwargs) -> httpx.Response:
    response = client.post(url, **kwargs)
    for attempt in range(1, RATE_LIMIT_RETRY_ATTEMPTS):
        if response.status_code != 503:
            return response
        time.sleep(RATE_LIMIT_RETRY_BACKOFF * attempt)
        response = client.post(url, **kwargs)
    return response


_session_auth_tokens: dict[str, str] | None = None


def _wait_for_gateway(base_url: str) -> None:
    global _session_auth_tokens
    deadline = time.monotonic() + STARTUP_TIMEOUT

    while time.monotonic() < deadline:
        try:
            health = httpx.get(f"{base_url}/health", timeout=5.0)
            if health.status_code == 200:
                login = httpx.post(
                    f"{base_url}/api/auth/login",
                    json={"username": "admin", "password": "password"},
                    timeout=5.0,
                )
                if login.status_code == 200:
                    content = httpx.get(f"{base_url}/api/content/health", timeout=5.0)
                    if content.status_code != 200:
                        time.sleep(STARTUP_PAUSE)
                        continue
                    call_center = httpx.get(
                        f"{base_url}/api/call-center/health", timeout=5.0
                    )
                    if call_center.status_code != 200:
                        time.sleep(STARTUP_PAUSE)
                        continue
                    data = login.json()
                    _session_auth_tokens = {
                        "access_token": data["access-token"],
                        "refresh_token": data["refresh-token"],
                    }
                    return
        except httpx.HTTPError:
            pass
        time.sleep(STARTUP_PAUSE)

    pytest.fail(f"Gateway not ready at {base_url} within {STARTUP_TIMEOUT}s")


@pytest.fixture(scope="session")
def gateway_url(request) -> str:
    base_url = os.environ.get("GATEWAY_URL", DEFAULT_GATEWAY_URL).rstrip("/")
    if not _skip_docker():
        if not COMPOSE_FILE.is_file():
            pytest.fail(f"Compose file not found: {COMPOSE_FILE}")
        env_file = INTEGRATION_TESTS_ROOT / ".env"
        if not env_file.is_file():
            pytest.fail(
                f"Missing {env_file}; copy .env.example to .env before running tests"
            )
        request.getfixturevalue("docker_services")
    _wait_for_gateway(base_url)
    return base_url


@pytest.fixture(scope="session")
def http_client(gateway_url: str):
    with httpx.Client(base_url=gateway_url, timeout=30.0) as client:
        yield client


def _rabbitmq_port() -> int:
    raw = os.environ.get("RABBITMQ_AMQP_PORT") or os.environ.get(
        "RABBITMQ_PORT", str(DEFAULT_RABBITMQ_PORT)
    )
    return int(raw)


@pytest.fixture(scope="session")
def rabbitmq_client_config() -> ClientConfig:
    return ClientConfig(
        host=os.environ.get("RABBITMQ_HOST", DEFAULT_RABBITMQ_HOST),
        port=_rabbitmq_port(),
        username=os.environ.get("RABBITMQ_USER", DEFAULT_RABBITMQ_USER),
        password=os.environ.get("RABBITMQ_PASSWORD", DEFAULT_RABBITMQ_PASSWORD),
        virtual_host=os.environ.get("RABBITMQ_VHOST", DEFAULT_RABBITMQ_VHOST),
        exchange_name="events",
    )


@pytest.fixture
async def rabbitmq_connection_manager(rabbitmq_client_config: ClientConfig):
    manager = ConnectionManager(rabbitmq_client_config)
    await manager.connect()
    try:
        yield manager
    finally:
        await manager.close()


@pytest.fixture
async def rpc_client(rabbitmq_client_config: ClientConfig):
    client = RPCClient(rabbitmq_client_config)
    try:
        await client.connection_manager.connect()
        await client._consume_connection_manager.connect()
        yield client
    finally:
        await client.close()


@pytest.fixture(scope="session")
def auth_tokens(gateway_url: str) -> dict[str, str]:
    if _session_auth_tokens is not None:
        return _session_auth_tokens
    response = httpx.post(
        f"{gateway_url}/api/auth/login",
        json={"username": "admin", "password": "password"},
        timeout=30.0,
    )
    response.raise_for_status()
    data = response.json()
    return {
        "access_token": data["access-token"],
        "refresh_token": data["refresh-token"],
    }
