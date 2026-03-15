# 夸克网盘分享链接生成器

一个功能强大的夸克网盘自动化工具，支持批量生成分享链接，并具备断点续传功能。

## ✨ 主要功能

- 🔗 **自动生成分享链接**: 批量为文件和文件夹创建永久有效的分享链接
- 💾 **断点续传**: 支持中断后从上次停止的地方继续处理，避免重复工作
- 📁 **智能遍历**: 递归遍历目录，自动识别叶子文件夹
- 📝 **智能描述**: 根据文件类型和名称自动生成描述信息
- ⚡ **批量优化**: 批量写入结果，提高处理效率
- 🔄 **自动重试**: 网络异常时自动重试，确保稳定性

## 📋 系统要求

- Python 3.7+
- 有效的夸克网盘账号和Cookie

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置Cookie

编辑 `config.json` 文件，填入你的夸克网盘Cookie：

```json
{
  "cookie": "你的夸克网盘Cookie",
  "target_folder": "res_to_share",
  "output_file": "output.json"
}
```

**获取Cookie方法**：
1. 登录夸克网盘网页版 (https://pan.quark.cn)
2. 打开浏览器开发者工具 (F12)
3. 切换到 Network 标签
4. 刷新页面，找到任意请求
5. 复制 Request Headers 中的 Cookie 值

### 3. 运行程序

```bash
python quark_share_generator_final.py
```

程序会自动：
- 连接到夸克网盘
- 遍历指定目录
- 为文件/文件夹创建分享链接
- 保存结果到 `output.json`

### 4. 断点管理

如果程序中断，再次运行会自动从断点继续。

**查看断点状态**：
```bash
python checkpoint_manager.py status
```

**清除断点重新开始**：
```bash
python checkpoint_manager.py clear
```

**备份断点**：
```bash
python checkpoint_manager.py backup
```

## ⚙️ 配置说明

`config.json` 主要配置项：

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `cookie` | 夸克网盘Cookie（必填） | - |
| `target_folder` | 目标文件夹名称 | `res_to_share` |
| `output_file` | 输出文件路径 | `output.json` |
| `delay_between_requests` | 请求间隔（秒） | `0` |
| `max_retries` | 最大重试次数 | `1` |
| `timeout` | 请求超时时间（秒） | `30` |
| `max_depth` | 最大递归深度 | `10` |
| `enable_checkpoint` | 启用断点功能 | `true` |
| `process_leaf_folders` | 处理叶子文件夹 | `false` |
| `process_files` | 处理单个文件 | `true` |

## 📂 项目结构

```
vibe coding/
├── quark_share_generator_final.py  # 主程序
├── checkpoint_manager.py           # 断点管理工具
├── config.json                     # 配置文件
├── requirements.txt                # 依赖列表
├── README.md                       # 项目说明
├── README_断点功能.md              # 断点功能详细文档
├── checkpoint.pkl                  # 断点数据（运行时生成）
├── output.json                     # 输出结果（运行时生成）
├── quark_share.log                # 日志文件（运行时生成）
└── images/                         # 图片资源
```

## 📖 使用示例

### 基本使用

```bash
# 运行主程序
python quark_share_generator_final.py
```

### 断点管理

```bash
# 查看断点状态
python checkpoint_manager.py status

# 清除断点
python checkpoint_manager.py clear

# 备份断点
python checkpoint_manager.py backup

# 导出断点信息
python checkpoint_manager.py export
```

## 🔍 输出格式

生成的 `output.json` 文件格式：

```json
{
  "resources": [
    {
      "title": "文件夹名称",
      "description": "自动生成的描述",
      "image": "images/11.png",
      "link": "https://pan.quark.cn/s/xxxxx",
      "path": "完整路径",
      "fid": "文件ID",
      "type": "folder"
    }
  ],
  "generated_at": "2026-01-04T01:00:00",
  "total_count": 100,
  "version": "final"
}
```

## ⚠️ 注意事项

1. **Cookie有效期**: Cookie会过期，如果出现认证失败，需要重新获取
2. **请求频率**: 建议设置适当的 `delay_between_requests` 避免被限流
3. **断点文件**: `checkpoint.pkl` 包含处理进度，请勿随意删除
4. **网络稳定**: 建议在网络稳定时运行，程序会自动重试但过多失败会影响效率

## 🐛 故障排除

### Cookie失效
```
错误: 需要登录
解决: 重新获取Cookie并更新config.json
```

### 连接超时
```
错误: 请求超时
解决: 检查网络连接，增加timeout配置
```

### 断点文件损坏
```
错误: 加载断点失败
解决: 运行 python checkpoint_manager.py clear
```

## 📝 更新日志

### v2.0 (当前版本)
- ✅ 新增断点续传功能
- ✅ 自动断点保存和恢复
- ✅ 独立的断点管理工具
- ✅ 批量写入优化
- ✅ 详细的进度统计

### v1.0
- 基础分享链接生成功能
- 递归目录遍历
- 批量处理支持

## 📄 许可证

本项目仅供学习和个人使用。

## 🤝 贡献

欢迎提交问题和改进建议！

---

**提示**: 详细的断点功能说明请查看 [README_断点功能.md](README_断点功能.md)
