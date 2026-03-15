#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试PPT预览图生成功能 - 使用本地PPT文件
"""

import os
import sys
import shutil
from ppt_preview_generator import PPTConverter, PreviewComposer

def test_local_ppt():
    """使用本地PPT文件测试预览图生成"""
    
    # 测试用的本地PPT文件
    test_ppt_paths = [
        r"d:\personal\PPT模板\述职答辩PPT.pptx",
        r"d:\personal\新人自我介绍-liff.pptx",
    ]
    
    # 找到一个存在的PPT
    test_ppt = None
    for path in test_ppt_paths:
        if os.path.exists(path):
            test_ppt = path
            break
    
    if not test_ppt:
        print("未找到测试用PPT文件")
        print("可用的文件列表:")
        for path in test_ppt_paths:
            print(f"  - {path}: 存在={os.path.exists(path)}")
        return
    
    print("=" * 60)
    print("PPT预览图生成功能测试")
    print("=" * 60)
    print(f"\n测试文件: {test_ppt}")
    
    # 初始化组件
    converter = PPTConverter()
    composer = PreviewComposer()
    
    output_dir = "ppt_previews"
    temp_dir = "temp_ppt_test"
    
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(temp_dir, exist_ok=True)
    
    try:
        # 转换PPT为图片（导出所有幻灯片）
        print("\n1. 正在将PPT转换为图片...")
        slides_dir = os.path.join(temp_dir, "slides")
        slide_images, theme_color = converter.convert_to_images(test_ppt, slides_dir, max_slides=50)  # 导出更多页
        
        if not slide_images:
            print("  ✗ 转换失败：未生成图片")
            return
        
        print(f"  ✓ 成功生成 {len(slide_images)} 张幻灯片图片")
        print(f"  ✓ 检测到主题色: RGB{theme_color}")
        
        # 合成预览图
        print("\n2. 正在合成9宫格预览图...")
        title = os.path.splitext(os.path.basename(test_ppt))[0]
        preview_path = os.path.join(output_dir, f"{title}_preview.png")
        
        composer.compose_preview(slide_images, title, theme_color or (64, 128, 200), preview_path)
        
        if os.path.exists(preview_path):
            file_size = os.path.getsize(preview_path)
            print(f"  ✓ 预览图生成成功!")
            print(f"  ✓ 保存位置: {os.path.abspath(preview_path)}")
            print(f"  ✓ 文件大小: {file_size / 1024:.1f} KB")
        else:
            print("  ✗ 预览图生成失败")
        
    except Exception as e:
        print(f"\n✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        
    finally:
        converter.close()
        # 清理临时文件
        shutil.rmtree(temp_dir, ignore_errors=True)
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

if __name__ == "__main__":
    test_local_ppt()
