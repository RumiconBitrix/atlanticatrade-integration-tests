import asyncio
import time

import pytest
from atlanticatrade_rabbitmq_client import EventSubscriber
from atlanticatrade_rabbitmq_schemas.events.auth_service.v1.schema import (
    UserLoggedInEventV1,
)
from atlanticatrade_rabbitmq_schemas.versioning import VersionedSchema

pytestmark = pytest.mark.integration

EVENT_WAIT_TIMEOUT = 10.0
CONSUMER_READY_TIMEOUT = 10.0
CONSUMER_POLL_INTERVAL = 0.05


async def _wait_until_consuming(subscriber: EventSubscriber, timeout: float) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if subscriber._consuming:
            return
        await asyncio.sleep(CONSUMER_POLL_INTERVAL)
    pytest.fail(f"EventSubscriber did not start consuming within {timeout}s")


async def _stop_subscriber(
    subscriber: EventSubscriber,
    consume_task: asyncio.Task,
) -> None:
    await subscriber.stop_consuming()
    consume_task.cancel()
    try:
        await consume_task
    except asyncio.CancelledError:
        pass


@pytest.mark.asyncio
async def test_auth_user_logged_in_event_published_on_login(
    http_client,
    rabbitmq_client_config,
    rabbitmq_connection_manager,
):
    received: asyncio.Queue[UserLoggedInEventV1] = asyncio.Queue()
    schema_registry = {"auth.user_logged_in": UserLoggedInEventV1}
    subscriber = EventSubscriber(
        rabbitmq_client_config,
        schema_registry=schema_registry,
        connection_manager=rabbitmq_connection_manager,
    )

    async def handler(event: VersionedSchema) -> None:
        await received.put(event)

    subscriber.subscribe("auth.user_logged_in", handler, version="1.0.0")

    consume_task = asyncio.create_task(subscriber.start_consuming(prefetch_count=1))
    try:
        await _wait_until_consuming(subscriber, CONSUMER_READY_TIMEOUT)

        login_response = await asyncio.to_thread(
            http_client.post,
            "/api/auth/login",
            json={"username": "admin", "password": "password"},
        )
        if login_response.status_code != 200:
            pytest.fail(
                f"Login failed: status={login_response.status_code}, "
                f"body={login_response.text}"
            )
        tokens = login_response.json()

        event = await asyncio.wait_for(received.get(), timeout=EVENT_WAIT_TIMEOUT)

        me_response = await asyncio.to_thread(
            http_client.get,
            "/api/auth/me",
            headers={"Authorization": f"Bearer {tokens['access-token']}"},
        )
        assert me_response.status_code == 200
        expected_user_id = me_response.json()["id"]

        assert event.user_id == expected_user_id
        assert event.event_type == "auth.user_logged_in"
        assert event.version == "1.0.0"
    finally:
        await _stop_subscriber(subscriber, consume_task)
