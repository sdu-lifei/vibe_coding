#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PPT模板9宫格预览图生成器
从夸克网盘下载PPT模板，生成带标题的9宫格预览图
"""

import json
import os
import sys
import time
import shutil
import requests
import tempfile
import logging
from typing import List, Dict, Optional, Tuple
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import colorsys

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ppt_preview.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)


class QuarkDownloader:
    """夸克网盘文件下载器"""
    
    def __init__(self, cookie: str, timeout: int = 30):
        self.cookie = cookie
        self.timeout = timeout
        self.session = requests.Session()
        self.base_url = "https://drive-pc.quark.cn"
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            'Cookie': self.cookie,
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Origin': 'https://pan.quark.cn',
            'Referer': 'https://pan.quark.cn/',
        }
    
    def _get_params(self) -> Dict[str, str]:
        """获取通用请求参数"""
        return {
            "pr": "ucpro",
            "fr": "pc",
            "__dt": int(time.time() * 1000),
            "__t": int(time.time()),
        }
    
    def get_file_list(self, folder_id: str = "0") -> List[Dict]:
        """获取文件列表"""
        url = f"{self.base_url}/1/clouddrive/file/sort"
        
        params = {
            'pdir_fid': folder_id,
            '_page': 1,
            '_size': 100,
            '_fetch_total': 1,
            '_fetch_sub_dirs': 0,
            '_sort': 'file_type:asc,updated_at:desc'
        }
        params.update(self._get_params())
        
        try:
            response = self.session.get(url, params=params, headers=self._get_headers(), timeout=self.timeout)
            result = response.json()
            
            if result.get('code') == 0 or result.get('code') == "OK":
                data = result.get('data', {})
                files = data.get('list', [])
                return files
        except Exception as e:
            logging.error(f"获取文件列表失败: {e}")
        
        return []
    
    def find_folder_by_path(self, target_path: str) -> Optional[str]:
        """根据路径查找文件夹ID"""
        parts = target_path.strip('/').split('/')
        current_id = "0"
        
        for part in parts:
            files = self.get_file_list(current_id)
            found = False
            for file in files:
                if file.get('file_name') == part and file.get('dir', False):
                    current_id = file.get('fid')
                    found = True
                    break
            
            if not found:
                logging.error(f"未找到目录: {part}")
                return None
        
        return current_id
    
    def get_download_url(self, fid: str) -> Optional[str]:
        """获取文件下载URL"""
        url = f"{self.base_url}/1/clouddrive/file/download"
        
        params = self._get_params()
        json_data = {
            "fids": [fid]
        }
        
        try:
            response = self.session.post(url, params=params, json=json_data, headers=self._get_headers(), timeout=self.timeout)
            result = response.json()
            
            if result.get('code') == 0 or result.get('code') == "OK":
                data = result.get('data', [])
                if data and len(data) > 0:
                    return data[0].get('download_url')
        except Exception as e:
            logging.error(f"获取下载URL失败: {e}")
        
        return None
    
    def download_file(self, fid: str, save_path: str) -> bool:
        """下载文件到指定路径"""
        download_url = self.get_download_url(fid)
        if not download_url:
            logging.error(f"无法获取下载URL: {fid}")
            return False
        
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Cookie': self.cookie
            }
            
            response = self.session.get(download_url, headers=headers, stream=True, timeout=120)
            
            if response.status_code == 200:
                with open(save_path, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                logging.info(f"文件下载成功: {save_path}")
                return True
            else:
                logging.error(f"下载失败, 状态码: {response.status_code}")
        except Exception as e:
            logging.error(f"下载文件失败: {e}")
        
        return False


class PPTConverter:
    """PPT转图片转换器 (使用PowerPoint COM接口)"""
    
    def __init__(self):
        self.powerpoint = None
    
    def _init_powerpoint(self):
        """初始化PowerPoint应用"""
        if self.powerpoint is None:
            try:
                import comtypes.client
                self.powerpoint = comtypes.client.CreateObject("PowerPoint.Application")
                self.powerpoint.Visible = 1  # 可见但最小化
            except Exception as e:
                logging.error(f"无法启动PowerPoint: {e}")
                raise
    
    def convert_to_images(self, ppt_path: str, output_dir: str, max_slides: int = 9) -> Tuple[List[str], Optional[Tuple[int, int, int]]]:
        """
        将PPT转换为图片
        返回: (图片路径列表, 主题色RGB元组)
        """
        self._init_powerpoint()
        
        ppt_path = os.path.abspath(ppt_path)
        output_dir = os.path.abspath(output_dir)
        os.makedirs(output_dir, exist_ok=True)
        
        image_paths = []
        theme_color = None
        
        try:
            presentation = self.powerpoint.Presentations.Open(ppt_path, WithWindow=False)
            total_slides = presentation.Slides.Count
            slides_to_export = min(total_slides, max_slides)
            
            logging.info(f"PPT共{total_slides}页，将导出前{slides_to_export}页")
            
            for i in range(1, slides_to_export + 1):
                slide = presentation.Slides(i)
                img_path = os.path.join(output_dir, f"slide_{i:02d}.png")
                
                # 导出幻灯片为图片
                slide.Export(img_path, "PNG", 1920, 1080)
                image_paths.append(img_path)
                
                # 从第一页提取主题色
                if i == 1:
                    theme_color = self._extract_theme_color(img_path)
            
            presentation.Close()
            logging.info(f"成功导出{len(image_paths)}张图片")
            
        except Exception as e:
            logging.error(f"PPT转换失败: {e}")
            raise
        
        return image_paths, theme_color
    
    def _extract_theme_color(self, image_path: str) -> Tuple[int, int, int]:
        """从图片提取主题色"""
        try:
            img = Image.open(image_path)
            img = img.resize((100, 100))  # 缩小以加速处理
            pixels = list(img.getdata())
            
            # 统计颜色频率
            color_counts = {}
            for pixel in pixels:
                if len(pixel) >= 3:
                    # 忽略接近白色和黑色的颜色
                    r, g, b = pixel[:3]
                    if (r + g + b) > 680 or (r + g + b) < 80:
                        continue
                    
                    # 量化颜色
                    key = (r // 32 * 32, g // 32 * 32, b // 32 * 32)
                    color_counts[key] = color_counts.get(key, 0) + 1
            
            if color_counts:
                # 返回出现最多的颜色
                dominant = max(color_counts, key=color_counts.get)
                return dominant
            
        except Exception as e:
            logging.warning(f"提取主题色失败: {e}")
        
        # 默认返回一个优雅的蓝色
        return (64, 128, 200)
    
    def close(self):
        """关闭PowerPoint"""
        if self.powerpoint:
            try:
                self.powerpoint.Quit()
            except:
                pass
            self.powerpoint = None


class PreviewComposer:
    """预览图合成器 - 竖向单列布局（参考preview.png样式）"""
    
    def __init__(self):
        self.output_width = 1600      # 输出宽度（提高分辨率）
        self.slide_padding = 4        # 幻灯片之间的间距（减小）
        self.margin = 10              # 边距
    
    def _get_font(self, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
        """获取字体"""
        font_names = [
            "msyh.ttc",      # 微软雅黑
            "msyhbd.ttc",    # 微软雅黑粗体
            "simhei.ttf",    # 黑体
            "simsun.ttc",    # 宋体
        ]
        
        for font_name in font_names:
            try:
                # Windows字体路径
                font_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', font_name)
                if os.path.exists(font_path):
                    return ImageFont.truetype(font_path, size)
            except:
                continue
        
        # 回退到默认字体
        return ImageFont.load_default()
    
    def _adjust_color_brightness(self, color: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
        """调整颜色亮度"""
        r, g, b = color
        # 转换到HSL
        h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
        # 调整亮度
        l = max(0, min(1, l * factor))
        # 转回RGB
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        return (int(r * 255), int(g * 255), int(b * 255))
    
    def _create_gradient_background(self, width: int, height: int, color1: Tuple[int, int, int], color2: Tuple[int, int, int]) -> Image.Image:
        """创建渐变背景"""
        base = Image.new('RGB', (width, height), color1)
        top = Image.new('RGB', (width, height), color2)
        mask = Image.new('L', (width, height))
        
        for y in range(height):
            mask_value = int(255 * (y / height))
            for x in range(width):
                mask.putpixel((x, y), mask_value)
        
        base.paste(top, (0, 0), mask)
        return base
    
    def _add_rounded_corners(self, img: Image.Image, radius: int) -> Image.Image:
        """添加圆角"""
        # 创建圆角遮罩
        mask = Image.new('L', img.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rounded_rectangle([(0, 0), img.size], radius, fill=255)
        
        # 应用遮罩
        output = Image.new('RGBA', img.size, (0, 0, 0, 0))
        output.paste(img, (0, 0))
        output.putalpha(mask)
        
        return output
    
    def compose_preview(self, slide_images: List[str], title: str, theme_color: Tuple[int, int, int], output_path: str):
        """
        合成预览图 - 首页占一行，后续每行3个
        Args:
            slide_images: 幻灯片图片路径列表
            title: PPT标题
            theme_color: 主题色
            output_path: 输出路径
        """
        if not slide_images:
            logging.warning("没有幻灯片图片")
            return
        
        # 计算尺寸
        content_width = self.output_width - 2 * self.margin
        
        # 首页大图尺寸（占满一行）
        first_slide_width = content_width
        first_slide_height = int(first_slide_width * 9 / 16)
        
        # 小图尺寸（每行3个）
        small_slide_width = (content_width - 2 * self.slide_padding) // 3
        small_slide_height = int(small_slide_width * 9 / 16)
        
        # 计算总高度
        num_remaining = len(slide_images) - 1  # 除首页外的数量
        num_rows = (num_remaining + 2) // 3 if num_remaining > 0 else 0  # 向上取整
        
        total_height = (self.margin + 
                       first_slide_height + self.slide_padding +  # 首页
                       num_rows * (small_slide_height + self.slide_padding) +  # 后续行
                       self.margin)
        
        # 创建白色背景画布
        canvas = Image.new('RGB', (self.output_width, total_height), (255, 255, 255))
        draw = ImageDraw.Draw(canvas)
        
        current_y = self.margin
        
        # 绘制首页（大图，占一行）
        if len(slide_images) > 0:
            try:
                first_img = Image.open(slide_images[0])
                first_img = first_img.resize((first_slide_width, first_slide_height), Image.Resampling.LANCZOS)
                
                # 粘贴首页
                canvas.paste(first_img, (self.margin, current_y))
                current_y += first_slide_height + self.slide_padding
                
            except Exception as e:
                logging.warning(f"处理首页失败: {e}")
                current_y += first_slide_height + self.slide_padding
        
        # 绘制后续幻灯片（每行3个）
        for idx in range(1, len(slide_images)):
            try:
                col = (idx - 1) % 3  # 列索引 (0, 1, 2)
                
                # 如果是新行的开始
                if col == 0 and idx > 1:
                    current_y += small_slide_height + self.slide_padding
                
                # 计算x位置
                x = self.margin + col * (small_slide_width + self.slide_padding)
                
                # 加载并调整图片
                slide_img = Image.open(slide_images[idx])
                slide_img = slide_img.resize((small_slide_width, small_slide_height), Image.Resampling.LANCZOS)
                
                # 粘贴幻灯片
                canvas.paste(slide_img, (x, current_y))
                
            except Exception as e:
                logging.warning(f"处理幻灯片{idx + 1}失败: {e}")
        
        # 保存
        canvas.save(output_path, "PNG", quality=95)
        logging.info(f"预览图已保存: {output_path}")


def load_config(config_file: str = "config.json") -> Optional[dict]:
    """加载配置文件"""
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logging.error(f"加载配置失败: {e}")
        return None


def main():
    """主函数"""
    print("=" * 60)
    print("PPT模板9宫格预览图生成器")
    print("=" * 60)
    
    # 加载配置
    config = load_config()
    if not config:
        print("错误: 无法加载config.json")
        return
    
    cookie = config.get('cookie', '')
    if not cookie:
        print("错误: 配置文件中缺少cookie")
        return
    
    # 目标目录
    target_folder = "res_to_share/PPT模板"
    output_dir = "ppt_previews"
    temp_dir = "temp_ppt"
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(temp_dir, exist_ok=True)
    
    # 初始化组件
    downloader = QuarkDownloader(cookie)
    converter = PPTConverter()
    composer = PreviewComposer()
    
    try:
        # 查找PPT模板目录
        print(f"\n正在查找目录: {target_folder}")
        folder_id = downloader.find_folder_by_path(target_folder)
        
        if not folder_id:
            print(f"错误: 未找到目录 {target_folder}")
            return
        
        # 获取PPT文件列表
        print("正在获取PPT文件列表...")
        files = downloader.get_file_list(folder_id)
        
        ppt_files = [f for f in files if f.get('file_name', '').lower().endswith(('.ppt', '.pptx'))]
        
        if not ppt_files:
            print("未找到PPT文件")
            return
        
        print(f"找到 {len(ppt_files)} 个PPT文件")
        
        # 处理每个PPT
        for i, ppt_file in enumerate(ppt_files, 1):
            file_name = ppt_file.get('file_name', 'unknown')
            fid = ppt_file.get('fid')
            
            print(f"\n[{i}/{len(ppt_files)}] 处理: {file_name}")
            
            # 下载PPT
            ppt_path = os.path.join(temp_dir, file_name)
            if not downloader.download_file(fid, ppt_path):
                print(f"  下载失败，跳过")
                continue
            
            # 转换为图片
            slides_dir = os.path.join(temp_dir, f"slides_{i}")
            try:
                slide_images, theme_color = converter.convert_to_images(ppt_path, slides_dir)
            except Exception as e:
                print(f"  转换失败: {e}")
                continue
            
            if not slide_images:
                print(f"  无法提取幻灯片，跳过")
                continue
            
            # 合成预览图
            title = os.path.splitext(file_name)[0]  # 去掉扩展名作为标题
            preview_path = os.path.join(output_dir, f"{title}_preview.png")
            
            try:
                composer.compose_preview(slide_images, title, theme_color or (64, 128, 200), preview_path)
                print(f"  ✓ 预览图已生成: {preview_path}")
            except Exception as e:
                print(f"  合成失败: {e}")
            
            # 清理临时文件
            shutil.rmtree(slides_dir, ignore_errors=True)
            if os.path.exists(ppt_path):
                os.remove(ppt_path)
    
    finally:
        converter.close()
        # 清理临时目录
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    print(f"\n完成! 预览图已保存到: {output_dir}")


if __name__ == "__main__":
    main()
