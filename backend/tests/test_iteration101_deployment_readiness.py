"""
Iteration 101 deployment-readiness checks.
- Public endpoint/frontend static readiness
- Runtime bootstrap script contract checks
- Static server explicit-port behavior
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
from dotenv import dotenv_values
from readiness import StartupReadiness
import server


BASE_URL = dotenv_values("/app/frontend/.env").get("REACT_APP_BACKEND_URL", "").rstrip("/")
REPO_FRONTEND = Path("/app/frontend")
PREPARE_RUNTIME = REPO_FRONTEND / "scripts" / "prepare-runtime.mjs"
STATIC_SERVER = REPO_FRONTEND / "scripts" / "static_server.mjs"


def _must_base_url() -> str:
    if not BASE_URL:
        pytest.skip("REACT_APP_BACKEND_URL missing in /app/frontend/.env")
    return BASE_URL


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    merged_env = os.environ.copy()
    if env:
        merged_env.update(env)
    return subprocess.run(cmd, cwd=str(cwd), env=merged_env, capture_output=True, text=True)


def _fixture_frontend(tmp_path: Path) -> Path:
    root = tmp_path / "frontend_fixture"
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy2(PREPARE_RUNTIME, root / "scripts" / "prepare-runtime.mjs")
    shutil.copy2(STATIC_SERVER, root / "scripts" / "static_server.mjs")
    return root


def _write_fake_yarn(bin_dir: Path) -> None:
    bin_dir.mkdir(parents=True, exist_ok=True)
    fake = bin_dir / "yarn"
    fake.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "test \"${1:-}\" = \"build\" || exit 9\n"
        "mkdir -p build/static/js build/static/css\n"
        "cat > build/index.html <<'EOF'\n"
        "<!doctype html><html><head><script src=\"/env-config.js\"></script><link rel=\"stylesheet\" href=\"/static/css/main.aaaaaaaa.css\"></head><body><div id=\"root\"></div><script src=\"/static/js/main.aaaaaaaa.js\"></script></body></html>\n"
        "EOF\n"
        "echo 'console.log(\"ok\")' > build/static/js/main.aaaaaaaa.js\n"
        "echo 'body{margin:0}' > build/static/css/main.aaaaaaaa.css\n"
        "cat > build/asset-manifest.json <<'EOF'\n"
        "{\"files\":{\"main.js\":\"/static/js/main.aaaaaaaa.js\",\"main.css\":\"/static/css/main.aaaaaaaa.css\"},\"entrypoints\":[\"static/js/main.aaaaaaaa.js\",\"static/css/main.aaaaaaaa.css\"]}\n"
        "EOF\n"
        "echo built > .fake_yarn_called\n"
    )
    fake.chmod(0o755)


class TestPublicReadiness:
    """Public URL + API readiness checks."""

    def test_root_health_livez_readyz(self):
        base = _must_base_url()
        root = requests.get(f"{base}/", timeout=25)
        assert root.status_code == 200
        assert "text/html" in root.headers.get("content-type", "")

        health = requests.get(f"{base}/api/health", timeout=25)
        assert health.status_code == 200
        body = health.json()
        assert body.get("status") == "healthy"
        assert body.get("db") == "connected"

        livez = requests.get(f"{base}/api/livez", timeout=25)
        assert livez.status_code == 200
        assert livez.json().get("alive") is True

        ready = requests.get(f"{base}/api/readyz", timeout=25)
        assert ready.status_code == 200, ready.text
        ready_json = ready.json()
        assert ready_json.get("ready") is True

    def test_runtime_config_asset_manifest_and_static_assets(self):
        base = _must_base_url()

        cfg = requests.get(f"{base}/env-config.js", timeout=25)
        assert cfg.status_code == 200
        assert "window.__RUNTIME_CONFIG__" in cfg.text
        m = re.search(r"REACT_APP_BACKEND_URL\":\"([^\"]+)\"", cfg.text)
        assert m, "env-config.js must contain REACT_APP_BACKEND_URL"
        runtime_url = m.group(1)
        assert runtime_url.startswith(("http://", "https://"))
        assert "@" not in runtime_url

        manifest_res = requests.get(f"{base}/asset-manifest.json", timeout=25)
        assert manifest_res.status_code == 200
        manifest = manifest_res.json()
        assert "files" in manifest and "entrypoints" in manifest
        assert manifest["entrypoints"], "entrypoints should not be empty"

        main_js = manifest["files"].get("main.js")
        main_css = manifest["files"].get("main.css")
        assert isinstance(main_js, str) and main_js.startswith("/static/js/")
        assert isinstance(main_css, str) and main_css.startswith("/static/css/")

        js = requests.get(f"{base}{main_js}", timeout=25)
        assert js.status_code == 200
        assert "javascript" in js.headers.get("content-type", "")

        css = requests.get(f"{base}{main_css}", timeout=25)
        assert css.status_code == 200
        assert "text/css" in css.headers.get("content-type", "")

    def test_spa_refresh_route_returns_index(self):
        base = _must_base_url()
        resp = requests.get(f"{base}/dashboard", timeout=25)
        assert resp.status_code == 200
        assert "text/html" in resp.headers.get("content-type", "")
        assert "<div id=\"root\">" in resp.text or "id=\"root\"" in resp.text

    def test_login_and_read_only_dashboard_api(self):
        base = _must_base_url()
        login = requests.post(
            f"{base}/api/auth/login",
            json={"company_code": "GC0001", "phone": "9000000108"},
            timeout=25,
        )
        assert login.status_code == 200
        data = login.json()
        token = data.get("token")
        assert isinstance(token, str) and len(token) > 20

        me = requests.get(
            f"{base}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=25,
        )
        assert me.status_code == 200
        me_json = me.json()
        assert "user" in me_json and "company" in me_json

        dash = requests.get(
            f"{base}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {token}"},
            timeout=25,
        )
        assert dash.status_code == 200
        dash_json = dash.json()
        assert "period" in dash_json


class TestPrepareRuntimeScript:
    """prepare-runtime.mjs contract checks in isolated fixtures."""

    def test_fails_when_public_url_missing(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        proc = _run(["node", "scripts/prepare-runtime.mjs"], cwd=root)
        assert proc.returncode != 0
        assert "REACT_APP_BACKEND_URL is required" in (proc.stderr + proc.stdout)

    def test_rejects_url_with_credentials(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        proc = _run(
            ["node", "scripts/prepare-runtime.mjs"],
            cwd=root,
            env={"REACT_APP_BACKEND_URL": "https://user:pass@example.com"},
        )
        assert proc.returncode != 0
        assert "without credentials" in (proc.stderr + proc.stdout)

    def test_builds_if_incomplete_and_writes_env_config(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        (root / "build").mkdir(parents=True, exist_ok=True)
        (root / "build" / "asset-manifest.json").write_text('{"files":{},"entrypoints":[]}')

        bin_dir = root / "bin"
        _write_fake_yarn(bin_dir)
        proc = _run(
            ["node", "scripts/prepare-runtime.mjs"],
            cwd=root,
            env={
                "REACT_APP_BACKEND_URL": "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com",
                "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
            },
        )
        assert proc.returncode == 0, proc.stderr
        assert (root / ".fake_yarn_called").exists(), "Should build when manifest is incomplete"
        env_cfg = (root / "build" / "env-config.js").read_text()
        assert "window.__RUNTIME_CONFIG__" in env_cfg
        assert "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com" in env_cfg

    def test_skips_rebuild_when_build_complete(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        (root / "build" / "static" / "js").mkdir(parents=True, exist_ok=True)
        (root / "build" / "static" / "css").mkdir(parents=True, exist_ok=True)
        (root / "build" / "index.html").write_text("<html><body><div id='root'></div></body></html>")
        (root / "build" / "static" / "js" / "main.aaaaaaaa.js").write_text("console.log('ok')")
        (root / "build" / "static" / "css" / "main.aaaaaaaa.css").write_text("body{}")
        (root / "build" / "asset-manifest.json").write_text(
            json.dumps(
                {
                    "files": {
                        "main.js": "/static/js/main.aaaaaaaa.js",
                        "main.css": "/static/css/main.aaaaaaaa.css",
                    },
                    "entrypoints": ["static/js/main.aaaaaaaa.js", "static/css/main.aaaaaaaa.css"],
                }
            )
        )

        bin_dir = root / "bin"
        _write_fake_yarn(bin_dir)
        proc = _run(
            ["node", "scripts/prepare-runtime.mjs"],
            cwd=root,
            env={
                "REACT_APP_BACKEND_URL": "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com",
                "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
            },
        )
        assert proc.returncode == 0, proc.stderr
        assert not (root / ".fake_yarn_called").exists(), "Should not rebuild when build is complete"

    def test_process_env_takes_priority_over_dotenv(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        (root / "build" / "static" / "js").mkdir(parents=True, exist_ok=True)
        (root / "build" / "index.html").write_text("<html><body><div id='root'></div></body></html>")
        (root / "build" / "static" / "js" / "main.aaaaaaaa.js").write_text("console.log('ok')")
        (root / "build" / "asset-manifest.json").write_text(
            json.dumps(
                {
                    "files": {"main.js": "/static/js/main.aaaaaaaa.js"},
                    "entrypoints": ["static/js/main.aaaaaaaa.js"],
                }
            )
        )
        (root / ".env").write_text("REACT_APP_BACKEND_URL=https://from-dotenv.example.com\n")

        proc = _run(
            ["node", "scripts/prepare-runtime.mjs"],
            cwd=root,
            env={"REACT_APP_BACKEND_URL": "https://from-env.example.com"},
        )
        assert proc.returncode == 0, proc.stderr
        env_cfg = (root / "build" / "env-config.js").read_text()
        assert "https://from-env.example.com" in env_cfg
        assert "from-dotenv.example.com" not in env_cfg


class TestStaticServerScript:
    """static_server.mjs contract checks."""

    def test_requires_explicit_valid_port(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        proc = _run(["node", "scripts/static_server.mjs", "--dir", "build"], cwd=root)
        assert proc.returncode != 0
        assert "explicit valid PORT" in (proc.stderr + proc.stdout)

    def test_serves_assets_and_spa_fallback_with_port(self, tmp_path: Path):
        root = _fixture_frontend(tmp_path)
        build = root / "build"
        (build / "static" / "js").mkdir(parents=True, exist_ok=True)
        (build / "index.html").write_text("<!doctype html><html><body><div id='root'></div></body></html>")
        (build / "static" / "js" / "main.12345678.js").write_text("console.log('ready')")

        port = _free_port()
        proc = subprocess.Popen(
            ["node", "scripts/static_server.mjs", "--dir", "build", "--port", str(port)],
            cwd=str(root),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            # brief startup wait
            time.sleep(0.8)
            base = f"http://127.0.0.1:{port}"
            asset = requests.get(f"{base}/static/js/main.12345678.js", timeout=10)
            assert asset.status_code == 200
            assert "javascript" in asset.headers.get("content-type", "")
            assert "immutable" in asset.headers.get("cache-control", "")

            spa = requests.get(f"{base}/dashboard", timeout=10)
            assert spa.status_code == 200
            assert "text/html" in spa.headers.get("content-type", "")
            assert "no-store" in spa.headers.get("cache-control", "")
        finally:
            proc.terminate()
            proc.wait(timeout=5)


# StartupReadiness unit/fault tests for deployment gate behavior
class _PingOkDB:
    async def command(self, cmd: str):
        assert cmd == "ping"
        return {"ok": 1}


class _PingErrorDB:
    async def command(self, cmd: str):
        raise RuntimeError("db down")


class _SlowPingDB:
    def __init__(self, delay: float):
        self.delay = delay

    async def command(self, cmd: str):
        await __import__("asyncio").sleep(self.delay)
        return {"ok": 1}


class TestStartupReadinessUnit:
    """Process-local readiness checks: no /tmp sentinel trust."""

    @pytest.mark.asyncio
    async def test_initial_state_is_warming_up_and_not_ready(self, tmp_path: Path):
        marker = Path("/tmp/erp_api_ready")
        marker.write_text("stale")
        try:
            readiness = StartupReadiness()
            state = await readiness.check(_PingOkDB())
            assert state == {"ready": False, "reason": "warming_up"}
        finally:
            marker.unlink(missing_ok=True)

    @pytest.mark.asyncio
    async def test_complete_with_healthy_ping_returns_ready_true(self):
        readiness = StartupReadiness()
        readiness.complete()
        state = await readiness.check(_PingOkDB())
        assert state == {"ready": True}

    @pytest.mark.asyncio
    async def test_db_exception_fails_closed_database_unavailable(self):
        readiness = StartupReadiness()
        readiness.complete()
        state = await readiness.check(_PingErrorDB())
        assert state == {"ready": False, "reason": "database_unavailable"}

    @pytest.mark.asyncio
    async def test_slow_ping_times_out_bounded_and_fails_closed(self):
        readiness = StartupReadiness(probe_timeout=0.05)
        readiness.complete()
        t0 = time.perf_counter()
        state = await readiness.check(_SlowPingDB(delay=0.25))
        elapsed = time.perf_counter() - t0
        assert state == {"ready": False, "reason": "database_unavailable"}
        assert elapsed < 0.20

    @pytest.mark.asyncio
    async def test_db_recovery_works_after_failure(self):
        readiness = StartupReadiness()
        readiness.complete()
        first = await readiness.check(_PingErrorDB())
        second = await readiness.check(_PingOkDB())
        assert first == {"ready": False, "reason": "database_unavailable"}
        assert second == {"ready": True}

    @pytest.mark.asyncio
    async def test_failed_startup_and_shutdown_remain_not_ready(self):
        readiness = StartupReadiness()
        readiness.failed()
        failed_state = await readiness.check(_PingOkDB())
        readiness.stopping()
        stop_state = await readiness.check(_PingOkDB())
        assert failed_state == {"ready": False, "reason": "startup_failed"}
        assert stop_state == {"ready": False, "reason": "shutting_down"}

    @pytest.mark.asyncio
    async def test_state_is_independent_per_worker_instance(self):
        worker_a = StartupReadiness()
        worker_b = StartupReadiness()
        worker_a.complete()
        a_state = await worker_a.check(_PingOkDB())
        b_state = await worker_b.check(_PingOkDB())
        assert a_state == {"ready": True}
        assert b_state == {"ready": False, "reason": "warming_up"}


# Server lifecycle readiness wiring tests with controlled mocks only
class _FakeCursor:
    def limit(self, n: int):
        return self

    async def to_list(self, n: int):
        return []


class _FakeCollection:
    async def estimated_document_count(self):
        return 0

    def find(self, query, projection):
        return _FakeCursor()


class _FakeWarmDb:
    def __getitem__(self, name: str):
        return _FakeCollection()

    async def command(self, cmd: str):
        assert cmd == "ping"
        return {"ok": 1}


class _CloseTracker:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


class TestServerLifecycleReadiness:
    """Validate startup/shutdown readiness transitions and fail-fast behavior."""

    @pytest.mark.asyncio
    async def test_server_warm_marks_starting_then_complete_on_success(self, monkeypatch):
        calls = []
        readiness = StartupReadiness()

        def _starting():
            calls.append("starting")
            StartupReadiness.starting(readiness)

        def _complete():
            calls.append("complete")
            StartupReadiness.complete(readiness)

        readiness.starting = _starting
        readiness.complete = _complete

        monkeypatch.setattr(server.app.state, "readiness", readiness, raising=False)
        monkeypatch.setattr(server, "db", _FakeWarmDb(), raising=True)
        monkeypatch.setattr(server, "_ensure_master_indexes", lambda: __import__("asyncio").sleep(0), raising=True)

        await server.server_warm()

        assert calls == ["starting", "complete"]
        assert readiness.startup_complete is True

    @pytest.mark.asyncio
    async def test_server_warm_index_failure_propagates_and_marks_failed(self, monkeypatch):
        calls = []
        readiness = StartupReadiness()

        def _starting():
            calls.append("starting")
            StartupReadiness.starting(readiness)

        def _failed():
            calls.append("failed")
            StartupReadiness.failed(readiness)

        readiness.starting = _starting
        readiness.failed = _failed

        async def _boom():
            raise RuntimeError("index init failed")

        monkeypatch.setattr(server.app.state, "readiness", readiness, raising=False)
        monkeypatch.setattr(server, "db", _FakeWarmDb(), raising=True)
        monkeypatch.setattr(server, "_ensure_master_indexes", _boom, raising=True)

        with pytest.raises(RuntimeError, match="index init failed"):
            await server.server_warm()

        assert calls == ["starting", "failed"]
        assert readiness.startup_complete is False
        assert readiness.reason == "startup_failed"

    @pytest.mark.asyncio
    async def test_shutdown_marks_stopping_and_closes_client(self, monkeypatch):
        readiness = StartupReadiness()
        readiness.complete()
        tracker = _CloseTracker()

        monkeypatch.setattr(server.app.state, "readiness", readiness, raising=False)
        monkeypatch.setattr(server, "client", tracker, raising=True)
        monkeypatch.setattr(server.app.state, "ci_scheduler", None, raising=False)

        await server.shutdown_db_client()

        assert readiness.startup_complete is False
        assert readiness.reason == "shutting_down"
        assert tracker.closed is True
