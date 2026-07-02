"""
图片内容解析技能 - 使用OCR技术独立解析图片中的文字内容
不依赖任何大模型API，完全本地运行
依赖: pytesseract, Pillow
"""

import os
import base64
import tempfile
from PIL import Image
import pytesseract

# 尝试设置tesseract路径（常见安装位置）
TESSERACT_PATHS = [
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
    '/usr/bin/tesseract',
    '/usr/local/bin/tesseract',
]

for path in TESSERACT_PATHS:
    if os.path.exists(path):
        pytesseract.pytesseract.tesseract_cmd = path
        break

def parse_image_text(image_path: str = None, image_base64: str = None, image_url: str = None, lang: str = 'chi_sim+eng') -> dict:
    """
    解析图片中的文字内容（纯本地OCR，不依赖大模型）
    
    参数:
        image_path: 本地图片路径
        image_base64: Base64编码的图片数据
        image_url: 图片URL（暂不支持，请使用本地路径或base64）
        lang: OCR语言，默认中文+英文，可选 'eng'（仅英文）、'chi_sim'（仅中文）
    
    返回:
        dict: {"success": bool, "text": str, "error": str, "details": dict}
    """
    try:
        img = None
        
        if image_path:
            if not os.path.exists(image_path):
                return {"success": False, "text": "", "error": f"图片文件不存在: {image_path}", "details": {}}
            img = Image.open(image_path)
        
        elif image_base64:
            try:
                img_data = base64.b64decode(image_base64)
                with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                    tmp.write(img_data)
                    tmp_path = tmp.name
                img = Image.open(tmp_path)
                os.unlink(tmp_path)
            except Exception as e:
                return {"success": False, "text": "", "error": f"Base64解码失败: {str(e)}", "details": {}}
        
        else:
            return {"success": False, "text": "", "error": "请提供 image_path 或 image_base64", "details": {}}
        
        if img is None:
            return {"success": False, "text": "", "error": "无法打开图片", "details": {}}
        
        # 获取图片基本信息
        img_info = {
            "format": img.format or "unknown",
            "size": f"{img.width}x{img.height}",
            "mode": img.mode,
        }
        
        # 图片预处理：转为灰度图以提高OCR准确率
        if img.mode != 'L':
            img = img.convert('L')
        
        # 执行OCR识别
        try:
            text = pytesseract.image_to_string(img, lang=lang)
        except Exception as e:
            # 如果指定语言失败，尝试仅用英文
            try:
                text = pytesseract.image_to_string(img, lang='eng')
                img_info["fallback_lang"] = "eng"
            except Exception as e2:
                return {
                    "success": False, 
                    "text": "", 
                    "error": f"OCR识别失败: {str(e)}，备用方案也失败: {str(e2)}",
                    "details": img_info
                }
        
        # 获取更详细的数据（单词级别）
        try:
            data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
            word_count = len([w for w in data['text'] if w.strip()])
            confidences = [int(c) for c in data['conf'] if c != '-1']
            avg_confidence = sum(confidences) / len(confidences) if confidences else 0
        except:
            word_count = len(text.split())
            avg_confidence = 0
        
        details = {
            **img_info,
            "word_count": word_count,
            "avg_confidence": round(avg_confidence, 1),
            "lang_used": lang,
        }
        
        cleaned_text = text.strip()
        
        return {
            "success": True,
            "text": cleaned_text,
            "error": "",
            "details": details
        }
    
    except Exception as e:
        return {"success": False, "text": "", "error": f"解析失败: {str(e)}", "details": {}}


def parse_image_metadata(image_path: str = None, image_base64: str = None) -> dict:
    """
    提取图片元数据（不依赖OCR）
    
    参数:
        image_path: 本地图片路径
        image_base64: Base64编码的图片数据
    
    返回:
        dict: 包含图片元数据的字典
    """
    try:
        img = None
        
        if image_path:
            if not os.path.exists(image_path):
                return {"success": False, "error": f"图片文件不存在: {image_path}"}
            img = Image.open(image_path)
        
        elif image_base64:
            try:
                img_data = base64.b64decode(image_base64)
                with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp:
                    tmp.write(img_data)
                    tmp_path = tmp.name
                img = Image.open(tmp_path)
                os.unlink(tmp_path)
            except Exception as e:
                return {"success": False, "error": f"Base64解码失败: {str(e)}"}
        
        else:
            return {"success": False, "error": "请提供 image_path 或 image_base64"}
        
        if img is None:
            return {"success": False, "error": "无法打开图片"}
        
        return {
            "success": True,
            "format": img.format or "unknown",
            "size": f"{img.width}x{img.height}",
            "width": img.width,
            "height": img.height,
            "mode": img.mode,
            "info": str(img.info) if img.info else "无额外信息"
        }
    
    except Exception as e:
        return {"success": False, "error": f"提取元数据失败: {str(e)}"}
