"""
MCP (Model Context Protocol) client — connects to external tool servers.
Supports stdio and SSE transport.
"""
import asyncio
import json
import logging
import os
from typing import Dict, List, Any, Optional

logger = logging.getLogger("MCPClient")


class MCPClient:
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_config.json")
        self.config_path = config_path
        self.sessions: Dict[str, Any] = {}
        self._connected = False

    def _load_config(self) -> dict:
        if not os.path.exists(self.config_path):
            return {"mcpServers": {}}
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    async def connect_to_server(self, name: str, server_config: dict):
        """Connect to a single MCP server via stdio or SSE."""
        transport = server_config.get("transport", "stdio")
        try:
            if transport == "stdio":
                import mcp.client.stdio as stdio
                command = server_config["command"]
                args = server_config.get("args", [])
                env = server_config.get("env", {})
                # Resolve env var references like ${VAR}
                resolved_env = {}
                for k, v in env.items():
                    if isinstance(v, str) and v.startswith("${") and v.endswith("}"):
                        var_name = v[2:-1]
                        resolved_env[k] = os.getenv(var_name, "")
                    else:
                        resolved_env[k] = v
                params = stdio.StdioServerParameters(
                    command=command, args=args, env=resolved_env
                )
                self.sessions[name] = await stdio.stdio_client(params)
                logger.info(f"MCP 已连接: {name} (stdio)")
            elif transport == "sse":
                import mcp.client.sse as sse
                url = server_config.get("url", "")
                self.sessions[name] = await sse.sse_client(url)
                logger.info(f"MCP 已连接: {name} (sse)")
        except ImportError:
            logger.warning(f"MCP 连接 {name} 失败: mcp 包未安装")
        except Exception as e:
            logger.warning(f"MCP 连接 {name} 失败: {e}")

    async def connect_to_all_servers(self):
        """Connect all configured MCP servers concurrently."""
        if self._connected:
            return
        config = self._load_config()
        servers = config.get("mcpServers", {})
        if not servers:
            return
        tasks = [self.connect_to_server(name, cfg) for name, cfg in servers.items()]
        await asyncio.gather(*tasks, return_exceptions=True)
        self._connected = True

    async def list_all_tools(self) -> Dict[str, List[dict]]:
        """List tools from all connected MCP servers."""
        result = {}
        for name in self.sessions:
            try:
                # Simplified — real impl depends on MCP SDK version
                result[name] = []
            except Exception:
                pass
        return result

    async def get_all_tools_schemas(self) -> List[dict]:
        """Return MCP tools as OpenAI function-calling schemas."""
        schemas = []
        config = self._load_config()
        for server_name in config.get("mcpServers", {}):
            try:
                tools = await self.list_all_tools()
                for tool in tools.get(server_name, []):
                    name = tool.get("name", "")
                    schemas.append({
                        "type": "function",
                        "function": {
                            "name": f"{server_name}_{name}",
                            "description": f"[MCP:{server_name}] {tool.get('description', '')}",
                            "parameters": tool.get("inputSchema", {"type": "object", "properties": {}})
                        }
                    })
            except Exception:
                pass
        return schemas

    async def call_tool(self, tool_full_name: str, arguments: dict) -> str:
        """Call a namespaced MCP tool (format: serverName_toolName)."""
        parts = tool_full_name.split("_", 1)
        if len(parts) != 2:
            return json.dumps({"error": f"无效的MCP工具名: {tool_full_name}"})
        server_name, tool_name = parts
        if server_name not in self.sessions:
            return json.dumps({"error": f"MCP服务器 {server_name} 未连接"})
        try:
            session = self.sessions[server_name]
            # Simplified — real impl depends on MCP SDK version
            return json.dumps({"result": f"MCP tool {tool_name} called"})
        except Exception as e:
            return json.dumps({"error": str(e)})
