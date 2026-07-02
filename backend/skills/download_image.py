"""
图片下载技能 - 支持从URL下载图片到本地
"""
import requests
import os
from urllib.parse import urlparse
import re
from typing import Optional

def download_image(url: str, save_path: Optional[str] = None, filename: Optional[str] = None) -> dict:
    """
    从URL下载图片到本地
    
    参数:
        url: 图片的URL地址
        save_path: 保存目录，默认为当前目录下的 downloads 文件夹
        filename: 保存的文件名（不含路径），默认从URL自动提取
    
    返回:
        dict: {"success": bool, "filepath": str, "error": str}
    """
    try:
        # 设置保存目录
        if save_path is None:
            save_path = os.path.join(os.getcwd(), "downloads")
        os.makedirs(save_path, exist_ok=True)
        
        # 自动提取文件名
        if filename is None:
            # 从URL提取文件名
            parsed_url = urlparse(url)
            path = parsed_url.path
            filename = os.path.basename(path)
            # 如果没有扩展名或扩展名不是图片格式，使用默认名
            if not filename or '.' not in filename:
                filename = "downloaded_image.jpg"
            # 确保扩展名是图片格式
            valid_exts = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.svg', '.ico']
            ext = os.path.splitext(filename)[1].lower()
            if ext not in valid_exts:
                filename = filename + '.jpg'
        
        # 下载图片
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30, stream=True)
        response.raise_for_status()
        
        # 检查Content-Type是否为图片
        content_type = response.headers.get('Content-Type', '')
        if 'image' not in content_type:
            return {"success": False, "filepath": "", "error": f"URL返回的不是图片，Content-Type: {content_type}"}
        
        # 保存文件
        filepath = os.path.join(save_path, filename)
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        
        # 获取文件大小
        file_size = os.path.getsize(filepath)
        
        return {
            "success": True,
            "filepath": filepath,
            "filename": filename,
            "size_bytes": file_size,
            "error": ""
        }
        
    except requests.exceptions.RequestException as e:
        return {"success": False, "filepath": "", "error": f"下载失败: {str(e)}"}
    except Exception as e:
        return {"success": False, "filepath": "", "error": f"未知错误: {str(e)}"}


def download_images_from_urls(urls: list, save_path: Optional[str] = None) -> list:
    """
    批量下载多张图片
    
    参数:
        urls: 图片URL列表
        save_path: 保存目录
    
    返回:
        list: 每个图片的下载结果字典列表
    """
    results = []
    for i, url in enumerate(urls):
        result = download_image(url, save_path)
        results.append(result)
    return results


def extract_and_download_images_from_page(page_url: str, save_path: Optional[str] = None, max_images: int = 10) -> dict:
    """
    从网页中提取所有图片并下载
    
    参数:
        page_url: 网页URL
        save_path: 保存目录
        max_images: 最大下载图片数量
    
    返回:
        dict: 包含下载结果的字典
    """
    try:
        import requests
        from bs4 import BeautifulSoup
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(page_url, headers=headers, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        img_tags = soup.find_all('img')
        
        downloaded = []
        count = 0
        for img in img_tags:
            if count >= max_images:
                break
                
            src = img.get('src') or img.get('data-src')
            if not src:
                continue
            
            # 处理相对路径
            if src.startswith('//'):
                src = 'https:' + src
            elif src.startswith('/'):
                from urllib.parse import urlparse
                parsed = urlparse(page_url)
                src = f"{parsed.scheme}://{parsed.netloc}{src}"
            elif not src.startswith('http'):
                from urllib.parse import urljoin
                src = urljoin(page_url, src)
            
            result = download_image(src, save_path)
            if result['success']:
                downloaded.append(result)
                count += 1
        
        return {
            "success": True,
            "total_found": len(img_tags),
            "downloaded": len(downloaded),
            "results": downloaded,
            "error": ""
        }
        
    except ImportError:
        return {"success": False, "error": "需要安装BeautifulSoup: pip install beautifulsoup4"}
    except Exception as e:
        return {"success": False, "error": f"提取图片失败: {str(e)}"}
