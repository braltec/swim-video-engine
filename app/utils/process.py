from __future__ import annotations

import asyncio
from dataclasses import dataclass

from app.exceptions import ExternalProcessError


@dataclass(frozen=True, slots=True)
class ProcessResult:
    returncode: int
    stdout: str
    stderr: str


async def run_process(command: list[str], *, timeout_seconds: int) -> ProcessResult:
    try:
        process = await asyncio.create_subprocess_exec(
            *command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise ExternalProcessError(
            "Required executable was not found.",
            details={"executable": command[0]},
        ) from exc

    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            process.communicate(),
            timeout=timeout_seconds,
        )
    except TimeoutError as exc:
        process.kill()
        await process.communicate()
        raise ExternalProcessError(
            "External process timed out.",
            details={"executable": command[0], "timeout_seconds": timeout_seconds},
        ) from exc

    return ProcessResult(
        returncode=process.returncode or 0,
        stdout=stdout_bytes.decode("utf-8", errors="replace"),
        stderr=stderr_bytes.decode("utf-8", errors="replace"),
    )

