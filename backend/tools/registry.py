"""
Tool Registry — dict-based registry with sync/async detection and skill auto-discovery.
"""
import os
import importlib
import traceback
from typing import Dict, Any, Callable


class ToolRegistry:
    def __init__(self, project_root: str = None):
        self.tools: Dict[str, Callable] = {}
        self._project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self._load_base_tools()
        self._load_skills()

    def _load_base_tools(self):
        from tools.base import BASE_TOOLS
        self.tools.update(BASE_TOOLS)

    def _load_skills(self):
        skills_dir = os.path.join(self._project_root, "skills")
        if not os.path.exists(skills_dir):
            os.makedirs(skills_dir, exist_ok=True)
            return
        for fname in os.listdir(skills_dir):
            if fname.endswith(".py") and not fname.startswith("_"):
                module_name = f"skills.{fname[:-3]}"
                try:
                    module = importlib.import_module(module_name)
                    if hasattr(module, "TOOL_MAP"):
                        self.tools.update(module.TOOL_MAP)
                    else:
                        for name, obj in vars(module).items():
                            if callable(obj) and not name.startswith("_"):
                                self.tools[name] = obj
                except Exception as e:
                    print(f"加载技能 {fname} 失败：{e}")

    def register(self, name: str, func: Callable):
        self.tools[name] = func

    def register_many(self, tool_dict: Dict[str, Callable]):
        self.tools.update(tool_dict)

    def get_schemas(self):
        schemas = []
        for name, fn in self.tools.items():
            desc = fn.__doc__ or f"执行 {name} 操作"
            schemas.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": desc[:1024],
                    "parameters": {"type": "object", "properties": {}}
                }
            })
        return schemas

    async def execute(self, name: str, args: dict) -> Any:
        if name not in self.tools:
            return {"error": f"工具 '{name}' 不存在"}
        try:
            tool_fn = self.tools[name]
            import asyncio
            if asyncio.iscoroutinefunction(tool_fn):
                return await tool_fn(**args)
            else:
                return tool_fn(**args)
        except Exception as e:
            return {"error": str(e), "traceback": traceback.format_exc()}


# Global singleton
tool_registry = ToolRegistry()
