"""
人民日报新闻抓取技能
抓取人民日报电子版（http://paper.people.com.cn/）的新闻
"""
import requests
import re
import json
from datetime import datetime

def get_people_daily_news(date_str=None, count=5):
    """
    抓取人民日报指定日期的新闻标题和链接
    
    参数:
        date_str: 日期字符串，格式 YYYY-MM-DD，默认为今天
        count: 返回新闻条数，默认5条
    
    返回:
        新闻列表字符串
    """
    if date_str is None:
        date_str = datetime.now().strftime("%Y-%m-%d")
    
    # 转换日期格式为 YYYYMM/DD
    date_parts = date_str.split("-")
    year_month = date_parts[0] + date_parts[1]
    day = date_parts[2]
    
    url = f"http://paper.people.com.cn/rmrb/html/{year_month}/{day}/nbs.D110000renmrb_01.htm"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=10)
        response.encoding = "utf-8"
        
        if response.status_code != 200:
            return f"无法获取人民日报新闻，状态码：{response.status_code}，日期可能没有对应版面。"
        
        html = response.text
        
        # 尝试用正则提取新闻标题和链接
        # 人民日报页面结构：<a href="..." target="_blank">标题</a>
        news_items = []
        
        # 匹配新闻链接和标题
        pattern = r'<a\s+href="([^"]+)"\s+target="_blank">([^<]+)</a>'
        matches = re.findall(pattern, html)
        
        for href, title in matches:
            title = title.strip()
            if title and len(title) > 2:  # 过滤太短的文本
                # 补全链接
                if href.startswith("http"):
                    full_url = href
                else:
                    full_url = f"http://paper.people.com.cn/rmb/html/{year_month}/{day}/{href}"
                news_items.append({"title": title, "url": full_url})
        
        # 如果正则没匹配到，尝试其他模式
        if not news_items:
            # 尝试匹配 <li> 中的链接
            pattern2 = r'<li[^>]*>.*?<a[^>]*href="([^"]+)"[^>]*>([^<]+)</a>.*?</li>'
            matches2 = re.findall(pattern2, html, re.DOTALL)
            for href, title in matches2:
                title = title.strip()
                if title and len(title) > 2:
                    if href.startswith("http"):
                        full_url = href
                    else:
                        full_url = f"http://paper.people.com.cn/rmb/html/{year_month}/{day}/{href}"
                    news_items.append({"title": title, "url": full_url})
        
        # 去重
        seen_titles = set()
        unique_items = []
        for item in news_items:
            if item["title"] not in seen_titles:
                seen_titles.add(item["title"])
                unique_items.append(item)
        
        if not unique_items:
            return f"未找到 {date_str} 的人民日报新闻内容，可能当天无出版或页面结构已变化。"
        
        result = f"📰 人民日报新闻 ({date_str})\n"
        result += "=" * 40 + "\n"
        
        for i, item in enumerate(unique_items[:count], 1):
            result += f"{i}. {item['title']}\n"
            result += f"   链接: {item['url']}\n\n"
        
        result += f"共找到 {len(unique_items)} 条新闻，显示前 {min(count, len(unique_items))} 条。"
        return result
    
    except requests.exceptions.RequestException as e:
        return f"请求人民日报网站失败: {str(e)}"
    except Exception as e:
        return f"抓取人民日报新闻时出错: {str(e)}"


def get_people_daily_today():
    """获取今天的人民日报新闻（快捷方式）"""
    return get_people_daily_news()


# 如果直接运行，测试功能
if __name__ == "__main__":
    print(get_people_daily_today())
