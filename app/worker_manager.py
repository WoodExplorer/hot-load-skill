from __future__ import annotations

import asyncio
import signal
import socket
import subprocess
import sys
from dataclasses import dataclass

import httpx

from app.models import ChatRequest, ChatResponse, WorkerInfo
from app.paths import ROOT_DIR
from app.settings import settings


@dataclass
class WorkerHandle:
    generation: int
    port: int
    process: subprocess.Popen
    info: WorkerInfo


class WorkerManager:
    def __init__(self) -> None:
        self._active: WorkerHandle | None = None
        self._generation = 0
        self._next_port = settings.worker_start_port
        self._lock = asyncio.Lock()
        self._last_error: str | None = None

    async def ensure_started(self) -> WorkerInfo:
        if self._active is None:
            await self.reload()
        return self.status()

    async def reload(self) -> WorkerInfo:
        async with self._lock:
            self._generation += 1
            generation = self._generation
            port = await asyncio.to_thread(self._find_available_port)
            process = await asyncio.to_thread(self._start_process, generation, port)

            try:
                info = await self._wait_ready(port, process, generation)
                old = self._active
                self._active = WorkerHandle(generation=generation, port=port, process=process, info=info)
                self._last_error = None
                if old is not None:
                    await self._stop(old)
                return self.status()
            except Exception as exc:
                self._last_error = str(exc)
                await self._stop_process(process)
                if self._active is not None:
                    return self.status()
                raise

    def status(self) -> WorkerInfo:
        if self._active is None:
            return WorkerInfo(generation=self._generation, status="stopped", last_error=self._last_error)
        info = self._active.info.model_copy()
        info.port = self._active.port
        info.pid = self._active.process.pid
        info.status = "ready" if self._active.process.poll() is None else "exited"
        info.last_error = self._last_error
        return info

    async def chat(self, request: ChatRequest) -> ChatResponse:
        await self.ensure_started()
        if self._active is None:
            raise RuntimeError("worker is not running")
        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(
                f"http://{settings.worker_host}:{self._active.port}/chat",
                json=request.model_dump(),
            )
            response.raise_for_status()
            return ChatResponse.model_validate(response.json())

    async def shutdown(self) -> None:
        if self._active is not None:
            await self._stop(self._active)
            self._active = None

    async def _wait_ready(self, port: int, process: subprocess.Popen, generation: int) -> WorkerInfo:
        deadline = asyncio.get_running_loop().time() + settings.worker_reload_timeout_seconds
        last_error = ""
        async with httpx.AsyncClient(timeout=2) as client:
            while asyncio.get_running_loop().time() < deadline:
                try:
                    response = await client.get(f"http://{settings.worker_host}:{port}/health")
                    if response.status_code == 200:
                        info = WorkerInfo.model_validate(response.json())
                        if info.generation != generation:
                            last_error = f"port {port} answered with stale generation {info.generation}"
                            await asyncio.sleep(0.25)
                            continue
                        info.port = port
                        return info
                except Exception as exc:
                    last_error = str(exc)
                if process.poll() is not None:
                    stderr = await asyncio.to_thread(process.stderr.read) if process.stderr else ""
                    raise RuntimeError(f"worker exited early: {stderr or last_error}")
                await asyncio.sleep(0.25)
        raise TimeoutError(f"worker did not become ready: {last_error}")

    def _find_available_port(self) -> int:
        port = self._next_port
        while port < self._next_port + 1000:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                try:
                    sock.bind((settings.worker_host, port))
                except OSError:
                    port += 1
                    continue
            self._next_port = port + 1
            return port
        raise RuntimeError("No available worker port found.")

    def _start_process(self, generation: int, port: int) -> subprocess.Popen:
        return subprocess.Popen(
            [
                sys.executable,
                "-m",
                "app.worker_process",
                "--host",
                settings.worker_host,
                "--port",
                str(port),
                "--generation",
                str(generation),
            ],
            cwd=str(ROOT_DIR),
            stdout=None,
            stderr=None,
            text=True,
        )

    async def _stop(self, handle: WorkerHandle) -> None:
        await self._stop_process(handle.process)

    async def _stop_process(self, process: subprocess.Popen) -> None:
        if process.poll() is not None:
            return
        process.send_signal(signal.SIGTERM)
        try:
            await asyncio.wait_for(asyncio.to_thread(process.wait), timeout=5)
        except asyncio.TimeoutError:
            process.kill()
            await asyncio.to_thread(process.wait)


worker_manager = WorkerManager()
