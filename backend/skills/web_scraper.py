"""
网页内容抓取技能 - 使用内置库 urllib 和 re，无需外部依赖
"""
import urllib.request
import urllib.error
import re
from typing import Optional

def fetch_webpage(url: str, timeout: int = 10) -> str:
    """
    抓取指定URL的网页内容（纯文本形式）
    
    参数:
        url: 网页URL
        timeout: 超时时间（秒），默认10秒
    
    返回:
        网页的文本内容字符串
    """
    try:
        # 设置请求头，模拟浏览器访问
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        req = urllib.request.Request(url, headers=headers)
        
        with urllib.request.urlopen(req, timeout=timeout) as response:
            html_content = response.read().decode('utf-8', errors='ignore')
            
        return html_content
    except urllib.error.HTTPError as e:
        return f"HTTP错误: {e.code} - {e.reason}"
    except urllib.error.URLError as e:
        return f"URL错误: {e.reason}"
    except Exception as e:
        return f"抓取失败: {str(e)}"

def extract_text_from_html(html: str) -> str:
    """
    从HTML中提取纯文本内容
    
    参数:
        html: HTML字符串
    
    返回:
        提取出的纯文本
    """
    # 移除script和style标签及其内容
    text = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL | re.IGNORECASE)
    text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
    
    # 移除所有HTML标签
    text = re.sub(r'<[^>]+>', ' ', text)
    
    # 处理HTML实体
    text = text.replace('&nbsp;', ' ')
    text = text.replace('&amp;', '&')
    text = text.replace('&lt;', '<')
    text = text.replace('&gt;', '>')
    text = text.replace('&quot;', '"')
    text = text.replace('&#39;', "'")
    
    # 将多个空白字符合并为一个空格
    text = re.sub(r'\s+', ' ', text)
    
    # 按句号、问号、感叹号等分割，形成段落
    lines = re.split(r'[。！？\n]', text)
    lines = [line.strip() for line in lines if line.strip()]
    
    return '\n'.join(lines)

def scrape_web_content(url: str, extract_text: bool = True) -> str:
    """
    抓取网页内容并返回
    
    参数:
        url: 网页URL
        extract_text: 是否提取纯文本（True）或返回原始HTML（False）
    
    返回:
        网页内容字符串
    """
    html = fetch_webpage(url)
    
    if html.startswith("HTTP错误") or html.startswith("URL错误") or html.startswith("抓取失败"):
        return html
    
    if extract_text:
        return extract_text_from_html(html)
    else:
        return html
