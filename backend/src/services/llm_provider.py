"""
LLM Provider Factory
Supports multiple LLM providers (Gemini, OpenRouter, NVIDIA) with easy switching.
"""

from typing import Literal
import structlog

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel

from src.core.config import settings


logger = structlog.get_logger()


ModelType = Literal["fast", "pro"]


def get_llm(
    model_type: ModelType = "fast",
    streaming: bool = False,
    temperature: float = None,
) -> BaseChatModel:
    """
    Get LLM instance based on configured provider.

    Args:
        model_type: "fast" for quick tasks, "pro" for complex responses
        streaming: Enable streaming responses
        temperature: Override default temperature

    Returns:
        BaseChatModel: LangChain chat model instance

    Raises:
        ValueError: If provider is not supported or configuration is missing
    """
    provider = settings.LLM_PROVIDER.lower()
    temp = temperature if temperature is not None else settings.LLM_TEMPERATURE

    logger.debug(
        "Creating LLM instance",
        provider=provider,
        model_type=model_type,
        streaming=streaming,
        temperature=temp,
    )

    if provider == "gemini":
        return _get_gemini_llm(model_type, streaming, temp)
    elif provider == "openrouter":
        return _get_openrouter_llm(model_type, streaming, temp)
    elif provider == "nvidia":
        return _get_nvidia_llm(model_type, streaming, temp)
    else:
        raise ValueError(
            f"Unsupported LLM provider: {provider}. "
            f"Supported providers: 'gemini', 'openrouter', 'nvidia'"
        )


def _get_gemini_llm(
    model_type: ModelType,
    streaming: bool,
    temperature: float,
) -> ChatGoogleGenerativeAI:
    """Create Google Gemini LLM instance."""
    if not settings.GOOGLE_API_KEY:
        raise ValueError(
            "GOOGLE_API_KEY is required for Gemini provider. "
            "Please set it in your .env file."
        )

    model_name = (
        settings.GEMINI_MODEL_FAST
        if model_type == "fast"
        else settings.GEMINI_MODEL_PRO
    )

    logger.info(
        "Using Gemini LLM",
        model=model_name,
        streaming=streaming,
    )

    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=settings.GOOGLE_API_KEY,
        temperature=temperature,
        max_tokens=settings.LLM_MAX_TOKENS,
        streaming=streaming,
        timeout=settings.LLM_TIMEOUT_SECONDS,
    )


def _get_openrouter_llm(
    model_type: ModelType,
    streaming: bool,
    temperature: float,
) -> ChatOpenAI:
    """Create OpenRouter LLM instance."""
    if not settings.OPENROUTER_API_KEY:
        raise ValueError(
            "OPENROUTER_API_KEY is required for OpenRouter provider. "
            "Please set it in your .env file."
        )

    model_name = (
        settings.OPENROUTER_MODEL_FAST
        if model_type == "fast"
        else settings.OPENROUTER_MODEL_PRO
    )

    logger.info(
        "Using OpenRouter LLM",
        model=model_name,
        streaming=streaming,
    )

    # OpenRouter uses OpenAI-compatible API
    return ChatOpenAI(
        model=model_name,
        api_key=settings.OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        temperature=temperature,
        max_tokens=settings.LLM_MAX_TOKENS,
        streaming=streaming,
        timeout=settings.LLM_TIMEOUT_SECONDS,
        default_headers={
            "HTTP-Referer": settings.OPENROUTER_SITE_URL,
            "X-Title": settings.OPENROUTER_APP_NAME,
        },
    )


def _get_nvidia_llm(
    model_type: ModelType,
    streaming: bool,
    temperature: float,
) -> ChatOpenAI:
    """Create NVIDIA LLM instance."""
    if not settings.NVIDIA_API_KEY:
        raise ValueError(
            "NVIDIA_API_KEY is required for NVIDIA provider. "
            "Please set it in your .env file. "
            "Get your API key at https://build.nvidia.com"
        )

    model_name = (
        settings.NVIDIA_MODEL_FAST
        if model_type == "fast"
        else settings.NVIDIA_MODEL_PRO
    )

    logger.info(
        "Using NVIDIA LLM",
        model=model_name,
        streaming=streaming,
    )

    # NVIDIA uses OpenAI-compatible API
    return ChatOpenAI(
        model=model_name,
        api_key=settings.NVIDIA_API_KEY,
        base_url="https://integrate.api.nvidia.com/v1",
        temperature=temperature,
        max_tokens=settings.LLM_MAX_TOKENS,
        streaming=streaming,
        timeout=settings.LLM_TIMEOUT_SECONDS,
    )


def get_current_provider_info() -> dict:
    """
    Get information about the current LLM provider.

    Returns:
        dict: Provider information including name, models, and status
    """
    provider = settings.LLM_PROVIDER.lower()

    if provider == "gemini":
        return {
            "provider": "gemini",
            "name": "Google Gemini",
            "fast_model": settings.GEMINI_MODEL_FAST,
            "pro_model": settings.GEMINI_MODEL_PRO,
            "api_key_set": bool(settings.GOOGLE_API_KEY),
        }
    elif provider == "openrouter":
        return {
            "provider": "openrouter",
            "name": "OpenRouter",
            "fast_model": settings.OPENROUTER_MODEL_FAST,
            "pro_model": settings.OPENROUTER_MODEL_PRO,
            "api_key_set": bool(settings.OPENROUTER_API_KEY),
        }
    elif provider == "nvidia":
        return {
            "provider": "nvidia",
            "name": "NVIDIA",
            "fast_model": settings.NVIDIA_MODEL_FAST,
            "pro_model": settings.NVIDIA_MODEL_PRO,
            "api_key_set": bool(settings.NVIDIA_API_KEY),
        }
    else:
        return {
            "provider": provider,
            "name": "Unknown",
            "error": f"Unsupported provider: {provider}",
        }
