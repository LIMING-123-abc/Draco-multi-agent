"""
本地提醒技能 - 使用文件记录提醒，并通过轮询检查
"""
import os
import json
import time
import threading
from datetime import datetime, timedelta

REMINDER_FILE = "skills/reminder_tasks.json"

def _load_reminders():
    if os.path.exists(REMINDER_FILE):
        with open(REMINDER_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def _save_reminders(reminders):
    with open(REMINDER_FILE, 'w', encoding='utf-8') as f:
        json.dump(reminders, f, ensure_ascii=False, indent=2)

def set_local_reminder(minutes: int, message: str):
    """设置一个本地提醒，通过文件记录"""
    reminders = _load_reminders()
    trigger_time = datetime.now() + timedelta(minutes=minutes)
    reminder = {
        "id": len(reminders) + 1,
        "message": message,
        "trigger_at": trigger_time.strftime("%Y-%m-%d %H:%M:%S"),
        "trigger_timestamp": trigger_time.timestamp(),
        "triggered": False
    }
    reminders.append(reminder)
    _save_reminders(reminders)
    return f"✅ 已设置提醒：{minutes}分钟后「{message}」\n⏰ 预计提醒时间：{trigger_time.strftime('%H:%M:%S')}"

def check_reminders():
    """检查是否有到期的提醒"""
    reminders = _load_reminders()
    now = datetime.now().timestamp()
    triggered = []
    remaining = []
    
    for r in reminders:
        if not r["triggered"] and now >= r["trigger_timestamp"]:
            triggered.append(r)
        else:
            remaining.append(r)
    
    if triggered:
        _save_reminders(remaining)
        results = [f"🔔 提醒：{r['message']}" for r in triggered]
        return "\n".join(results)
    return None

def list_local_reminders():
    """列出所有待执行的本地提醒"""
    reminders = _load_reminders()
    pending = [r for r in reminders if not r["triggered"]]
    if not pending:
        return "📋 当前没有待执行的提醒"
    
    lines = ["📋 当前提醒列表："]
    for r in pending:
        lines.append(f"{r['id']}. 「{r['message']}」- 预计 {r['trigger_at']}")
    return "\n".join(lines)
