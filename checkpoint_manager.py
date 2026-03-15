#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
断点管理器 - 独立脚本
用于查看、管理和清除断点文件
"""

import os
import pickle
import json
from datetime import datetime
import argparse

class CheckpointManagerCLI:
    """断点管理器命令行界面"""
    
    def __init__(self, checkpoint_file: str = "checkpoint.pkl"):
        self.checkpoint_file = checkpoint_file
    
    def show_status(self):
        """显示断点状态"""
        if not os.path.exists(self.checkpoint_file):
            print(f"❌ 断点文件不存在: {self.checkpoint_file}")
            return
        
        try:
            with open(self.checkpoint_file, 'rb') as f:
                checkpoint_data = pickle.load(f)
            
            print(f"📊 断点状态: {self.checkpoint_file}")
            print("=" * 50)
            
            processed_count = len(checkpoint_data.get('processed_folders', set()))
            total_processed = checkpoint_data.get('total_processed', 0)
            timestamp = checkpoint_data.get('timestamp', '未知')
            start_time = checkpoint_data.get('start_time', '未知')
            current_position = checkpoint_data.get('current_position', '未知')
            
            print(f"已处理文件夹数量: {processed_count}")
            print(f"总计处理数量: {total_processed}")
            print(f"最后保存时间: {timestamp}")
            print(f"开始时间: {start_time}")
            print(f"当前位置: {current_position}")
            
            if start_time != '未知' and timestamp != '未知':
                try:
                    start_dt = datetime.fromisoformat(start_time)
                    last_dt = datetime.fromisoformat(timestamp)
                    total_time = last_dt - start_dt
                    print(f"总运行时间: {total_time}")
                except:
                    pass
            
            # 显示已处理的文件夹ID（前10个）
            processed_folders = checkpoint_data.get('processed_folders', set())
            if processed_folders:
                print(f"\n已处理的文件夹ID (显示前10个):")
                for i, folder_id in enumerate(list(processed_folders)[:10]):
                    print(f"  {i+1}. {folder_id}")
                if len(processed_folders) > 10:
                    print(f"  ... 还有 {len(processed_folders) - 10} 个")
            
        except Exception as e:
            print(f"❌ 读取断点文件失败: {e}")
    
    def clear_checkpoint(self):
        """清除断点文件"""
        if not os.path.exists(self.checkpoint_file):
            print(f"❌ 断点文件不存在: {self.checkpoint_file}")
            return
        
        try:
            os.remove(self.checkpoint_file)
            print(f"✅ 断点文件已清除: {self.checkpoint_file}")
        except Exception as e:
            print(f"❌ 清除断点文件失败: {e}")
    
    def backup_checkpoint(self, backup_name: str = None):
        """备份断点文件"""
        if not os.path.exists(self.checkpoint_file):
            print(f"❌ 断点文件不存在: {self.checkpoint_file}")
            return
        
        if backup_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"checkpoint_backup_{timestamp}.pkl"
        
        try:
            import shutil
            shutil.copy2(self.checkpoint_file, backup_name)
            print(f"✅ 断点文件已备份: {backup_name}")
        except Exception as e:
            print(f"❌ 备份断点文件失败: {e}")
    
    def export_info(self, output_file: str = "checkpoint_info.json"):
        """导出断点信息为JSON格式"""
        if not os.path.exists(self.checkpoint_file):
            print(f"❌ 断点文件不存在: {self.checkpoint_file}")
            return
        
        try:
            with open(self.checkpoint_file, 'rb') as f:
                checkpoint_data = pickle.load(f)
            
            # 转换为可序列化的格式
            export_data = {
                'processed_folders': list(checkpoint_data.get('processed_folders', set())),
                'total_processed': checkpoint_data.get('total_processed', 0),
                'timestamp': checkpoint_data.get('timestamp', ''),
                'start_time': checkpoint_data.get('start_time', ''),
                'current_position': checkpoint_data.get('current_position', ''),
                'export_time': datetime.now().isoformat()
            }
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 断点信息已导出: {output_file}")
            
        except Exception as e:
            print(f"❌ 导出断点信息失败: {e}")
    
    def show_help(self):
        """显示帮助信息"""
        print("断点管理器 - 使用说明")
        print("=" * 30)
        print("命令:")
        print("  status     - 显示断点状态")
        print("  clear      - 清除断点文件")
        print("  backup     - 备份断点文件")
        print("  export     - 导出断点信息为JSON")
        print("  help       - 显示此帮助信息")
        print("\n示例:")
        print("  python checkpoint_manager.py status")
        print("  python checkpoint_manager.py clear")
        print("  python checkpoint_manager.py backup my_backup.pkl")
        print("  python checkpoint_manager.py export my_info.json")

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="断点管理器")
    parser.add_argument('command', nargs='?', default='status', 
                       choices=['status', 'clear', 'backup', 'export', 'help'],
                       help='要执行的命令')
    parser.add_argument('--file', '-f', default='checkpoint.pkl',
                       help='断点文件路径 (默认: checkpoint.pkl)')
    parser.add_argument('--output', '-o', 
                       help='输出文件名 (用于backup和export命令)')
    
    args = parser.parse_args()
    
    manager = CheckpointManagerCLI(args.file)
    
    if args.command == 'status':
        manager.show_status()
    elif args.command == 'clear':
        manager.clear_checkpoint()
    elif args.command == 'backup':
        manager.backup_checkpoint(args.output)
    elif args.command == 'export':
        manager.export_info(args.output)
    elif args.command == 'help':
        manager.show_help()
    else:
        print(f"未知命令: {args.command}")
        manager.show_help()

if __name__ == "__main__":
    main()
