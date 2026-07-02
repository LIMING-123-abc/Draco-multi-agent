# pip install ccxt
"""
BTC永续合约自主交易技能 v3
基于长期记忆中的经验教训进行交易
"""
import json
import os
import math

def auto_trade_btc_v3():
    """
    自主交易主函数 - 每5分钟执行一次
    遵循长期记忆中的交易规则
    """
    result = {
        "action": "none",
        "reason": "",
        "details": {}
    }
    
    try:
        # 1. 检查当前持仓 - 直接调用函数
        pos_result = okx_demo_get_position()
        if not pos_result.get("success"):
            result["reason"] = f"获取持仓失败: {pos_result.get('error')}"
            return json.dumps(result)
        
        positions = pos_result.get("data", [])
        has_position = False
        current_position = None
        for p in positions:
            if p.get("contracts", 0) > 0:
                has_position = True
                current_position = p
                break
        
        result["details"]["has_position"] = has_position
        
        # 2. 获取当前价格 - 直接调用函数
        ticker = okx_demo_get_ticker()
        if not ticker.get("success"):
            result["reason"] = f"获取价格失败: {ticker.get('error')}"
            return json.dumps(result)
        
        current_price = ticker["price"]
        result["details"]["current_price"] = current_price
        
        # 3. 获取K线数据判断趋势 - 直接调用函数
        kline = okx_demo_get_kline(limit=30)
        if not kline.get("success"):
            result["reason"] = f"获取K线失败: {kline.get('error')}"
            return json.dumps(result)
        
        kdata = kline["data"]
        
        # 计算关键位
        highs = [k[2] for k in kdata[-20:]]
        lows = [k[3] for k in kdata[-20:]]
        closes = [k[4] for k in kdata[-20:]]
        
        recent_high = max(highs)
        recent_low = min(lows)
        avg_price = sum(closes) / len(closes)
        
        # 支撑阻力位
        support_zone_low = recent_low * 0.998
        support_zone_high = recent_low * 1.002
        resistance_zone_low = recent_high * 0.998
        resistance_zone_high = recent_high * 1.002
        
        result["details"]["support"] = round(support_zone_low, 1)
        result["details"]["resistance"] = round(resistance_zone_high, 1)
        result["details"]["avg_price"] = round(avg_price, 1)
        
        # 4. 仓位计算：20U × 10倍 = 200U名义价值
        position_size = math.floor(200 / current_price / 0.01) * 0.01
        if position_size < 0.01:
            position_size = 0.01
        
        result["details"]["position_size"] = position_size
        
        # 5. 如果有持仓，检查是否需要平仓
        if has_position:
            entry_price = current_position.get("entryPrice", 0)
            side = current_position.get("side", "")
            unrealized_pnl = current_position.get("unrealizedPnl", 0)
            
            if side == "long":
                profit_pct = (current_price - entry_price) / entry_price * 100 * 10  # 10倍杠杆
                
                # 止盈：盈利超过1.5%考虑提前止盈
                if profit_pct >= 1.5:
                    # 扣除手续费后仍有盈利
                    fee_est = position_size * 0.01 * current_price * 0.0005
                    if unrealized_pnl > fee_est * 2:
                        result["action"] = "close_long_tp"
                        result["reason"] = f"触及止盈区域，浮盈{profit_pct:.2f}%，扣除手续费后仍有盈利，提前平仓"
                
                # 止损：亏损超过1%或判断难以盈利
                elif profit_pct <= -1.0:
                    result["action"] = "close_long_sl"
                    result["reason"] = f"触及止损区域，亏损{profit_pct:.2f}%，判断难以盈利，执行止损"
                
                # 检查是否到达强阻力位，可能回调
                elif current_price >= resistance_zone_low:
                    result["action"] = "close_long_resistance"
                    result["reason"] = f"价格到达阻力位{round(resistance_zone_low,1)}附近，判断继续上涨难度大，提前止盈"
            
            elif side == "short":
                profit_pct = (entry_price - current_price) / entry_price * 100 * 10
                
                # 止盈
                if profit_pct >= 1.5:
                    fee_est = position_size * 0.01 * current_price * 0.0005
                    if unrealized_pnl > fee_est * 2:
                        result["action"] = "close_short_tp"
                        result["reason"] = f"触及止盈区域，浮盈{profit_pct:.2f}%，扣除手续费后仍有盈利，提前平仓"
                
                # 止损
                elif profit_pct <= -1.0:
                    result["action"] = "close_short_sl"
                    result["reason"] = f"触及止损区域，亏损{profit_pct:.2f}%，判断难以盈利，执行止损"
                
                # 到达强支撑位，可能反弹
                elif current_price <= support_zone_high:
                    result["action"] = "close_short_support"
                    result["reason"] = f"价格到达支撑位{round(support_zone_high,1)}附近，判断继续下跌难度大，提前止盈"
        
        # 6. 如果没有持仓，判断是否开仓
        else:
            # 做多条件：价格回调至支撑位附近
            if support_zone_low <= current_price <= support_zone_high:
                # 检查是否是回调（最近几根K线在下跌）
                last_3_closes = [k[4] for k in kdata[-3:]]
                if last_3_closes[0] > last_3_closes[-1]:
                    result["action"] = "open_long"
                    result["reason"] = f"价格回调至支撑位{round(support_zone_low,1)}-{round(support_zone_high,1)}，出现回调信号，开多单"
                    result["details"]["order_type"] = "market"
                    result["details"]["side"] = "buy"
                    result["details"]["amount"] = position_size
                    result["details"]["leverage"] = 10
                    # 止盈止损
                    result["details"]["tp_price"] = round(current_price * 1.02, 1)
                    result["details"]["sl_price"] = round(current_price * 0.99, 1)
            
            # 做空条件：价格反弹至阻力位附近
            elif resistance_zone_low <= current_price <= resistance_zone_high:
                # 检查是否是反弹（最近几根K线在上涨）
                last_3_closes = [k[4] for k in kdata[-3:]]
                if last_3_closes[0] < last_3_closes[-1]:
                    result["action"] = "open_short"
                    result["reason"] = f"价格反弹至阻力位{round(resistance_zone_low,1)}-{round(resistance_zone_high,1)}，出现滞涨信号，开空单"
                    result["details"]["order_type"] = "market"
                    result["details"]["side"] = "sell"
                    result["details"]["amount"] = position_size
                    result["details"]["leverage"] = 10
                    result["details"]["tp_price"] = round(current_price * 0.98, 1)
                    result["details"]["sl_price"] = round(current_price * 1.01, 1)
            
            else:
                result["reason"] = f"当前价格${current_price}不在关键位，等待回调至支撑或反弹至阻力"
        
        return json.dumps(result)
    
    except Exception as e:
        return json.dumps({"action": "error", "reason": f"执行异常: {str(e)}", "details": {}})
