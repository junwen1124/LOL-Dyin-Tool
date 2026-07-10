# LOL瘤子工具

> 📺 宣传视频：[解决了英雄联盟不能看广告复活的问题](https://v.douyin.com/idts5yFaRlE/)

英雄联盟死亡时自动刷抖音的桌面工具。通过读取 LOL 游戏 API 实时监测玩家生命值，死亡时自动最小化游戏窗口并切换到抖音，复活后自动切回游戏。

## 功能特性

- **死亡自动切屏**：玩家死亡时自动最小化 LOL 窗口，打开/切换到抖音网页版
- **复活自动切回**：玩家复活后暂停抖音视频，恢复游戏窗口并切回前台
- **"瘤子"警告**：复活后如果还留在抖音窗口，弹出灵魂拷问——"复活了还刷抖音是不是找骂？"
- **GUI 界面**：基于 Tkinter 的深色主题图形界面，实时显示运行状态和日志
- **全局快捷键**：无需切出游戏即可控制程序
- **窗口智能管理**：自动查找、复用已有的抖音浏览器窗口，支持最大化/最小化/恢复
- **PyInstaller 打包**：已提供 `.spec` 文件，可直接打包为独立 EXE

## 技术栈

| 模块 | 用途 |
|------|------|
| `ctypes` + Win32 API | 窗口查找、切换、最小化/最大化/恢复 |
| `requests` | 连接 LOL Live Client Data API（`localhost:2999`） |
| `keyboard` | 全局快捷键注册 + 抖音视频暂停 |
| `tkinter` | 图形用户界面（深色主题） |
| `threading` + `queue` | 多线程监控 + GUI 线程间通信 |
| `webbrowser` | 打开抖音网页版 |
| `dataclasses` | 配置管理 |
| `PyInstaller` | 打包为独立 EXE 文件 |

## 快速开始

### 方式一：直接下载 EXE（推荐）

前往 [Releases](https://github.com/junwen1124/LOL-Dyin-Tool/releases) 下载 `LOL瘤子工具.exe`，双击即可运行，无需安装 Python 环境。

### 方式二：命令行运行

#### 环境要求

- Windows 10/11
- Python 3.8+
- 英雄联盟客户端（需在游戏中开启"游戏 API"）

#### 安装依赖

```bash
pip install requests keyboard
```

#### 运行

```bash
python lol_death_switch.py
```

### 自行打包（可选）

```bash
pip install pyinstaller
pyinstaller LOL瘤子工具.spec
```

打包后 EXE 位于 `dist/LOL瘤子工具.exe`。

## 快捷键

| 快捷键 | 功能 |
|--------|------|
| `Ctrl + Shift + F12` | 切换监控状态（开启/暂停） |
| `Ctrl + Shift + F11` | 退出程序 |

## 工作原理

```
游戏运行中
    ↓
轮询 LOL Live Client API (每 0.5 秒)
    ↓
检测 currentHealth ≤ 0？
    ├── 是 → 玩家死亡 → 最小化 LOL → 打开抖音 → 刷视频
    │                              ↓
    │                         等待健康值恢复...
    │                              ↓
    │                        currentHealth > 0？
    │                              ↓
    │                         暂停抖音 → 恢复 LOL 窗口 → 继续游戏
    └── 否 → 继续监控
```

## 项目结构

```
lol/
├── lol_death_switch.py          # 主程序源码
├── lol_death_switch_backup.py   # 备份版本
├── LOL瘤子工具.spec             # PyInstaller 打包配置
├── 瘤子必备.ico                 # 程序图标
├── 瘤子必备.png                 # 图标源文件
├── icon.png                     # 图标
├── debug.log                    # 调试日志
├── build/                       # PyInstaller 构建中间文件
├── dist/                        # 打包输出
│   └── LOL瘤子工具.exe          # 可执行文件
└── .venv/                       # Python 虚拟环境
```

## 注意事项

1. **必须先启动 LOL 并在游戏设置中开启"游戏 API"**，否则程序无法获取游戏数据。
2. 程序通过 `https://127.0.0.1:2999` 连接 LOL 客户端 API，首次运行时可能需确认自签名证书。
3. 抖音网页版需要在浏览器中已登录，否则可能无法自动播放视频。
4. 部分杀毒软件可能误报 `keyboard` 库的全局钩子行为，请添加信任。
5. 本工具仅供娱乐，请合理安排游戏与刷视频时间。
6. 复活后如果还继续刷抖音，会被程序"点名批评"。

## 配置说明

配置项定义在源码 `Config` 数据类中，也可通过 `config.json` 文件覆盖：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| `api_url` | `https://127.0.0.1:2999/liveclientdata/allgamedata` | LOL API 地址 |
| `poll_interval` | `0.5` | 轮询间隔（秒） |
| `death_threshold` | `0` | 死亡判定生命值阈值 |
| `resurrection_delay` | `1.5` | 复活检测延迟（秒） |
| `browser_url` | `https://www.douyin.com/?recommend=1` | 刷的视频网站 |
| `lol_window_title` | `League of Legends` | LOL 窗口标题关键词 |
| `hotkey_toggle` | `ctrl+shift+f12` | 切换监控快捷键 |
| `hotkey_exit` | `ctrl+shift+f11` | 退出程序快捷键 |

## License

仅供学习交流使用。
