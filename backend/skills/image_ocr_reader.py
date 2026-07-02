"""
图片内容解析技能 - 使用OCR技术识别图片中的文字
依赖: pip install pillow pytesseract
"""

import base64
import io
import json
import os
import tempfile
from typing import Optional, Union

def analyze_image(image_path: str = None, image_url: str = None, image_base64: str = None) -> dict:
    """
    解析图片内容，提取其中的文字信息
    
    参数:
        image_path: 本地图片路径
        image_url: 图片URL
        image_base64: Base64编码的图片数据
    
    返回:
        dict: {"success": bool, "text": str, "error": str}
    """
    try:
        # 尝试导入PIL
        try:
            from PIL import Image
        except ImportError:
            return {"success": False, "text": "", "error": "缺少Pillow库，请安装: pip install pillow"}
        
        # 尝试导入pytesseract
        try:
            import pytesseract
        except ImportError:
            return {"success": False, "text": "", "error": "缺少pytesseract库，请安装: pip install pytesseract"}
        
        img = None
        
        if image_path:
            if not os.path.exists(image_path):
                return {"success": False, "text": "", "error": f"图片文件不存在: {image_path}"}
            img = Image.open(image_path)
        elif image_url:
            try:
                import requests
                resp = requests.get(image_url, timeout=15)
                resp.raise_for_status()
                img = Image.open(io.BytesIO(resp.content))
            except Exception as e:
                return {"success": False, "text": "", "error": f"下载图片失败: {str(e)}"}
        elif image_base64:
            try:
                img_data = base64.b64decode(image_base64)
                img = Image.open(io.BytesIO(img_data))
            except Exception as e:
                return {"success": False, "text": "", "error": f"解码Base64图片失败: {str(e)}"}
        else:
            return {"success": False, "text": "", "error": "请提供image_path、image_url或image_base64之一"}
        
        if img is None:
            return {"success": False, "text": "", "error": "无法加载图片"}
        
        # 使用pytesseract进行OCR识别
        try:
            text = pytesseract.image_to_string(img, lang='chi_sim+eng')
            return {
                "success": True,
                "text": text.strip(),
                "error": ""
            }
        except Exception as e:
            return {"success": False, "text": "", "error": f"OCR识别失败: {str(e)}"}
    
    except Exception as e:
        return {"success": False, "text": "", "error": f"未知错误: {str(e)}"}


def extract_image_metadata(image_path: str = None, image_base64: str = None) -> dict:
    """
    提取图片元数据（尺寸、格式、模式等）
    
    参数:
        image_path: 本地图片路径
        image_base64: Base64编码的图片数据
    
    返回:
        dict: 包含图片元数据的字典
    """
    try:
        from PIL import Image
        import io
        
        img = None
        if image_path:
            if not os.path.exists(image_path):
                return {"success": False, "error": f"图片文件不存在: {image_path}"}
            img = Image.open(image_path)
        elif image_base64:
            img_data = base64.b64decode(image_base64)
            img = Image.open(io.BytesIO(img_data))
        else:
            return {"success": False, "error": "请提供image_path或image_base64"}
        
        return {
            "success": True,
            "format": img.format,
            "size": img.size,
            "mode": img.mode,
            "width": img.width,
            "height": img.height,
            "info": str(img.info) if img.info else ""
        }
    except Exception as e:
        return {"success": False, "error": f"提取元数据失败: {str(e)}"}
