import requests
import json
from datetime import datetime

def weather_query(city: str, api_key: str = None) -> str:
    """
    查询指定城市的当前天气。
    
    参数:
        city: 城市名称（中文或英文，如 "北京"、"Shanghai"）
        api_key: OpenWeatherMap API Key（可选，默认使用内置测试key）
    
    返回:
        天气信息的字符串描述
    """
    # 如果没有提供api_key，使用一个占位key（用户需自行替换）
    key = api_key or "YOUR_API_KEY_HERE"
    
    # 先尝试用城市名直接查询
    url = f"https://api.openweathermap.org/data/2.5/weather?q={city}&appid={key}&lang=zh_cn&units=metric"
    
    try:
        resp = requests.get(url, timeout=10)
        data = resp.json()
        
        if resp.status_code != 200:
            return f"查询失败：{data.get('message', '未知错误')}"
        
        # 解析数据
        weather_desc = data['weather'][0]['description']
        temp = data['main']['temp']
        feels_like = data['main']['feels_like']
        humidity = data['main']['humidity']
        wind_speed = data['wind']['speed']
        city_name = data['name']
        country = data['sys'].get('country', '')
        
        result = (
            f"📍 {city_name}, {country}\n"
            f"🌤 天气：{weather_desc}\n"
            f"🌡 温度：{temp}°C（体感 {feels_like}°C）\n"
            f"💧 湿度：{humidity}%\n"
            f"💨 风速：{wind_speed} m/s\n"
            f"⏱ 更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        return result
        
    except requests.exceptions.RequestException as e:
        return f"网络请求失败：{e}"
    except Exception as e:
        return f"解析天气数据时出错：{e}"


# 简单测试
if __name__ == "__main__":
    print(weather_query("北京"))
