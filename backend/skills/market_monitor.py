# pip install schedule
"""
市场行情后台监控技能
功能：定时自动检查BTC永续合约价格，根据策略自动交易
使用 schedule 库实现定时任务
"""
import threading
import time
import json
import os
from datetime import datetime

# ========== 配置区 ==========
SYMBOL = "BTC/USDT:USDT"
CHECK_INTERVAL = 60  # 检查间隔（秒）
MAX_NOTIONAL = 200   # 最大名义价值 USDT
MAX_LEVERAGE = 10    # 最大杠杆
MAX_MARGIN = 20      # 最大保证金 USDT
POSITION_FILE = "knowledge/position_status.json"  # 持仓状态文件
# ===========================

# 全局变量
_monitor_thread = None
_is_running = False
_last_check_time = None

def _load_position():
    """加载持仓状态"""
    try:
        if os.path.exists(POSITION_FILE):
            with open(POSITION_FILE, 'r') as f:
                return json.load(f)
    except:
        pass
    return {"has_position": False, "direction": None, "entry_price": 0, "amount": 0, "leverage": 0}

def _save_position(data):
    """保存持仓状态"""
    try:
        with open(POSITION_FILE, 'w') as f:
            json.dump(data, f)
        return True
    except:
        return False

def _calculate_order_amount(current_price):
    """计算正确的开仓张数"""
    contract_value = 0.01 * current_price  # 每张合约价值
    max_contracts = MAX_NOTIONAL / contract_value
    # 取整到0.01
    amount = round(max_contracts * 100) / 100
    if amount > 0.25:
        amount = 0.25
    return amount

def start_monitor():
    """
    启动后台行情监控
    
    返回:
        str: 启动结果
    """
    global _monitor_thread, _is_running
    
    if _is_running:
        return "监控已在运行中"
    
    _is_running = True
    _monitor_thread = threading.Thread(target=_monitor_loop, daemon=True)
    _monitor_thread.start()
    
    return "后台行情监控已启动！每60秒检查一次BTC永续合约行情"

def stop_monitor():
    """
    停止后台行情监控
    
    返回:
        str: 停止结果
    """
    global _is_running
    
    if not _is_running:
        return "监控未在运行"
    
    _is_running = False
    return "后台行情监控已停止"

def get_monitor_status():
    """
    获取监控状态
    
    返回:
        dict: 监控状态信息
    """
    global _last_check_time
    
    position = _load_position()
    
    return {
        "is_running": _is_running,
        "last_check_time": _last_check_time,
        "position": position
    }

def _monitor_loop():
    """监控主循环"""
    global _last_check_time
    
    # 导入交易函数
    try:
        from skills.okx_trading_demo import (
            okx_demo_get_ticker, 
            okx_demo_get_kline,
            okx_demo_place_order,
            okx_demo_get_position,
            okx_demo_get_account
        )
    except ImportError:
        # 尝试其他导入方式
        import importlib.util
        spec = importlib.util.spec_from_file_location("okx_trading_demo", "skills/okx_trading_demo.py")
        if spec:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            okx_demo_get_ticker = module.okx_demo_get_ticker
            okx_demo_get_kline = module.okx_demo_get_kline
            okx_demo_place_order = module.okx_demo_place_order
            okx_demo_get_position = module.okx_demo_get_position
            okx_demo_get_account = module.okx_demo_get_account
        else:
            _is_running = False
            return
    
    while _is_running:
        try:
            _last_check_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # 获取当前价格
            ticker_result = okx_demo_get_ticker(SYMBOL)
            if not ticker_result.get('success'):
                time.sleep(CHECK_INTERVAL)
                continue
            
            current_price = ticker_result['price']
            
            # 获取当前持仓
            position_result = okx_demo_get_position(SYMBOL)
            position_data = _load_position()
            
            has_position = False
            if position_result.get('success') and position_result.get('data'):
                for pos in position_result['data']:
                    if pos.get('contracts', 0) != 0:
                        has_position = True
                        position_data = {
                            "has_position": True,
                            "direction": pos.get('side'),
                            "entry_price": pos.get('entryPrice', 0),
                            "amount": pos.get('contracts', 0),
                            "leverage": pos.get('leverage', 0),
                            "unrealized_pnl": pos.get('unrealizedPnl', 0)
                        }
                        _save_position(position_data)
                        break
            
            if not has_position:
                position_data = {"has_position": False, "direction": None, "entry_price": 0, "amount": 0, "leverage": 0}
                _save_position(position_data)
            
            # 获取K线数据用于分析
            kline_result = okx_demo_get_kline(SYMBOL, "5m", 30)
            
            # 这里可以添加更复杂的策略分析
            # 目前先记录状态
            
        except Exception as e:
            pass
        
        # 等待下一次检查
        for _ in range(CHECK_INTERVAL):
            if not _is_running:
                break
            time.sleep(1)

def check_and_trade():
    """
    手动触发一次行情检查并交易
    
    返回:
        dict: 检查结果
    """
    try:
        from skills.okx_trading_demo import (
            okx_demo_get_ticker, 
            okx_demo_get_kline,
            okx_demo_place_order,
            okx_demo_get_position,
            okx_demo_get_account
        )
    except ImportError:
        import importlib.util
        spec = importlib.util.spec_from_file_location("okx_trading_demo", "skills/okx_trading_demo.py")
        if spec:
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            okx_demo_get_ticker = module.okx_demo_get_ticker
            okx_demo_get_kline = module.okx_demo_get_kline
            okx_demo_place_order = module.okx_demo_place_order
            okx_demo_get_position = module.okx_demo_get_position
            okx_demo_get_account = module.okx_demo_get_account
        else:
            return {"success": False, "error": "无法导入交易模块"}
    
    # 获取当前价格
    ticker = okx_demo_get_ticker(SYMBOL)
    if not ticker.get('success'):
        return {"success": False, "error": "获取价格失败"}
    
    current_price = ticker['price']
    
    # 获取K线
    kline = okx_demo_get_kline(SYMBOL, "5m", 30)
    
    # 获取持仓
    position = okx_demo_get_position(SYMBOL)
    
    return {
        "success": True,
        "price": current_price,
        "position": position.get('data', []),
        "kline_count": len(kline.get('data', []))
    }
