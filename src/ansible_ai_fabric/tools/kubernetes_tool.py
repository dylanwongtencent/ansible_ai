from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from ..exceptions import ToolError
from ..utils import jsonable
from .base import BaseTool, ToolExecutionContext


def _load_kube_config(config_module, kubeconfig: str | None = None, context: str | None = None) -> None:
    try:
        if kubeconfig:
            config_module.load_kube_config(config_file=kubeconfig, context=context)
            return
        try:
            config_module.load_incluster_config()
            return
        except Exception:
            config_module.load_kube_config(context=context)
    except Exception as exc:
        raise ToolError(f"Could not load Kubernetes config: {exc}") from exc


class KubernetesApplyTool(BaseTool):
    name = "k8s.apply"
    description = "Apply a Kubernetes or OpenShift manifest using kubectl or the Kubernetes Python client."
    input_schema = {
        "type": "object",
        "properties": {
            "manifest": {"type": "string"},
            "manifest_path": {"type": "string"},
            "namespace": {"type": "string"},
            "kubeconfig": {"type": "string"},
            "context": {"type": "string"},
        },
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        manifest = args.get("manifest")
        manifest_path = args.get("manifest_path")
        if not manifest and not manifest_path:
            raise ToolError("k8s.apply requires either 'manifest' or 'manifest_path'.")

        namespace = args.get("namespace")
        kubeconfig = args.get("kubeconfig")
        kube_context = args.get("context")
        kubectl = shutil.which("kubectl")

        if manifest_path:
            source_path = Path(manifest_path)
            if not source_path.is_absolute():
                source_path = ctx.project_root / source_path
            manifest = source_path.read_text(encoding="utf-8")

        if kubectl:
            with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as handle:
                handle.write(manifest)
                temp_path = handle.name
            cmd = [kubectl, "apply", "-f", temp_path]
            if namespace:
                cmd.extend(["-n", namespace])
            if kubeconfig:
                cmd.extend(["--kubeconfig", kubeconfig])
            if kube_context:
                cmd.extend(["--context", kube_context])

            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=int(args.get("timeout", 300)))
            except Exception as exc:
                raise ToolError(f"k8s.apply via kubectl failed: {exc}") from exc

            if result.returncode != 0:
                raise ToolError(f"k8s.apply failed: {result.stderr or result.stdout}")
            return {"stdout": result.stdout, "stderr": result.stderr}

        try:
            from kubernetes import config, utils  # type: ignore
            from kubernetes.client import ApiClient  # type: ignore
        except ImportError as exc:
            raise ToolError(
                "k8s.apply requires kubectl or the 'kubernetes' extra. Install with: pip install -e .[kubernetes]"
            ) from exc

        _load_kube_config(config, kubeconfig, kube_context)
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as handle:
            handle.write(manifest)
            temp_path = handle.name

        try:
            created = utils.create_from_yaml(ApiClient(), temp_path, namespace=namespace)
        except Exception as exc:
            raise ToolError(f"k8s.apply via Python client failed: {exc}") from exc
        return {"created": jsonable(created)}


class KubernetesJobTool(BaseTool):
    name = "k8s.job"
    description = "Create and optionally wait for a Kubernetes Job."
    input_schema = {
        "type": "object",
        "properties": {
            "namespace": {"type": "string"},
            "name": {"type": "string"},
            "image": {"type": "string"},
            "command": {"type": "array"},
            "env": {"type": "object"},
            "wait": {"type": "boolean"},
            "timeout": {"type": "integer"},
            "backoff_limit": {"type": "integer"},
            "service_account_name": {"type": "string"},
        },
        "required": ["image", "name"],
    }

    def run(self, args: dict, ctx: ToolExecutionContext) -> dict:
        try:
            from kubernetes import client, config  # type: ignore
        except ImportError as exc:
            raise ToolError(
                "k8s.job requires the 'kubernetes' extra. Install with: pip install -e .[kubernetes]"
            ) from exc

        namespace = args.get("namespace", "default")
        name = args.get("name")
        image = args.get("image")
        command = args.get("command") or []
        env = args.get("env") or {}
        wait = bool(args.get("wait", False))
        timeout = int(args.get("timeout", 600))
        backoff_limit = int(args.get("backoff_limit", 0))
        service_account_name = args.get("service_account_name")
        ttl_seconds_after_finished = args.get("ttl_seconds_after_finished")

        _load_kube_config(config, args.get("kubeconfig"), args.get("context"))
        batch = client.BatchV1Api()

        env_vars = [client.V1EnvVar(name=str(k), value=str(v)) for k, v in env.items()]
        container = client.V1Container(
            name=name,
            image=image,
            command=command,
            env=env_vars,
        )
        pod_spec = client.V1PodSpec(
            restart_policy="Never",
            containers=[container],
            service_account_name=service_account_name,
        )
        template = client.V1PodTemplateSpec(
            metadata=client.V1ObjectMeta(labels={"app": name}),
            spec=pod_spec,
        )
        job_spec = client.V1JobSpec(
            template=template,
            backoff_limit=backoff_limit,
            ttl_seconds_after_finished=ttl_seconds_after_finished,
        )
        job = client.V1Job(
            api_version="batch/v1",
            kind="Job",
            metadata=client.V1ObjectMeta(name=name),
            spec=job_spec,
        )

        try:
            created = batch.create_namespaced_job(namespace=namespace, body=job)
        except Exception as exc:
            raise ToolError(f"k8s.job create failed: {exc}") from exc

        result = {
            "name": name,
            "namespace": namespace,
            "created": jsonable(created),
        }

        if not wait:
            return result

        deadline = time.time() + timeout
        while time.time() < deadline:
            status = batch.read_namespaced_job_status(name=name, namespace=namespace)
            succeeded = getattr(status.status, "succeeded", 0) or 0
            failed = getattr(status.status, "failed", 0) or 0
            if succeeded:
                result["status"] = "succeeded"
                result["succeeded"] = succeeded
                return result
            if failed:
                raise ToolError(f"k8s.job failed after creation: {name}")
            time.sleep(2)

        raise ToolError(f"k8s.job timed out waiting for completion: {name}")
