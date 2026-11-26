"""Selects the AI backend and runs one agent turn."""
from app.ai.mock_llm import AgentReply, MockAgent
from app.ai.openai_agent import LLMUnavailable, OpenAIAgent
from app.ai.tools import ToolContext
from app.config import settings


def get_agent():
    mode = settings.ai_mode.lower()
    if mode == "openai" or (mode == "auto" and settings.openai_api_key):
        return OpenAIAgent()
    return MockAgent()


__all__ = ["AgentReply", "LLMUnavailable", "ToolContext", "get_agent"]
