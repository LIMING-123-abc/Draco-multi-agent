"""
Executor Brain — generic LLM brain for DynamicAgent execution.
Pattern adapted from Draco's brain.py DeepSeekBrain.think().
"""
import json
from llm_service import LLMService


class ExecutorBrain:
    """Generic LLM caller for agent task execution."""

    def __init__(self, llm_service: LLMService = None):
        self.llm = llm_service or LLMService()

    async def think(self, system_prompt: str, user_prompt: str,
                    expect_json: bool = False) -> str:
        """Single-turn LLM call. Returns raw text or parsed JSON."""
        result = await self.llm.async_generate(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            expect_json=expect_json
        )
        if result is None:
            return "" if not expect_json else {}
        if expect_json and isinstance(result, str):
            return result
        return result

    async def generate_code(self, system_prompt: str, task_prompt: str) -> str:
        """Generate code or file content. Returns raw text (no JSON parsing)."""
        if not self.llm.available:
            self.last_error = 'LLM不可用'
            return ""
        try:
            result = await self.llm.async_generate(
                user_prompt=task_prompt,
                system_prompt=system_prompt,
                expect_json=False
            )
            if result is None:
                self.last_error = getattr(self.llm, 'last_error', '') or 'async_generate返回None'
                return ""
            if len(str(result)) < 10:
                self.last_error = f'返回内容过短: {repr(result)[:100]}'
                return ""
            self.last_error = None
            return result
        except Exception as e:
            self.last_error = f'异常: {str(e)[:200]}'
            return ""
