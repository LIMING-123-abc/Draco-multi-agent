"""
LLM service — OpenAI-compatible API with async/await via aiohttp.
Generic system prompt for multi-agent code generation.
"""
import json
import re
import requests
import aiohttp
from config import Config


SYSTEM_PROMPT = (
    "你是一个专业的软件工程师智能体，负责根据项目需求生成高质量的代码和文档。"
    "输出应直接可用，代码语法正确，文档使用Markdown格式。"
    "请按要求的JSON格式输出。"
)


def clean_json(text):
    """Strip markdown fences, extract JSON from mixed text, fix trailing commas."""
    if not text:
        return text
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*\n?', '', text, flags=re.MULTILINE)
    text = re.sub(r'\n?```\s*$', '', text, flags=re.MULTILINE)
    text = re.sub(r'//.*$', '', text, flags=re.MULTILINE)
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)
    if '[' in text and ']' in text:
        start = text.index('[')
        end = text.rindex(']') + 1
        text = text[start:end]
    elif '{' in text and '}' in text:
        start = text.index('{')
        end = text.rindex('}') + 1
        text = text[start:end]
    return text.strip()


class LLMService:
    def __init__(self):
        self.last_error = None
        self._reload_config()

    def _reload_config(self, user_id=None):
        cfg = Config.get_llm_effective_config(user_id)
        self.api_key = cfg['api_key']
        self.base_url = cfg['base_url'].rstrip('/')
        self.model = cfg['model']
        self.max_tokens = cfg['max_tokens']
        self.temperature = cfg['temperature']
        self.timeout = cfg['timeout']
        _is_placeholder = (
            not self.api_key or
            ('your_' in self.api_key.lower() and 'key_here' in self.api_key.lower()) or
            self.api_key.startswith('sk-your_')
        )
        self.available = bool(self.api_key and not _is_placeholder)

    def reload_for_user(self, user_id):
        """按用户重载配置，从数据库读取该用户的 LLM 配置。"""
        self._reload_config(user_id)

    def update_config(self, api_key=None, base_url=None, model=None,
                      max_tokens=None, temperature=None, timeout=None):
        if api_key is not None:
            self.api_key = api_key
        if base_url is not None:
            self.base_url = base_url.rstrip('/')
        if model is not None:
            self.model = model
        if max_tokens is not None:
            self.max_tokens = max_tokens
        if temperature is not None:
            self.temperature = temperature
        if timeout is not None:
            self.timeout = timeout
        _is_placeholder = (
            not self.api_key or
            ('your_' in self.api_key.lower() and 'key_here' in self.api_key.lower()) or
            self.api_key.startswith('sk-your_')
        )
        self.available = bool(self.api_key and not _is_placeholder)

    def generate(self, user_prompt, system_prompt=None, expect_json=True):
        if not self.available:
            self.last_error = 'LLM不可用(占位符密钥或未配置)'
            return None
        try:
            resp = requests.post(
                f"{self.base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt or SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ],
                    "max_tokens": self.max_tokens,
                    "temperature": self.temperature,
                },
                timeout=self.timeout
            )
            if resp.status_code != 200:
                self.last_error = f'HTTP {resp.status_code}: {resp.text[:200]}'
                return None
            content = resp.json()['choices'][0]['message']['content']
            if expect_json:
                content = clean_json(content)
                try:
                    return json.loads(content)
                except json.JSONDecodeError:
                    self.last_error = f'JSON解析失败: {str(content)[:200]}'
                    return None
            self.last_error = None
            return content
        except Exception as e:
            self.last_error = f'异常: {str(e)[:300]}'
            return None

    async def async_generate(self, user_prompt, system_prompt=None, expect_json=True):
        """Async LLM call using aiohttp for non-blocking concurrent requests."""
        if not self.available:
            self.last_error = 'LLM不可用(占位符密钥或未配置)'
            return None
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.base_url}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt or SYSTEM_PROMPT},
                            {"role": "user", "content": user_prompt}
                        ],
                        "max_tokens": self.max_tokens,
                        "temperature": self.temperature,
                    },
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        self.last_error = f'HTTP {resp.status}: {body[:200]}'
                        return None
                    data = await resp.json()
                    content = data['choices'][0]['message']['content']
                    if not content:
                        self.last_error = f'API返回空内容, finish_reason={data["choices"][0].get("finish_reason","?")}, usage={data.get("usage",{})}'
                if expect_json:
                    content = clean_json(content)
                    try:
                        return json.loads(content)
                    except json.JSONDecodeError:
                        self.last_error = f'JSON解析失败: {str(content)[:200]}'
                        return None
                self.last_error = None
                return content
        except Exception as e:
            self.last_error = f'异常: {str(e)[:300]}'
            return None
