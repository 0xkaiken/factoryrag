from contextlib import nullcontext
from unittest.mock import Mock

import httpx
import pytest
from typer.testing import CliRunner

from backend.app import cli as commands
from backend.app.cli import app as cli
from backend.app.ingestion.pipeline import IngestFailure, IngestResult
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


def test_cli_ingest_exits_nonzero_after_reporting_batch_failures(tmp_path, monkeypatch):
    pool = Mock()
    pool.connection.return_value = nullcontext()
    monkeypatch.setattr(commands, "create_pool", Mock(return_value=nullcontext(pool)))
    monkeypatch.setattr(
        commands,
        "ingest_directory",
        Mock(return_value=[
            IngestFailure("scan.pdf", "PDF exceeds the OCR page limit (1)", 1),
            IngestResult(1, "later.md", 2, False),
        ]),
    )
    result = CliRunner().invoke(cli, ["ingest", "--path", str(tmp_path)], color=False)
    assert result.exit_code == 1
    assert "scan.pdf" in result.stdout and "OCR page limit (1)" in result.stdout
    assert "later.md" in result.stdout
