import json
import os

def clear_all_reminders():
    """清除所有待执行的提醒"""
    reminders_file = "knowledge/reminders.json"
    if os.path.exists(reminders_file):
        with open(reminders_file, "w", encoding="utf-8") as f:
            json.dump([], f)
        return "✅ 已清除所有提醒"
    return "没有找到提醒文件"
