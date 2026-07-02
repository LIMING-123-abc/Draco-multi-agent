"""
Playwright 通用网页抓取技能
模拟真人浏览器访问，抓取动态加载内容，处理简单反爬虫
"""
import asyncio
import random
import re
from typing import Optional, Dict, Any

try:
    from playwright.async_api import async_playwright
except ImportError:
    async_playwright = None

async def playwright_scrape(
    url: str,
    wait_selector: Optional[str] = None,
    wait_time: int = 3,
    scroll: bool = False,
    screenshot: bool = False,
    timeout: int = 30000,
    user_agent: Optional[str] = None,
    headless: bool = True,
    extract_text: bool = True
) -> Dict[str, Any]:
    """
    使用 Playwright 模拟真人浏览器抓取网页
    
    参数:
        url: 目标URL
        wait_selector: 等待特定CSS选择器出现后再抓取
        wait_time: 等待时间（秒），默认3秒
        scroll: 是否滚动页面以加载更多内容
        screenshot: 是否截图（返回base64）
        timeout: 超时时间（毫秒），默认30秒
        user_agent: 自定义User-Agent
        headless: 是否无头模式
        extract_text: 是否提取纯文本
    
    返回:
        {"success": bool, "text": str, "title": str, "screenshot": str or None, "error": str}
    """
    if async_playwright is None:
        return {"success": False, "text": "", "title": "", "screenshot": None, "error": "Playwright 未安装，请执行: pip install playwright && playwright install chromium"}
    
    result = {"success": False, "text": "", "title": "", "screenshot": None, "error": ""}
    
    try:
        async with async_playwright() as p:
            # 模拟真实浏览器配置
            browser = await p.chromium.launch(
                headless=headless,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                ]
            )
            
            # 创建上下文，模拟真实浏览器指纹
            context = await browser.new_context(
                viewport={"width": random.choice([1366, 1440, 1920]), "height": random.choice([768, 900, 1080])},
                user_agent=user_agent or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                locale="zh-CN",
                timezone_id="Asia/Shanghai",
                permissions=["geolocation"],
                geolocation={"latitude": 39.9042, "longitude": 116.4074},
            )
            
            page = await context.new_page()
            
            # 注入反检测脚本
            await page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
                Object.defineProperty(navigator, 'plugins', { get: () => [1, 2, 3, 4, 5] });
                Object.defineProperty(navigator, 'languages', { get: () => ['zh-CN', 'zh', 'en'] });
                window.chrome = { runtime: {} };
            """)
            
            # 访问页面
            await page.goto(url, wait_until="networkidle", timeout=timeout)
            
            # 等待指定元素
            if wait_selector:
                try:
                    await page.wait_for_selector(wait_selector, timeout=10000)
                except:
                    pass
            
            # 模拟人类行为：随机等待
            await asyncio.sleep(random.uniform(1, wait_time))
            
            # 模拟滚动
            if scroll:
                for _ in range(random.randint(2, 5)):
                    await page.evaluate("window.scrollBy(0, window.innerHeight * 0.7)")
                    await asyncio.sleep(random.uniform(0.5, 1.5))
                # 滚回顶部
                await page.evaluate("window.scrollTo(0, 0)")
                await asyncio.sleep(0.5)
            
            # 获取页面标题
            title = await page.title()
            result["title"] = title
            
            # 截图
            if screenshot:
                screenshot_bytes = await page.screenshot(full_page=True)
                import base64
                result["screenshot"] = base64.b64encode(screenshot_bytes).decode("utf-8")
            
            # 提取内容
            if extract_text:
                text = await page.evaluate("""
                    () => {
                        // 移除无用元素
                        const removes = ['script', 'style', 'noscript', 'iframe', 'svg', 'nav', 'footer', 'header'];
                        removes.forEach(tag => {
                            document.querySelectorAll(tag).forEach(el => el.remove());
                        });
                        return document.body ? document.body.innerText : '';
                    }
                """)
                # 清理多余空白
                text = re.sub(r'\n\s*\n', '\n', text)
                text = text.strip()
                result["text"] = text
            else:
                html = await page.content()
                result["text"] = html
            
            result["success"] = True
            
            await browser.close()
    
    except Exception as e:
        result["error"] = str(e)
    
    return result


async def playwright_scrape_simple(url: str, **kwargs) -> str:
    """简化版：直接返回文本内容"""
    result = await playwright_scrape(url, **kwargs)
    if result["success"]:
        return result["text"]
    return f"抓取失败: {result['error']}"


# 导出函数
__all__ = ["playwright_scrape", "playwright_scrape_simple"]
