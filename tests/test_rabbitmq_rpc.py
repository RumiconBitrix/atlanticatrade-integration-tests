import pytest
from atlanticatrade_rabbitmq_schemas.rpc.auth_service.v1.schema import (
    CheckUserLoginCredintialsRequestV1,
)

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_rpc_check_user_login_credentials(rpc_client):
    request = CheckUserLoginCredintialsRequestV1(
        username="admin",
        password="password",
    )
    response = await rpc_client.call(
        service="user",
        method="check_user_login_credentials",
        version="1.0.0",
        request=request,
        timeout=30.0,
    )

    assert response.get("found") is True
    assert response.get("username") == "admin"
