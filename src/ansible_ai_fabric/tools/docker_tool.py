from __future__ import annotations

import shutil
import subprocess

from ..exceptions import ToolError
from .base import BaseTool, ToolExecutionContext


def _normalize_volumes(volumes):
    if not volumes:
        return {}
    if isinstance(volumes, dict):
        normalized = {}
        for host_path, container in volumes.items():
            if isinstance(container, str):
                parts = container.split(":")
                bind = parts[0]
                mode = parts[1] if len(parts) > 1 else "rw"
                normalized[str(host_path)] = {"bind": bind, "mode": mode}
            else:
                normalized[str(host_path)] = container
        return normalized
    return volumes


class DockerRunTool(BaseTool):
    name = "docker.run"
    description = "Run an AI workload or any command inside a Docker container."
    input_schema = {
        "type": "object",
        "properties": {
            "image": {"type": "string"},
            "command": {"type": ["string", "array"]},
            "env": {"type": "object"},
            "volumes": {"type": ["object", "array"]},
            "workdir": {"type": "string"},
            "timeout": {"type": "integer"},
            "detach": {"type": "boolean"},
            "check": {"type": "boolean"},
        },
        "required": ["image"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        image = args.get("image")
        if not image:
            raise ToolError("docker.run requires 'image'.")
        command = args.get("command")
        env = dict(args.get("env") or {})
        workdir = args.get("workdir")
        volumes = args.get("volumes")
        timeout = int(args.get("timeout", 1800))
        detach = bool(args.get("detach", False))
        check = bool(args.get("check", True))

        try:
            import docker  # type: ignore
        except ImportError:
            docker = None

        if docker is not None:
            try:
                client = docker.from_env()
                container = client.containers.run(
                    image=image,
                    command=command,
                    environment=env or None,
                    volumes=_normalize_volumes(volumes),
                    working_dir=workdir,
                    detach=True,
                )
                if detach:
                    return {"container_id": container.id, "status": "running"}
                status = container.wait(timeout=timeout)
                logs = container.logs(stdout=True, stderr=True).decode("utf-8", errors="replace")
                exit_code = int(status.get("StatusCode", 0))
                container.remove(force=True)
                if check and exit_code != 0:
                    raise ToolError(f"docker.run failed with exit code {exit_code}: {logs}")
                return {"container_id": container.id, "exit_code": exit_code, "logs": logs}
            except Exception as exc:
                if check:
                    raise ToolError(f"docker.run via SDK failed: {exc}") from exc

        docker_bin = shutil.which("docker")
        if not docker_bin:
            raise ToolError(
                "Docker SDK not available and 'docker' CLI not found. Install the 'docker' extra or Docker CLI."
            )

        cmd = [docker_bin, "run", "--rm"]
        for key, value in env.items():
            cmd.extend(["-e", f"{key}={value}"])
        if workdir:
            cmd.extend(["-w", workdir])
        if isinstance(volumes, dict):
            for host_path, target in volumes.items():
                if isinstance(target, str):
                    cmd.extend(["-v", f"{host_path}:{target}"])
        elif isinstance(volumes, list):
            for mount in volumes:
                cmd.extend(["-v", str(mount)])
        if detach:
            cmd.append("-d")
        cmd.append(image)
        if isinstance(command, list):
            cmd.extend(str(part) for part in command)
        elif isinstance(command, str):
            cmd.append(command)

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd=ctx.project_root,
            )
        except Exception as exc:
            raise ToolError(f"docker.run via CLI failed: {exc}") from exc

        stdout = result.stdout.strip()
        stderr = result.stderr.strip()
        if check and result.returncode != 0:
            raise ToolError(f"docker.run failed with exit code {result.returncode}: {stderr or stdout}")
        return {
            "exit_code": result.returncode,
            "stdout": stdout,
            "stderr": stderr,
        }
