from .echo import EchoProvider
from .langchain_provider import LangChainProvider
from .ollama_provider import OllamaProvider
from .openai_provider import OpenAIProvider
from .transformers_provider import TransformersProvider


def register_builtin_providers(registry) -> None:
    registry.register("echo", EchoProvider)
    registry.register("openai", OpenAIProvider)
    registry.register("openai_compatible", OpenAIProvider)
    registry.register("vercel_ai_gateway", OpenAIProvider)
    registry.register("ollama", OllamaProvider)
    registry.register("huggingface", TransformersProvider)
    registry.register("transformers", TransformersProvider)
    registry.register("langchain", LangChainProvider)
