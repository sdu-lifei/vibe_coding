#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量处理PPT文件生成预览图
"""

import os
import sys
import shutil
import glob
from ppt_preview_generator import PPTConverter, PreviewComposer

def batch_process_ppt(source_dir: str, output_dir: str = "ppt_previews"):
    """批量处理目录下所有PPT文件"""
    
    print("=" * 60)
    print("批量PPT预览图生成器")
    print("=" * 60)
    print(f"\n源目录: {source_dir}")
    print(f"输出目录: {output_dir}")
    
    # 查找所有PPT文件
    ppt_files = []
    for ext in ['*.ppt', '*.pptx']:
        ppt_files.extend(glob.glob(os.path.join(source_dir, ext)))
    
    if not ppt_files:
        print("\n未找到PPT文件!")
        return
    
    print(f"\n找到 {len(ppt_files)} 个PPT文件:")
    for f in ppt_files:
        print(f"  - {os.path.basename(f)}")
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    temp_dir = "temp_ppt_batch"
    os.makedirs(temp_dir, exist_ok=True)
    
    # 初始化组件
    converter = PPTConverter()
    composer = PreviewComposer()
    
    success_count = 0
    fail_count = 0
    
    try:
        for i, ppt_path in enumerate(ppt_files, 1):
            file_name = os.path.basename(ppt_path)
            print(f"\n[{i}/{len(ppt_files)}] 处理: {file_name}")
            
            try:
                # 转换PPT为图片
                slides_dir = os.path.join(temp_dir, f"slides_{i}")
                slide_images, theme_color = converter.convert_to_images(ppt_path, slides_dir, max_slides=50)
                
                if not slide_images:
                    print(f"  ✗ 无法提取幻灯片")
                    fail_count += 1
                    continue
                
                print(f"  ✓ 导出 {len(slide_images)} 张幻灯片")
                
                # 合成预览图
                title = os.path.splitext(file_name)[0]
                preview_path = os.path.join(output_dir, f"{title}_preview.png")
                
                composer.compose_preview(slide_images, title, theme_color or (64, 128, 200), preview_path)
                
                file_size = os.path.getsize(preview_path) / 1024
                print(f"  ✓ 预览图生成: {preview_path} ({file_size:.1f} KB)")
                success_count += 1
                
                # 清理临时文件
                shutil.rmtree(slides_dir, ignore_errors=True)
                
            except Exception as e:
                print(f"  ✗ 处理失败: {e}")
                fail_count += 1
    
    finally:
        converter.close()
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("\n" + "=" * 60)
    print(f"处理完成! 成功: {success_count}, 失败: {fail_count}")
    print(f"预览图保存在: {os.path.abspath(output_dir)}")
    print("=" * 60)

if __name__ == "__main__":
    # 默认处理 d:\personal\PPT模板 目录
    source_dir = r"d:\personal\PPT模板"
    batch_process_ppt(source_dir)
