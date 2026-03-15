#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
夸克网盘分享链接生成器 - 最终版本（支持断点继续）
基于成功的API实现，支持断点保存和恢复
"""

import json
import time
import requests
import re
from typing import List, Dict, Optional, Set
import os
from datetime import datetime
import logging
import pickle
import hashlib

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('quark_share.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)

class CheckpointManager:
    """断点管理器，负责保存和恢复处理进度"""
    
    def __init__(self, checkpoint_file: str = "checkpoint.pkl"):
        self.checkpoint_file = checkpoint_file
        self.processed_folders: Set[str] = set()
        self.current_position = None
        self.total_processed = 0
        self.start_time = None
        
    def save_checkpoint(self, processed_folders: Set[str], current_position: str = None, total_processed: int = 0):
        """保存断点信息"""
        checkpoint_data = {
            'processed_folders': processed_folders,
            'current_position': current_position,
            'total_processed': total_processed,
            'timestamp': datetime.now().isoformat(),
            'start_time': self.start_time.isoformat() if self.start_time else None
        }
        
        try:
            with open(self.checkpoint_file, 'wb') as f:
                pickle.dump(checkpoint_data, f)
            logging.info(f"断点已保存: {len(processed_folders)} 个已处理文件夹")
        except Exception as e:
            logging.error(f"保存断点失败: {e}")
    
    def load_checkpoint(self) -> bool:
        """加载断点信息"""
        if not os.path.exists(self.checkpoint_file):
            logging.info("未找到断点文件，将从头开始处理")
            return False
            
        try:
            with open(self.checkpoint_file, 'rb') as f:
                checkpoint_data = pickle.load(f)
            
            self.processed_folders = checkpoint_data.get('processed_folders', set())
            self.current_position = checkpoint_data.get('current_position')
            self.total_processed = checkpoint_data.get('total_processed', 0)
            
            if 'start_time' in checkpoint_data and checkpoint_data['start_time']:
                self.start_time = datetime.fromisoformat(checkpoint_data['start_time'])
            
            logging.info(f"断点已恢复: {len(self.processed_folders)} 个已处理文件夹，总计处理 {self.total_processed} 个")
            return True
            
        except Exception as e:
            logging.error(f"加载断点失败: {e}")
            return False
    
    def is_processed(self, folder_id: str) -> bool:
        """检查文件夹是否已处理"""
        return folder_id in self.processed_folders
    
    def mark_processed(self, folder_id: str):
        """标记文件夹为已处理"""
        self.processed_folders.add(folder_id)
        self.total_processed += 1
    
    def get_progress_info(self) -> Dict:
        """获取进度信息"""
        return {
            'total_processed': self.total_processed,
            'processed_folders_count': len(self.processed_folders),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'current_time': datetime.now().isoformat()
        }
    
    def clear_checkpoint(self):
        """清除断点文件"""
        if os.path.exists(self.checkpoint_file):
            os.remove(self.checkpoint_file)
            logging.info("断点文件已清除")

class QuarkShareGeneratorFinal:
    def __init__(self, cookie: str, timeout: int = 30, max_retries: int = 3, checkpoint_manager: CheckpointManager = None):
        """
        初始化夸克网盘分享生成器 - 最终版本（支持断点继续）
        
        Args:
            cookie: 夸克网盘的登录cookie
            timeout: 请求超时时间（秒）
            max_retries: 最大重试次数
            checkpoint_manager: 断点管理器实例
        """
        self.cookie = cookie
        self.timeout = timeout
        self.max_retries = max_retries
        self.checkpoint_manager = checkpoint_manager or CheckpointManager()
        
        # 验证cookie是否有效
        if "__uid" not in cookie:
            raise ValueError("cookie 无效，缺少必要参数 __uid")
        
        # 解析mparam参数
        self.mparam = self._match_mparam_form_cookie(cookie)
        
        self.session = requests.Session()
        self.base_url = "https://drive-pc.quark.cn"
        
    def _match_mparam_form_cookie(self, cookie):
        """从 cookie 中取 mparam 参数"""
        mparam = {}
        kps_match = re.search(r"(?<!\w)kps=([a-zA-Z0-9%+/=]+)[;&]?", cookie)
        sign_match = re.search(r"(?<!\w)sign=([a-zA-Z0-9%+/=]+)[;&]?", cookie)
        vcode_match = re.search(r"(?<!\w)vcode=([a-zA-Z0-9%+/=]+)[;&]?", cookie)
        if kps_match and sign_match and vcode_match:
            mparam = {
                "kps": kps_match.group(1).replace("%25", "%"),
                "sign": sign_match.group(1).replace("%25", "%"),
                "vcode": vcode_match.group(1).replace("%25", "%"),
            }
        return mparam
    
    def _get_headers(self) -> Dict[str, str]:
        """获取请求头"""
        return {
            'Cookie': self.cookie,
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Origin': 'https://pan.quark.cn',
            'Referer': 'https://pan.quark.cn/',
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'sec-ch-ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'sec-fetch-dest': 'empty',
            'sec-fetch-mode': 'cors',
            'sec-fetch-site': 'same-site'
        }
    
    def _get_params(self) -> Dict[str, str]:
        """获取通用请求参数"""
        return {
            "pr": "ucpro",
            "fr": "pc",
            "__dt": int(time.time() * 1000),
            "__t": int(time.time()),
            "uc_param_str": ""
        }
    
    def _request(self, method: str, url: str, params: Dict = None, json_data: Dict = None) -> Dict:
        """发送请求"""
        if params is None:
            params = {}
        if json_data is None:
            json_data = {}
        
        # 添加通用参数
        params.update(self._get_params())
        
        for attempt in range(self.max_retries):
            try:
                logging.debug(f"发送请求: {method} {url}")
                logging.debug(f"请求参数: {params}")
                logging.debug(f"请求体: {json_data}")
                
                response = self.session.request(
                    method,
                    url,
                    params=params,
                    json=json_data,
                    headers=self._get_headers(),
                    timeout=self.timeout
                )
                
                result = response.json()
                logging.debug(f"响应结果: {result}")
                
                if result.get("code") == 31001:  # require login
                    logging.error(f"请求需要登录: {url}")
                    return {"code": 31001, "message": "需要登录"}
                
                return result
                
            except requests.exceptions.Timeout as e:
                logging.error(f"请求超时 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                    continue
                return {"code": -1, "message": f"请求超时: {e}"}
                
            except Exception as e:
                logging.error(f"请求异常 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                return {"code": -1, "message": f"请求异常: {e}"}
        
        return {"code": -1, "message": "请求失败，已重试所有次数"}
    
    def test_connection(self) -> bool:
        """测试连接是否正常"""
        try:
            # 获取账号信息
            url = "https://pan.quark.cn/account/info"
            params = {
                "fr": "pc",
                "platform": "pc",
            }
            
            result = self._request("GET", url, params=params)
            # 检查code为0或"OK"的情况
            if (result.get("code") == 0 or result.get("code") == "OK") and result.get("data"):
                account_info = result["data"]
                logging.info(f"账号登录成功，昵称: {account_info.get('nickname', 'Unknown')}")
                return True
            else:
                logging.error(f"账号验证失败: {result.get('message')} (code: {result.get('code')})")
                return False
                
        except Exception as e:
            logging.error(f"连接测试失败: {e}")
            return False
    
    def get_file_list(self, folder_id: str = "0") -> List[Dict]:
        """
        获取指定文件夹下的文件列表
        
        Args:
            folder_id: 文件夹ID，默认为根目录
            
        Returns:
            文件列表
        """
        url = f"{self.base_url}/1/clouddrive/file/sort"
        
        # 根据您提供的正确参数格式
        if folder_id == "0":
            # 查询根目录
            params = {
                'fid': folder_id,
                'limit': 100,
                'start': 0,
                'order': 'name',
                'desc': 'false',
                'type': 'all'
            }
        else:
            # 查询子目录，使用pdir_fid参数
            params = {
                'pdir_fid': folder_id,
                '_page': 1,
                '_size': 50,
                '_fetch_total': 1,
                '_fetch_sub_dirs': 0,
                '_sort': 'file_type:asc,updated_at:desc'
            }
        
        result = self._request("GET", url, params=params)
        # 检查code为0或"OK"的情况
        if result.get('code') == 0 or result.get('code') == "OK":
            # 正确解析文件列表 - 可能在 data.list 或 data.files 中
            files = []
            data = result.get('data', {})
            
            # 尝试从 data.list 获取文件列表
            if 'list' in data:
                files = data['list']
            # 如果 data.list 不存在，尝试 data.files
            elif 'files' in data:
                files = data['files']
            
            # 转换文件格式以保持兼容性，但保留原始信息
            converted_files = []
            for file in files:
                converted_file = {
                    'fid': file.get('fid'),
                    'name': file.get('file_name', file.get('name', 'Unknown')),
                    'file_name': file.get('file_name', file.get('name', 'Unknown')),  # 保留原始文件名
                    'kind': 'drive#folder' if file.get('dir', False) else 'drive#file',
                    'dir': file.get('dir', False),  # 保留原始dir信息
                    'size': file.get('size', 0),
                    'created_at': file.get('created_at'),
                    'updated_at': file.get('updated_at'),
                    'include_items': file.get('include_items', 0)  # 保留包含项目数
                }
                converted_files.append(converted_file)
            
            logging.info(f"成功获取文件夹 {folder_id} 的文件列表，共 {len(converted_files)} 个文件")
            return converted_files
        else:
            logging.error(f"获取文件列表失败: {result.get('message')} (code: {result.get('code')})")
            return []
    
    def is_leaf_folder(self, folder_id: str) -> bool:
        """
        判断是否为叶子目录（没有子文件夹的目录）
        
        Args:
            folder_id: 文件夹ID
            
        Returns:
            是否为叶子目录
        """
        files = self.get_file_list(folder_id)
        # 检查是否包含文件夹
        for file in files:
            if file.get('kind') == 'drive#folder':
                return False
        return True
    
    def create_share_link(self, file_id: str, file_name: str) -> Optional[str]:
        """
        为文件或文件夹创建分享链接
        
        Args:
            file_id: 文件/文件夹ID
            file_name: 文件/文件夹名称
            
        Returns:
            分享链接，失败返回None
        """
        try:
            # 1. 创建分享任务
            share_url = f"{self.base_url}/1/clouddrive/share"
            share_data = {
                "fid_list": [file_id],
                "expired_type": "1",  # 永久有效
                "share_channel": "web",
                "share_from": "pc_web",
                "scene": "link",
                "title": "",
                "passcode": "",
                "url_type": 1
            }
            
            share_result = self._request("POST", share_url, json_data=share_data)
            if share_result.get("code") != 0 and share_result.get("code") != "OK":
                logging.error(f"创建分享失败: {share_result.get('message')} - {file_name}")
                return None
            
            # 2. 查询任务状态
            task_id = share_result["data"]["task_id"]
            task_result = self.query_task(task_id)
            if task_result.get("code") != 0:
                logging.error(f"分享任务失败: {task_result.get('message')} - {file_name}")
                return None
            
            # 3. 获取share_id
            share_id = task_result["data"]["share_id"]
            if not share_id:
                logging.error(f"无法获取分享ID - {file_name}")
                return None
            
            time.sleep(1)  # 等待1秒再获取分享密码
            
            # 4. 获取分享密码
            password_url = f"{self.base_url}/1/clouddrive/share/password"
            password_data = {
                "share_id": share_id,
                "scene": "link"
            }
            
            password_result = self._request("POST", password_url, json_data=password_data)
            if password_result.get("code") != 0 and password_result.get("code") != "OK":
                logging.error(f"获取分享密码失败: {password_result.get('message')} - {file_name}")
                return None
            
            pwd_id = password_result["data"]["pwd_id"]
            share_link = f"https://pan.quark.cn/s/{pwd_id}"
            
            logging.info(f"成功创建分享链接: {share_link} - {file_name}")
            return share_link
            
        except Exception as e:
            logging.error(f"创建分享链接异常: {e} - {file_name}")
            return None
    
    def query_task(self, task_id: str, max_retries: int = 5) -> Dict:
        """查询任务状态"""
        logging.debug(f"开始查询任务状态: {task_id}")
        retry_count = 0
        retry_index = 0
        
        while True:
            try:
                url = f"{self.base_url}/1/clouddrive/task"
                params = {
                    "task_id": task_id,
                    "retry_index": retry_index,
                }
                
                result = self._request("GET", url, params=params)
                
                if result.get("code") != 0 and result.get("code") != "OK":
                    if retry_count < max_retries:
                        retry_count += 1
                        time.sleep(1)
                        continue
                    logging.error(f"查询任务失败: {result}")
                    return {"code": -1, "message": result.get('message')}
                
                task_status = result["data"]["status"]
                if task_status != 0:  # 非进行中状态
                    return result
                
                retry_index += 1
                time.sleep(0.5)
                
            except Exception as e:
                if retry_count < max_retries:
                    retry_count += 1
                    time.sleep(1)
                    continue
                logging.error(f"查询任务状态出错: {e}")
                return {"code": -1, "message": str(e)}
    
    def generate_description(self, folder_name: str) -> str:
        """
        根据文件夹名称生成描述
        
        Args:
            folder_name: 文件夹名称
            
        Returns:
            生成的描述
        """
        descriptions = {
            "图标": "包含多种风格的图标素材，适用于网页设计和移动应用开发。",
            "图片": "精选高质量图片素材，涵盖多种主题和风格。",
            "视频": "优质视频素材集合，适用于各种多媒体项目。",
            "文档": "重要文档资料集合，包含各种格式的文档文件。",
            "软件": "实用软件工具集合，涵盖开发、设计、办公等多个领域。",
            "模板": "专业模板素材，可直接用于项目开发。",
            "字体": "精选字体资源，包含多种风格的中英文字体。",
            "音频": "高质量音频素材，适用于多媒体制作。",
            "素材": "精选设计素材，包含各种创意资源。",
            "资源": "优质资源集合，适用于各种项目需求。",
            "工具": "实用工具集合，提高工作效率。",
            "教程": "详细教程资料，帮助学习和掌握技能。"
        }
        
        for keyword, desc in descriptions.items():
            if keyword in folder_name:
                return desc
        
        return f"包含{folder_name}相关的优质资源，适用于各种项目需求。"
    
    def generate_file_description(self, file_name: str, file_size: int) -> str:
        """
        根据文件名和大小生成描述
        
        Args:
            file_name: 文件名
            file_size: 文件大小（字节）
            
        Returns:
            生成的描述
        """
        # 获取文件扩展名
        file_ext = file_name.split('.')[-1].lower() if '.' in file_name else ''
        
        # 格式化文件大小
        def format_size(size_bytes):
            if size_bytes == 0:
                return "0 B"
            size_names = ["B", "KB", "MB", "GB", "TB"]
            i = 0
            while size_bytes >= 1024 and i < len(size_names) - 1:
                size_bytes /= 1024.0
                i += 1
            return f"{size_bytes:.1f} {size_names[i]}"
        
        size_str = format_size(file_size)
        
        # 根据文件类型生成描述
        file_type_descriptions = {
            'pdf': f"PDF文档文件，大小 {size_str}，包含重要文档内容。",
            'doc': f"Word文档文件，大小 {size_str}，可编辑的文档格式。",
            'docx': f"Word文档文件，大小 {size_str}，现代Word文档格式。",
            'txt': f"文本文件，大小 {size_str}，纯文本格式，兼容性极佳。",
            'jpg': f"JPEG图片文件，大小 {size_str}，高质量图片格式。",
            'jpeg': f"JPEG图片文件，大小 {size_str}，高质量图片格式。",
            'png': f"PNG图片文件，大小 {size_str}，支持透明背景的图片格式。",
            'gif': f"GIF动图文件，大小 {size_str}，支持动画的图片格式。",
            'mp4': f"MP4视频文件，大小 {size_str}，高质量视频格式。",
            'avi': f"AVI视频文件，大小 {size_str}，经典视频格式。",
            'mp3': f"MP3音频文件，大小 {size_str}，高质量音频格式。",
            'wav': f"WAV音频文件，大小 {size_str}，无损音频格式。",
            'zip': f"ZIP压缩文件，大小 {size_str}，包含多个文件的压缩包。",
            'rar': f"RAR压缩文件，大小 {size_str}，高压缩比的压缩包。",
            'exe': f"可执行文件，大小 {size_str}，Windows应用程序。",
            'xlsx': f"Excel表格文件，大小 {size_str}，电子表格数据。",
            'ppt': f"PowerPoint演示文件，大小 {size_str}，演示文稿。",
            'pptx': f"PowerPoint演示文件，大小 {size_str}，现代演示文稿格式。"
        }
        
        if file_ext in file_type_descriptions:
            return file_type_descriptions[file_ext]
        
        # 默认描述
        return f"文件大小 {size_str}，{file_name} 相关资源文件。"
    
    def save_resources(self, resources: List[Dict], output_file: str = "output.json"):
        """
        保存资源列表到JSON文件
        
        Args:
            resources: 资源列表
            output_file: 输出文件名
        """
        data = {
            "resources": resources,
            "generated_at": datetime.now().isoformat(),
            "total_count": len(resources),
            "version": "final"
        }
        
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logging.info(f"资源列表已保存到: {output_file}")
        except Exception as e:
            logging.error(f"保存文件失败: {e}")
    
    def append_resource(self, resource: Dict, output_file: str = "output.json"):
        """
        追加单个资源到JSON文件
        
        Args:
            resource: 单个资源
            output_file: 输出文件名
        """
        try:
            # 读取现有数据
            existing_data = {"resources": [], "generated_at": "", "total_count": 0, "version": "final"}
            
            if os.path.exists(output_file):
                try:
                    with open(output_file, 'r', encoding='utf-8') as f:
                        existing_data = json.load(f)
                except (json.JSONDecodeError, FileNotFoundError):
                    # 如果文件损坏或不存在，使用默认数据
                    existing_data = {"resources": [], "generated_at": "", "total_count": 0, "version": "final"}
            
            # 添加新资源
            existing_data["resources"].append(resource)
            existing_data["total_count"] = len(existing_data["resources"])
            existing_data["generated_at"] = datetime.now().isoformat()
            
            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=2)
            
            logging.info(f"资源已追加到文件: {resource.get('title', 'Unknown')} -> {output_file}")
            
        except Exception as e:
            logging.error(f"追加资源到文件失败: {e}")
    
    def append_resources_batch(self, resources: List[Dict], output_file: str = "output.json"):
        """
        批量追加资源到JSON文件（优化写入速度）
        
        Args:
            resources: 资源列表
            output_file: 输出文件名
        """
        try:
            # 读取现有数据
            existing_data = {"resources": [], "version": "final"}
            
            if os.path.exists(output_file):
                try:
                    with open(output_file, 'r', encoding='utf-8') as f:
                        existing_data = json.load(f)
                except (json.JSONDecodeError, FileNotFoundError):
                    # 如果文件损坏或不存在，使用默认数据
                    existing_data = {"resources": [], "version": "final"}
            
            # 批量添加新资源
            existing_data["resources"].extend(resources)
            
            # 写入文件
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(existing_data, f, ensure_ascii=False, indent=2)
            
            logging.info(f"批量追加 {len(resources)} 个资源到文件: {output_file}")
            
        except Exception as e:
            logging.error(f"批量追加资源到文件失败: {e}")
    
    def traverse_and_share(self, folder_id: str = "0", folder_path: str = "", delay: float = 1.0, depth: int = 0, max_depth: int = 10, output_file: str = "output.json") -> List[Dict]:
        """
        递归遍历文件夹并生成分享链接（支持断点继续）
        
        Args:
            folder_id: 当前文件夹ID
            folder_path: 当前文件夹路径
            delay: 请求间隔延迟（秒）
            depth: 当前递归深度
            max_depth: 最大递归深度
            output_file: 输出文件名
            
        Returns:
            资源列表
        """
        # 防止无限递归
        if depth >= max_depth:
            logging.warning(f"达到最大递归深度 {max_depth}，停止遍历: {folder_path}")
            return []
        
        resources = []
        files = self.get_file_list(folder_id)
        
        for file in files:
            if file.get('kind') == 'drive#folder':
                folder_name = file.get('name', '')
                current_path = f"{folder_path}/{folder_name}" if folder_path else folder_name
                file_id = file.get('fid')
                
                # 检查断点：如果已处理过，跳过
                if self.checkpoint_manager.is_processed(file_id):
                    logging.info(f"跳过已处理的文件夹: {current_path} (ID: {file_id})")
                    continue
                
                logging.info(f"处理文件夹: {current_path} (深度: {depth}, ID: {file_id})")
                
                # 检查是否为叶子目录（只包含文件的目录）
                sub_files = self.get_file_list(file_id)
                has_sub_folders = any(sub_file.get('kind') == 'drive#folder' for sub_file in sub_files)
                
                if not has_sub_folders and sub_files:
                    # 这是一个叶子目录（包含文件但不包含子文件夹）
                    logging.info(f"发现叶子目录: {current_path}")
                    
                    # 创建分享链接
                    share_link = self.create_share_link(file_id, folder_name)
                    if share_link:
                        resource = {
                            "title": folder_name,
                            "description": self.generate_description(folder_name),
                            "image": f"images/{len(resources) + 1}.png",  # 默认图片路径
                            "link": share_link,
                            "path": current_path,
                            "fid": file_id
                        }
                        resources.append(resource)
                        
                        # 立即保存到文件
                        self.append_resource(resource, output_file)
                        
                        # 标记为已处理并保存断点
                        self.checkpoint_manager.mark_processed(file_id)
                        self.checkpoint_manager.save_checkpoint(
                            self.checkpoint_manager.processed_folders,
                            current_path,
                            self.checkpoint_manager.total_processed
                        )
                        
                        logging.info(f"成功创建分享链接: {share_link}")
                    else:
                        logging.warning(f"创建分享链接失败: {current_path}")
                    
                    # 避免请求过于频繁
                    time.sleep(delay)
                else:
                    # 递归处理子文件夹
                    sub_resources = self.traverse_and_share(
                        file_id, 
                        current_path,
                        delay,
                        depth + 1,
                        max_depth,
                        output_file
                    )
                    resources.extend(sub_resources)
                    
                    # 标记当前文件夹为已处理（即使它包含子文件夹）
                    self.checkpoint_manager.mark_processed(file_id)
                    self.checkpoint_manager.save_checkpoint(
                        self.checkpoint_manager.processed_folders,
                        current_path,
                        self.checkpoint_manager.total_processed
                    )
        
        return resources

def load_config(config_file: str = "config.json") -> dict:
    """
    从配置文件加载配置
    
    Args:
        config_file: 配置文件路径
        
    Returns:
        配置字典
    """
    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)
        return config
    except FileNotFoundError:
        print(f"错误: 配置文件 {config_file} 不存在")
        print("请创建配置文件或检查文件路径")
        return None
    except json.JSONDecodeError as e:
        print(f"错误: 配置文件格式错误 - {e}")
        return None
    except Exception as e:
        print(f"错误: 读取配置文件失败 - {e}")
        return None

def main():
    """
    主函数
    """
    print("夸克网盘分享链接生成器 - 最终版本")
    print("=" * 50)
    
    # 从配置文件加载配置
    config = load_config()
    if config is None:
        return
    
    # 获取cookie
    cookie = config.get('cookie', '').strip()
    if not cookie or cookie == "your_quark_cookie_here":
        print("错误: 请在配置文件中设置有效的cookie")
        print("请编辑 config.json 文件，将 'your_quark_cookie_here' 替换为你的实际cookie")
        return
    
    # 获取其他配置
    output_file = config.get('output_file', 'output.json')
    log_file = config.get('log_file', 'quark_share.log')
    delay = config.get('delay_between_requests', 1)
    max_retries = config.get('max_retries', 3)
    timeout = config.get('timeout', 30)
    target_folder = config.get('target_folder', 'res_to_share')
    process_leaf_folders = config.get('process_leaf_folders', True)
    process_files = config.get('process_files', True)
    
    print(f"配置文件加载成功")
    print(f"输出文件: {output_file}")
    print(f"日志文件: {log_file}")
    print(f"请求延迟: {delay}秒")
    print(f"最大重试次数: {max_retries}")
    print(f"超时时间: {timeout}秒")
    print(f"目标目录: {target_folder}")
    print(f"处理叶子目录: {'是' if process_leaf_folders else '否'}")
    print(f"处理文件: {'是' if process_files else '否'}")
    print(f"API地址: https://drive-pc.quark.cn")
    
    try:
        # 创建断点管理器
        checkpoint_manager = CheckpointManager()
        
        # 尝试加载断点
        has_checkpoint = checkpoint_manager.load_checkpoint()
        if has_checkpoint:
            print(f"✅ 断点已恢复！")
            progress_info = checkpoint_manager.get_progress_info()
            print(f"   已处理文件夹数量: {progress_info['processed_folders_count']}")
            print(f"   总计处理数量: {progress_info['total_processed']}")
            if progress_info['start_time']:
                start_time = datetime.fromisoformat(progress_info['start_time'])
                elapsed = datetime.now() - start_time
                print(f"   已运行时间: {elapsed}")
        else:
            print("🔄 从头开始处理...")
            checkpoint_manager.start_time = datetime.now()
        
        # 创建生成器实例（传入断点管理器）
        generator = QuarkShareGeneratorFinal(cookie, timeout=timeout, max_retries=max_retries, checkpoint_manager=checkpoint_manager)
        
        # 测试连接
        print("\n正在测试连接...")
        if not generator.test_connection():
            print("❌ 连接测试失败，请检查网络和cookie")
            return
        
        print("✅ 连接测试成功！")
        
        # 查找目标目录
        print(f"\n🔍 查找 {target_folder} 目录...")
        root_files = generator.get_file_list("0")
        
        target_folder_obj = None
        for file in root_files:
            if file.get('kind') == 'drive#folder' and file.get('name') == target_folder:
                target_folder_obj = file
                break
        
        if not target_folder_obj:
            print(f"❌ 未找到 {target_folder} 目录")
            print("根目录下的文件夹:")
            for file in root_files:
                if file.get('kind') == 'drive#folder':
                    print(f"  📁 {file.get('name')}")
            return
        
        print(f"✅ 找到 {target_folder} 目录 (ID: {target_folder_obj.get('fid')})")
        
        # 构建处理模式描述
        process_modes = []
        if process_leaf_folders:
            process_modes.append("叶子目录（包含文件但不包含子文件夹的目录）")
        if process_files:
            process_modes.append("所有文件（包括各种格式的文件）")
        
        if not process_modes:
            print("❌ 错误：未启用任何处理模式")
            print("请在配置文件中设置 process_leaf_folders 或 process_files 为 true")
            return
        
        print(f"\n开始遍历 {target_folder} 目录...")
        print("这可能需要一些时间，请耐心等待...")
        print("💡 提示：程序支持断点继续，如果中断可以重新运行继续处理")
        print("📋 处理模式：")
        for i, mode in enumerate(process_modes, 1):
            print(f"   {i}. {mode}")
        
        # 递归查找所有叶子目录
        resources = []
        batch_resources = []  # 批量写入的临时列表
        batch_size = 10  # 每10个文件写入一次
        
        def find_leaf_folders_recursive(parent_id, parent_path, depth=0, max_depth=3):
            """递归查找叶子目录（支持断点继续）"""
            if depth >= max_depth:
                return
            
            print(f"\n=== 深度 {depth} === 处理路径: {parent_path or '根目录'} ===")
            
            # 获取当前目录的内容
            files = generator.get_file_list(parent_id)
            
            if not files:
                return
            
            print(f"获取到 {len(files)} 个文件/文件夹")
            
            for i, file in enumerate(files):
                if file.get('dir', False):
                    # 处理文件夹
                    folder_name = file.get('file_name')
                    folder_id = file.get('fid')
                    current_path = f"{parent_path}/{folder_name}" if parent_path else folder_name
                    
                    # 检查断点：如果已处理过，跳过
                    if checkpoint_manager.is_processed(folder_id):
                        print(f"[{i+1}/{len(files)}] ⏭️  跳过已处理的文件夹: '{folder_name}' (ID: {folder_id})")
                        continue
                    
                    print(f"[{i+1}/{len(files)}] 检查文件夹: '{folder_name}' (ID: {folder_id})")
                    print(f"    完整路径: {current_path}")
                    
                    # 检查这个文件夹的内容
                    sub_files = generator.get_file_list(folder_id)
                    
                    # 检查是否包含真正的文件（非目录）
                    has_files = any(not sub_file.get('dir', False) for sub_file in sub_files)
                    has_sub_folders = any(sub_file.get('dir', False) for sub_file in sub_files)
                    
                    print(f"    子内容数量: {len(sub_files)}")
                    print(f"    包含子文件夹: {has_sub_folders}")
                    print(f"    包含文件: {has_files}")
                    
                    if has_files and not has_sub_folders:
                        # 这是一个叶子目录（包含文件但不包含子文件夹）
                        if process_leaf_folders:
                            print(f"    ✅ 发现叶子目录: {current_path}")
                            
                            # 创建分享链接
                            print(f"    正在创建分享链接...")
                            share_link = generator.create_share_link(folder_id, folder_name)
                            if share_link:
                                # 简化的资源字段
                                resource = {
                                    "title": folder_name,
                                    "description": generator.generate_description(folder_name),
                                    "image": "images/11.png",  # 统一图片路径
                                    "link": share_link,
                                    "path": current_path,
                                    "fid": folder_id,
                                    "type": "folder"  # 标记为文件夹类型
                                }
                                resources.append(resource)
                                batch_resources.append(resource)
                                
                                # 标记为已处理并保存断点
                                checkpoint_manager.mark_processed(folder_id)
                                checkpoint_manager.save_checkpoint(
                                    checkpoint_manager.processed_folders,
                                    current_path,
                                    checkpoint_manager.total_processed
                                )
                                
                                # 每10个文件批量写入一次
                                if len(batch_resources) >= batch_size:
                                    print(f"    批量写入 {len(batch_resources)} 个资源...")
                                    generator.append_resources_batch(batch_resources, output_file)
                                    batch_resources.clear()  # 清空临时列表
                                
                                print(f"    ✅ 成功创建分享链接: {share_link}")
                            else:
                                print(f"    ❌ 创建分享链接失败: {folder_name}")
                            
                            # 避免请求过于频繁
                            print(f"    等待 {delay} 秒...")
                            time.sleep(delay)
                        else:
                            print(f"    ⏭️  跳过叶子目录（未启用叶子目录处理）: {current_path}")
                            # 仍然标记为已处理，避免重复检查
                            checkpoint_manager.mark_processed(folder_id)
                            checkpoint_manager.save_checkpoint(
                                checkpoint_manager.processed_folders,
                                current_path,
                                checkpoint_manager.total_processed
                            )
                    
                    elif has_sub_folders and depth < max_depth - 1:
                        # 递归处理子文件夹
                        print(f"    📁 包含子文件夹，继续递归...")
                        find_leaf_folders_recursive(folder_id, current_path, depth + 1, max_depth)
                        
                        # 标记当前文件夹为已处理（即使它包含子文件夹）
                        checkpoint_manager.mark_processed(folder_id)
                        checkpoint_manager.save_checkpoint(
                            checkpoint_manager.processed_folders,
                            current_path,
                            checkpoint_manager.total_processed
                        )
                    
                    else:
                        if has_sub_folders:
                            print(f"    📁 包含子目录，但已达到最大深度")
                        else:
                            print(f"    ❌ 是空目录")
                        
                        # 标记为已处理
                        checkpoint_manager.mark_processed(folder_id)
                        checkpoint_manager.save_checkpoint(
                            checkpoint_manager.processed_folders,
                            current_path,
                            checkpoint_manager.total_processed
                        )
                
                else:
                    # 处理文件
                    if process_files:
                        file_name = file.get('file_name')
                        file_id = file.get('fid')
                        file_size = file.get('size', 0)
                        current_path = f"{parent_path}/{file_name}" if parent_path else file_name
                        
                        # 检查断点：如果已处理过，跳过
                        if checkpoint_manager.is_processed(file_id):
                            print(f"[{i+1}/{len(files)}] ⏭️  跳过已处理的文件: '{file_name}' (ID: {file_id})")
                            continue
                        
                        print(f"[{i+1}/{len(files)}] 处理文件: '{file_name}' (ID: {file_id})")
                        print(f"    完整路径: {current_path}")
                        print(f"    文件大小: {file_size} 字节")
                        
                        # 创建分享链接
                        print(f"    正在创建分享链接...")
                        share_link = generator.create_share_link(file_id, file_name)
                        if share_link:
                            # 生成文件描述
                            file_description = generator.generate_file_description(file_name, file_size)
                            
                            # 简化的资源字段
                            resource = {
                                "title": file_name,
                                "description": file_description,
                                "image": "images/11.png",  # 统一图片路径
                                "link": share_link,
                                "path": current_path,
                                "fid": file_id,
                                "type": "file",  # 标记为文件类型
                                "size": file_size
                            }
                            resources.append(resource)
                            batch_resources.append(resource)
                            
                            # 标记为已处理并保存断点
                            checkpoint_manager.mark_processed(file_id)
                            checkpoint_manager.save_checkpoint(
                                checkpoint_manager.processed_folders,
                                current_path,
                                checkpoint_manager.total_processed
                            )
                            
                            # 每10个文件批量写入一次
                            if len(batch_resources) >= batch_size:
                                print(f"    批量写入 {len(batch_resources)} 个资源...")
                                generator.append_resources_batch(batch_resources, output_file)
                                batch_resources.clear()  # 清空临时列表
                            
                            print(f"    ✅ 成功创建分享链接: {share_link}")
                        else:
                            print(f"    ❌ 创建分享链接失败: {file_name}")
                        
                        # 避免请求过于频繁
                        print(f"    等待 {delay} 秒...")
                        time.sleep(delay)
                    else:
                        # 未启用文件处理，跳过文件
                        file_name = file.get('file_name')
                        file_id = file.get('fid')
                        print(f"[{i+1}/{len(files)}] ⏭️  跳过文件（未启用文件处理）: '{file_name}' (ID: {file_id})")
                        # 仍然标记为已处理，避免重复检查
                        checkpoint_manager.mark_processed(file_id)
                        checkpoint_manager.save_checkpoint(
                            checkpoint_manager.processed_folders,
                            f"{parent_path}/{file_name}" if parent_path else file_name,
                            checkpoint_manager.total_processed
                        )
        
        # 开始递归查找，从目标目录开始
        find_leaf_folders_recursive(target_folder_obj.get('fid'), target_folder, 0, 3)
        
        # 写入剩余的资源
        if batch_resources:
            print(f"写入剩余的 {len(batch_resources)} 个资源...")
            generator.append_resources_batch(batch_resources, output_file)
        
        # 统计文件夹和文件数量
        folder_count = sum(1 for r in resources if r.get('type') == 'folder')
        file_count = sum(1 for r in resources if r.get('type') == 'file')
        
        print(f"\n遍历完成！共找到 {len(resources)} 个资源")
        print(f"📁 叶子目录: {folder_count} 个")
        print(f"📄 文件: {file_count} 个")
        
        if resources:
            # 保存结果
            # generator.save_resources(resources, output_file) # 移除此行，改为增量保存
            
            print("\n生成的资源列表:")
            for i, resource in enumerate(resources, 1):
                resource_type = "📁" if resource.get('type') == 'folder' else "📄"
                print(f"{i}. {resource_type} {resource['title']}")
                print(f"   路径: {resource['path']}")
                print(f"   链接: {resource['link']}")
                if resource.get('type') == 'file' and 'size' in resource:
                    print(f"   大小: {resource['size']} 字节")
                print()
        else:
            print("未找到任何资源")
        
        # 显示最终进度信息
        final_progress = checkpoint_manager.get_progress_info()
        print(f"\n📊 最终处理统计:")
        print(f"   总计处理文件夹: {final_progress['total_processed']}")
        print(f"   已处理文件夹数量: {final_progress['processed_folders_count']}")
        if final_progress['start_time']:
            start_time = datetime.fromisoformat(final_progress['start_time'])
            total_time = datetime.now() - start_time
            print(f"   总运行时间: {total_time}")
        
        # 询问是否清除断点
        try:
            choice = input("\n是否清除断点文件？(y/N): ").strip().lower()
            if choice == 'y':
                checkpoint_manager.clear_checkpoint()
                print("✅ 断点文件已清除")
            else:
                print("💾 断点文件已保留，下次运行将继续使用")
        except (EOFError, KeyboardInterrupt):
            print("\n💾 断点文件已保留，下次运行将继续使用")
            
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断操作")
        print("💾 断点已自动保存，下次运行将从断点继续")
        
        # 保存当前断点
        if 'checkpoint_manager' in locals():
            checkpoint_manager.save_checkpoint(
                checkpoint_manager.processed_folders,
                "用户中断",
                checkpoint_manager.total_processed
            )
            print(f"📊 当前进度: 已处理 {checkpoint_manager.total_processed} 个文件夹")
        
    except Exception as e:
        logging.error(f"程序执行异常: {e}")
        print(f"程序执行出错: {e}")
        
        # 保存异常时的断点
        if 'checkpoint_manager' in locals():
            checkpoint_manager.save_checkpoint(
                checkpoint_manager.processed_folders,
                f"异常中断: {str(e)}",
                checkpoint_manager.total_processed
            )
            print(f"💾 异常断点已保存，下次运行将从断点继续")

if __name__ == "__main__":
    main()
