"""
定时提醒技能 - 设置定时任务，在指定时间后提醒用户
"""
import threading
import time
import datetime

# 存储所有定时任务
_reminders = []

def set_reminder(minutes: int, message: str) -> str:
    """
    设置一个定时提醒任务
    
    参数:
        minutes: 多少分钟后提醒
        message: 提醒内容
    
    返回:
        提示信息
    """
    reminder_time = datetime.datetime.now() + datetime.timedelta(minutes=minutes)
    
    def remind():
        time.sleep(minutes * 60)
        print(f"\n⏰ 【提醒】{message}")
        print(f"⏰ 提醒时间：{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    t = threading.Thread(target=remind, daemon=True)
    t.start()
    
    _reminders.append({
        "message": message,
        "time": reminder_time,
        "thread": t
    })
    
    return f"✅ 已设置提醒：{minutes}分钟后「{message}」\n⏰ 预计提醒时间：{reminder_time.strftime('%H:%M:%S')}"

def list_reminders() -> str:
    """列出所有待执行的提醒"""
    if not _reminders:
        return "当前没有待执行的提醒"
    result = "📋 当前提醒列表：\n"
    for i, r in enumerate(_reminders, 1):
        result += f"{i}. 「{r['message']}」- 预计 {r['time'].strftime('%H:%M:%S')}\n"
    return result
