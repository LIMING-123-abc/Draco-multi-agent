"""
增强版爬虫技能 - 支持多种爬取策略
"""
import requests
import re
from html.parser import HTMLParser

class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self._text = []
        self._skip = False
        self._skip_tags = {'script', 'style', 'noscript', 'iframe', 'svg'}
        
    def handle_starttag(self, tag, attrs):
        if tag in self._skip_tags:
            self._skip = True
            
    def handle_endtag(self, tag):
        if tag in self._skip_tags:
            self._skip = False
            
    def handle_data(self, data):
        if not self._skip:
            text = data.strip()
            if text:
                self._text.append(text)
                
    def get_text(self):
        return '\n'.join(self._text)


def extract_text_from_html(html_content):
    """从HTML中提取纯文本"""
    extractor = _TextExtractor()
    extractor.feed(html_content)
    return extractor.get_text()


def smart_scrape(url, timeout=15, headers=None):
    """
    智能爬取网页内容
    
    参数:
        url: 目标URL
        timeout: 超时时间（秒），默认15秒
        headers: 自定义请求头（可选）
    
    返回:
        包含爬取结果的字典: {"success": bool, "text": str, "error": str}
    """
    if headers is None:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                          '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
        }
    
    try:
        response = requests.get(url, headers=headers, timeout=timeout)
        response.raise_for_status()
        
        # 尝试检测编码
        if response.encoding and response.encoding.lower() == 'iso-8859-1':
            response.encoding = response.apparent_encoding or 'utf-8'
        
        html = response.text
        text = extract_text_from_html(html)
        
        return {
            "success": True,
            "text": text,
            "html": html,
            "error": None
        }
    except requests.exceptions.Timeout:
        return {
            "success": False,
            "text": "",
            "error": f"请求超时（{timeout}秒）"
        }
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "text": "",
            "error": "连接失败，请检查网络或URL"
        }
    except requests.exceptions.HTTPError as e:
        return {
            "success": False,
            "text": "",
            "error": f"HTTP错误: {e.response.status_code}"
        }
    except Exception as e:
        return {
            "success": False,
            "text": "",
            "error": f"爬取失败: {str(e)}"
        }


def search_and_scrape(query, search_engine="bing", count=5):
    """
    搜索并爬取结果
    
    参数:
        query: 搜索关键词
        search_engine: 搜索引擎（bing/google），默认bing
        count: 返回结果数量，默认5条
    
    返回:
        搜索结果列表
    """
    if search_engine == "bing":
        url = f"https://www.bing.com/search?q={query}&count={count}"
    else:
        url = f"https://www.google.com/search?q={query}&num={count}"
    
    result = smart_scrape(url)
    if not result["success"]:
        return [f"搜索失败: {result['error']}"]
    
    text = result["text"]
    lines = text.split('\n')
    
    # 提取可能包含结果的段落
    results = []
    current = []
    for line in lines:
        line = line.strip()
        if not line:
            if current:
                results.append(' '.join(current))
                current = []
        else:
            current.append(line)
    
    if current:
        results.append(' '.join(current))
    
    # 过滤掉太短的行和明显不是结果的行
    filtered = []
    for r in results:
        if len(r) > 30 and not any(skip in r for skip in ['Cookie', 'Privacy', 'Sign in']):
            filtered.append(r)
    
    return filtered[:count]


def scrape_with_retry(url, max_retries=3, timeout=15):
    """
    带重试机制的爬取
    
    参数:
        url: 目标URL
        max_retries: 最大重试次数，默认3次
        timeout: 超时时间（秒），默认15秒
    
    返回:
        爬取结果字典
    """
    last_error = None
    for attempt in range(max_retries):
        result = smart_scrape(url, timeout=timeout)
        if result["success"]:
            return result
        last_error = result["error"]
    
    return {
        "success": False,
        "text": "",
        "error": f"重试{max_retries}次后仍失败: {last_error}"
    }


def enhanced_fetch_webpage(url, timeout=15):
    """
    增强版网页抓取（兼容旧接口）
    
    参数:
        url: 网页URL
        timeout: 超时时间（秒），默认15秒
    
    返回:
        网页文本内容
    """
    result = smart_scrape(url, timeout=timeout)
    if result["success"]:
        return result["text"]
    return f"抓取失败: {result['error']}"
