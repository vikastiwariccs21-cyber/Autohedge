"""
AutoHedge workers: multi-agent orchestration for Indian stock analysis,
risk assessment, execution, and quantitative analysis.
"""

from datetime import datetime
from typing import Any

import httpx
from swarms import Agent

from autohedge.env_loader import (
    get_gemini_model_name,
    get_openai_api_base,
    get_openai_api_key,
)
from autohedge.prompts import (
    DIRECTOR_PROMPT,
    EXECUTION_PROMPT,
    QUANT_PROMPT,
    RISK_PROMPT,
    SENTIMENT_PROMPT,
)
from autohedge.tools.exa_search_tool import exa_search
from autohedge.tools.tools_registry import get_tools

_NOW = datetime.now()
_DATE_TIME_LINE = _NOW.strftime("%A, %B %d, %Y at %H:%M")
if _NOW.tzinfo:
    _DATE_TIME_LINE += f" {_NOW.tzname() or ''}"
_SYSTEM_SUFFIX = f"\n\nCurrent date and time (use this as now): {_DATE_TIME_LINE.strip()}"


class GeminiOpenAIChat:
    """Minimal OpenAI-compatible chat client for Gemini."""

    def __init__(self, model_name: str) -> None:
        self.model_name = model_name
        self.api_key = get_openai_api_key()
        self.base_url = get_openai_api_base().rstrip("/")

    def _request(self, prompt: str) -> str:
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY is required for Gemini access")

        payload: dict[str, Any] = {
            "model": self.model_name,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        with httpx.Client(timeout=60) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()
        return data["choices"][0]["message"]["content"]

    def run(self, task: str, *args: Any, **kwargs: Any) -> str:
        return self._request(task)

    def __call__(self, task: str, *args: Any, **kwargs: Any) -> str:
        return self.run(task, *args, **kwargs)


GEMINI_LLM = GeminiOpenAIChat(get_gemini_model_name())

sentiment_agent = Agent(
    agent_name="Sentiment-Agent",
    system_prompt=SENTIMENT_PROMPT + _SYSTEM_SUFFIX,
    llm=GEMINI_LLM,
    model_name=get_gemini_model_name(),
    verbose=True,
    max_loops=1,
    tools=[exa_search],
)

risk_agent = Agent(
    agent_name="Risk-Manager",
    system_prompt=RISK_PROMPT.strip()
    + "\n\nWhen you receive a message, it will contain:\nStock, Thesis, Quant Analysis.\n\nProvide risk assessment including:\n1. Recommended position size\n2. Maximum daily loss\n3. Market risk exposure\n4. Overall risk score"
    + _SYSTEM_SUFFIX,
    llm=GEMINI_LLM,
    model_name=get_gemini_model_name(),
    output_type="str",
    max_loops=1,
    verbose=True,
    context_length=16000,
    tools=get_tools(),
)

execution_agent = Agent(
    agent_name="Execution-Agent",
    system_prompt=EXECUTION_PROMPT.strip()
    + "\n\nWhen you receive a message, it will contain:\nStock, Thesis, Risk Assessment.\n\nGenerate trade order including:\n1. Order type (market/limit)\n2. Quantity\n3. Entry price\n4. Stop loss\n5. Take profit\n6. Time in force"
    + _SYSTEM_SUFFIX,
    llm=GEMINI_LLM,
    model_name=get_gemini_model_name(),
    output_type="str",
    max_loops=1,
    verbose=True,
    context_length=16000,
    tools=get_tools(),
)

quant_agent = Agent(
    agent_name="Quant-Analyst",
    system_prompt=QUANT_PROMPT.strip()
    + "\n\nWhen you receive a message, it will contain:\nStock and Thesis from your Director.\n\nGenerate quantitative analysis with: ticker, technical_score (0-1), volume_score (0-1), trend_strength (0-1), volatility, probability_score (0-1), key_levels (support, resistance, pivot)."
    + _SYSTEM_SUFFIX,
    llm=GEMINI_LLM,
    model_name=get_gemini_model_name(),
    output_type="str",
    max_loops=1,
    verbose=True,
    context_length=16000,
    tools=get_tools(),
)


ALL_AGENTS = [
    sentiment_agent,
    risk_agent,
    execution_agent,
    quant_agent,
]


director_agent = Agent(
    agent_name="Trading-Director",
    system_prompt=DIRECTOR_PROMPT + _SYSTEM_SUFFIX,
    llm=GEMINI_LLM,
    model_name=get_gemini_model_name(),
    max_loops=1,
    handoffs=ALL_AGENTS,
    tools=get_tools(),
)


if __name__ == "__main__":
    output = director_agent.run(
        "Analyze the Indian stock market and provide a thesis on the overall market position and expected trends."
    )
    print(output)