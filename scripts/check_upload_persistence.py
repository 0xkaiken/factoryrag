import subprocess
import sys
from pathlib import Path
from time import monotonic, sleep
from uuid import uuid4

import httpx

ROOT = Path(__file__).resolve().parents[1]


def compose(*args: str) -> bytes:
    return subprocess.check_output(["docker", "compose", *args], cwd=ROOT)


def wait_for_backend(client: httpx.Client) -> None:
    deadline = monotonic() + 60
    while monotonic() < deadline:
        try:
            if client.get("/api/health", timeout=2).is_success:
                return
        except httpx.TransportError:
            pass
        sleep(1)
    raise RuntimeError("Backend did not become ready after recreation")


def main() -> None:
    tag = uuid4().hex
    filename = f"upload-smoke-{tag}.md"
    content = f"# Persistence check\n\nTemporary upload {tag}.\n".encode()
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=180) as client:
        before = compose("ps", "-q", "backend").strip()
        if not before:
            raise RuntimeError("Start the Compose backend and its dependencies first")
        uploaded = client.post("/api/documents/upload", files={"file": (filename, content)})
        upload = uploaded.raise_for_status().json()
        document_path = f"/api/documents/{upload['document_id']}"
        try:
            compose("up", "-d", "--no-deps", "--force-recreate", "backend")
            wait_for_backend(client)
            after = compose("ps", "-q", "backend").strip()
            if not after or after == before:
                raise RuntimeError("Compose did not replace the backend container")
            saved = compose(
                "exec", "-T", "backend", "cat", f"data/uploads/{filename}"
            )
            if saved != content:
                raise RuntimeError(f"Original bytes did not survive recreation: {filename}")
            reindexed = client.post("/api/documents/reindex").raise_for_status().json()
            if not any(
                result["document_id"] == upload["document_id"]
                and result["filename"] == filename
                and result["chunk_count"] > 0
                and not result["skipped"]
                for result in reindexed["documents"]
            ):
                raise RuntimeError(f"Reindex did not process the persisted file: {filename}")
            print("Backend was recreated; original upload bytes and reindex verified.")
        finally:
            try:
                client.delete(document_path).raise_for_status()
            except httpx.HTTPError as error:
                print(f"Could not remove smoke document {filename}: {error}", file=sys.stderr)


if __name__ == "__main__":
    main()
