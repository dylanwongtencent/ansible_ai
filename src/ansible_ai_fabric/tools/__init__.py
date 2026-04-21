from .composio_tool import ComposioExecuteTool
from .docker_tool import DockerRunTool
from .fs import ReadFileTool, WriteFileTool
from .http import HttpRequestTool
from .kubernetes_tool import KubernetesApplyTool, KubernetesJobTool
from .notebook import NotebookRunTool
from .oauth import OAuthTokenTool
from .python_call import PythonCallTool
from .shell import ShellTool
from .workflow import WorkflowTool


def register_builtin_tools(registry) -> None:
    registry.register(ShellTool())
    registry.register(HttpRequestTool())
    registry.register(PythonCallTool())
    registry.register(WriteFileTool())
    registry.register(ReadFileTool())
    registry.register(OAuthTokenTool())
    registry.register(WorkflowTool())
    registry.register(DockerRunTool())
    registry.register(KubernetesApplyTool())
    registry.register(KubernetesJobTool())
    registry.register(NotebookRunTool())
    registry.register(ComposioExecuteTool())
