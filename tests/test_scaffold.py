import httpx
import pytest
from typer.testing import CliRunner

from backend.app.cli import app as cli
from backend.app.main import create_app


@pytest.mark.asyncio
async def test_health_endpoint():
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(503))
    ) as ollama:
        transport = httpx.ASGITransport(app=create_app(ollama_client=ollama))
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"


def test_cli_lists_serve_command():
    result = CliRunner().invoke(cli, ["--help"])
    assert result.exit_code == 0
    assert "serve" in result.stdout
