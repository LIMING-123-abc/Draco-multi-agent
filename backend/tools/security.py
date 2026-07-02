"""
Tool security levels — L1 auto, L2 logged, L3 requires approval.
"""
import json
import os


L1_AUTO = "L1"
L2_LOG = "L2"
L3_APPROVAL = "L3"

TOOL_LEVEL_MAP = {
    "read_file": L1_AUTO,
    "write_file": L2_LOG,
    "list_directory": L1_AUTO,
    "delete_file": L2_LOG,
    "install_skill": L3_APPROVAL,
    "run_shell_command": L3_APPROVAL,
    "run_command": L2_LOG,
    "open_in_ide": L2_LOG,
}


class SecurityGate:
    def __init__(self):
        self.level_map = TOOL_LEVEL_MAP.copy()

    def requires_approval(self, tool_name: str, tool_args: dict = None) -> bool:
        level = self.level_map.get(tool_name, L2_LOG)
        return level == L3_APPROVAL


class PendingApproval:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    FILE_PATH = os.path.join(BASE_DIR, "pending_approval.json")

    @classmethod
    def save(cls, tool_name: str, tool_args: dict, context: str = ""):
        data = {"tool_name": tool_name, "tool_args": tool_args, "context": context}
        with open(cls.FILE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @classmethod
    def load(cls):
        if not os.path.exists(cls.FILE_PATH):
            return None
        with open(cls.FILE_PATH, "r", encoding="utf-8") as f:
            return json.load(f)

    @classmethod
    def clear(cls):
        if os.path.exists(cls.FILE_PATH):
            os.remove(cls.FILE_PATH)
