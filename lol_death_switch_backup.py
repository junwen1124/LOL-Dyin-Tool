import requests
import time
import subprocess
import ctypes
import ctypes.wintypes
import threading
import keyboard
import sys
import json
import os
import colorama
from dataclasses import dataclass
from typing import Optional

USER32 = ctypes.windll.user32
KERNEL32 = ctypes.windll.kernel32
PSAPI = ctypes.windll.psapi

# 初始化 colorama
colorama.init(autoreset=True)

# ANSI 颜色代码
GREEN = colorama.Fore.GREEN
BRIGHT_GREEN = colorama.Fore.LIGHTGREEN_EX
BOLD = colorama.Style.BRIGHT
RESET = colorama.Style.RESET_ALL

@dataclass
class Config:
    api_url: str = "https://127.0.0.1:2999/liveclientdata/allgamedata"
    poll_interval: float = 0.5
    death_threshold: int = 0
    resurrection_delay: float = 1.5
    browser_url: str = "https://www.douyin.com"
    lol_window_title: str = "League of Legends"
    browser_process_name: str = "chrome.exe"
    hotkey_toggle: str = "ctrl+shift+f12"
    hotkey_exit: str = "ctrl+shift+f11"

class WindowManager:
    def __init__(self):
        self.lol_handle = None
        self.browser_handle = None

    def find_window(self, title: str) -> Optional[int]:
        result = []
        
        def callback(handle, extra):
            length = USER32.GetWindowTextLengthW(handle)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                USER32.GetWindowTextW(handle, buf, length + 1)
                if title.lower() in buf.value.lower():
                    result.append(handle)
            return True
        
        USER32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)(callback), 0)
        return result[0] if result else None

    def find_process_window(self, process_name: str) -> Optional[int]:
        result = []
        process_name_lower = process_name.lower()

        def callback(handle, extra):
            if USER32.IsWindowVisible(handle):
                pid = ctypes.wintypes.DWORD()
                USER32.GetWindowThreadProcessId(handle, ctypes.byref(pid))
                h_process = KERNEL32.OpenProcess(0x1000, False, pid.value)
                if h_process:
                    exe_name = ctypes.create_unicode_buffer(260)
                    PSAPI.GetModuleBaseNameW(h_process, None, exe_name, 260)
                    KERNEL32.CloseHandle(h_process)
                    if process_name_lower in exe_name.value.lower():
                        result.append(handle)
            return True

        USER32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)(callback), 0)
        return result[0] if result else None

    def find_window_by_title_part(self, title_part: str) -> Optional[int]:
        """根据窗口标题的部分内容查找窗口"""
        result = []

        def callback(handle, extra):
            if USER32.IsWindowVisible(handle):
                length = USER32.GetWindowTextLengthW(handle)
                if length > 0:
                    buf = ctypes.create_unicode_buffer(length + 1)
                    USER32.GetWindowTextW(handle, buf, length + 1)
                    if title_part.lower() in buf.value.lower():
                        result.append(handle)
            return True

        USER32.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)(callback), 0)
        return result[0] if result else None

    def maximize_window(self, handle: int):
        """最大化窗口 - 使用单次调用确保生效"""
        if handle:
            USER32.ShowWindow(handle, 3)  # SW_MAXIMIZE

    def bring_to_front(self, handle: int):
        """将窗口置于前台并激活"""
        if handle:
            USER32.SetForegroundWindow(handle)

    def minimize_window(self, handle: int):
        """最小化窗口"""
        if handle:
            USER32.ShowWindow(handle, 6)

    def get_foreground_window_title(self) -> str:
        """获取前台窗口的标题"""
        hwnd = USER32.GetForegroundWindow()
        if hwnd:
            length = USER32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                USER32.GetWindowTextW(hwnd, buf, length + 1)
                return buf.value
        return ""

    def is_browser_window_active(self) -> bool:
        """检查当前前台窗口是否是浏览器"""
        title = self.get_foreground_window_title()
        browser_keywords = ["抖音", "douyin", "tiktok", "aweme", "chrome", "firefox", "edge", "browser", "浏览器"]
        title_lower = title.lower()
        return any(kw in title_lower for kw in browser_keywords)

    def get_console_window_handle(self) -> int:
        """获取控制台窗口的句柄"""
        return 0

    def bring_console_to_front(self):
        """将控制台窗口置顶"""
        pass

    def flash_console(self):
        """闪烁控制台窗口任务栏按钮"""
        pass

class LoLGameClient:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.session.verify = False
        requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)
        self.is_connected = False
        self.last_health = 100
        self.last_gold = 0

    def get_game_data(self):
        try:
            response = self.session.get(self.config.api_url, timeout=2)
            if response.status_code == 200:
                self.is_connected = True
                return response.json()
        except Exception as e:
            self.is_connected = False
        return None

    def is_player_dead(self, data) -> bool:
        if not data:
            return False
        try:
            health = data.get("activePlayer", {}).get("championStats", {}).get("currentHealth", 100)
            return health <= self.config.death_threshold
        except:
            return False

    def is_player_alive(self, data) -> bool:
        if not data:
            return False
        try:
            health = data.get("activePlayer", {}).get("championStats", {}).get("currentHealth", 0)
            return health > 0
        except:
            return False

class BrowserController:
    def __init__(self, config: Config):
        self.config = config
        self.browser_opened = False
        self.douyin_opened = False
        self.window_manager = None  # 稍后由 DeathSwitch 注入

    def _get_douyin_url(self):
        """获取抖音 URL（带推荐参数）"""
        return "https://www.douyin.com/?recommend=1"

    def _find_douyin_window(self) -> Optional[int]:
        """查找抖音相关窗口"""
        if not self.window_manager:
            return None
        # 先尝试通过窗口标题查找
        keywords = ["抖音", "douyin", "tiktok", "aweme"]
        for keyword in keywords:
            handle = self.window_manager.find_window_by_title_part(keyword)
            if handle:
                return handle
        # 如果没找到，尝试通过进程查找（浏览器主窗口）
        handle = self.find_browser_window()
        return handle

    def find_browser_window(self) -> Optional[int]:
        """查找浏览器主窗口"""
        if not self.window_manager:
            return None
        # 浏览器进程名列表
        browser_processes = ["chrome.exe", "msedge.exe", "firefox.exe", "brave.exe"]
        for process_name in browser_processes:
            handle = self.window_manager.find_process_window(process_name)
            if handle:
                return handle
        return None

    def open_browser(self):
        """打开抖音浏览器"""
        try:
            # 检查是否已经有抖音相关的窗口
            existing = self._find_douyin_window()
            if existing:
                print("[INFO] 检测到已打开的抖音窗口，复用现有窗口")
                self.browser_opened = True
                self.douyin_opened = True
                self.window_manager.maximize_window(existing)
                self.window_manager.bring_to_front(existing)
                return

            # 打开默认浏览器窗口
            url = self._get_douyin_url()
            subprocess.Popen(["start", url], shell=True)
            self.browser_opened = True
            self.douyin_opened = True
            print(f"[INFO] 已打开浏览器访问抖音: {url}")

            # 等待浏览器加载完成
            time.sleep(3)

            # 通过标题查找抖音窗口
            browser_handle = None
            keywords = ["抖音", "douyin", "tiktok", "aweme"]
            for keyword in keywords:
                browser_handle = self.window_manager.find_window_by_title_part(keyword)
                if browser_handle:
                    print(f"[INFO] 通过标题关键词 {keyword} 找到浏览器窗口")
                    break

            if browser_handle:
                self.window_manager.maximize_window(browser_handle)
                self.window_manager.bring_to_front(browser_handle)
                print("[INFO] 浏览器窗口已最大化并激活")
            else:
                print("[WARN] 未找到浏览器窗口，无法最大化")

        except Exception as e:
            print(f"[ERROR] 打开浏览器失败: {e}")

    def switch_to_douyin(self):
        """切换到已存在的抖音窗口并最大化"""
        if not self.window_manager:
            return

        handle = self._find_douyin_window()
        if handle:
            self.window_manager.maximize_window(handle)
            self.window_manager.bring_to_front(handle)
            print("[INFO] 已切换到抖音窗口（已最大化）")
        else:
            print("[WARN] 未找到抖音窗口，打开新窗口")
            self.browser_controller.browser_opened = False
            self.browser_controller.open_browser()

    def pause_video(self):
        """暂停视频"""
        try:
            keyboard.press_and_release("space")
            print("[INFO] 已暂停抖音视频")
        except Exception as e:
            print(f"[ERROR] 暂停视频失败: {e}")

class DeathSwitch:
    def __init__(self):
        self.config = Config()
        self.window_manager = WindowManager()
        self.game_client = LoLGameClient(self.config)
        self.browser_controller = BrowserController(self.config)
        self.browser_controller.window_manager = self.window_manager  # 传递窗口管理器
        self.is_running = True
        self.is_dead = False
        self.death_time = 0
        self.resurrection_detected = False
        self.resurrection_switch_done = False  # 标记复活后是否已切回游戏
        self.user_watching_douyin_warned = False  # 标记是否已经警告过用户
        self.lock = threading.Lock()

    def load_config(self, path: str = "config.json"):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for key, value in data.items():
                    if hasattr(self.config, key):
                        setattr(self.config, key, value)
            print("[INFO] 配置文件加载成功")
        except:
            print("[INFO] 使用默认配置")

    def save_config(self, path: str = "config.json"):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(vars(self.config), f, indent=2, ensure_ascii=False)

    def on_hotkey_toggle(self):
        with self.lock:
            self.is_running = not self.is_running
        status = "开启" if self.is_running else "暂停"
        print(f"[INFO] 监控已{status}")

    def on_hotkey_exit(self):
        print("[INFO] 正在退出...")
        with self.lock:
            self.is_running = False

    def register_hotkeys(self):
        keyboard.add_hotkey(self.config.hotkey_toggle, self.on_hotkey_toggle)
        keyboard.add_hotkey(self.config.hotkey_exit, self.on_hotkey_exit)
        print(f"[INFO] 快捷键已注册:")
        print(f"  {self.config.hotkey_toggle} - 切换监控状态")
        print(f"  {self.config.hotkey_exit} - 退出程序")

    def run(self):
        print("=" * 50)
        print("  LOL 死亡切屏工具 v1.0")
        print("=" * 50)
        print("[INFO] 正在启动...")
        
        self.load_config()
        self.register_hotkeys()

        # 启动时检查是否已有抖音窗口
        existing_douyin = self.browser_controller._find_douyin_window()
        if existing_douyin:
            self.browser_controller.browser_opened = True
            self.browser_controller.douyin_opened = True
            print("[INFO] 检测到已打开的抖音窗口")
        else:
            self.browser_controller.browser_opened = False
            self.browser_controller.douyin_opened = False
        
        print("[INFO] 等待游戏连接...")
        
        while self.is_running:
            try:
                with self.lock:
                    running = self.is_running
                
                if not running:
                    break
                
                game_data = self.game_client.get_game_data()
                
                if not game_data:
                    time.sleep(self.config.poll_interval)
                    continue
                
                if self.game_client.is_player_dead(game_data):
                    if not self.is_dead:
                        self.is_dead = True
                        self.death_time = time.time()
                        self.resurrection_detected = False
                        print("[EVENT] 玩家死亡！正在切屏...")

                        # 保存游戏窗口句柄并最小化
                        self.window_manager.lol_handle = self.window_manager.find_window(self.config.lol_window_title)
                        if self.window_manager.lol_handle:
                            self.window_manager.minimize_window(self.window_manager.lol_handle)

                        # 打开或切换到抖音浏览器
                        if self.browser_controller.douyin_opened:
                            print("[INFO] 浏览器已打开，切换到抖音...")
                            self.browser_controller.switch_to_douyin()
                        else:
                            self.browser_controller.open_browser()

                        # 强制最大化浏览器窗口（确保生效）
                        time.sleep(0.3)
                        douyin_handle = self.browser_controller._find_douyin_window()
                        if douyin_handle:
                            self.window_manager.maximize_window(douyin_handle)
                            self.window_manager.bring_to_front(douyin_handle)

                else:
                    if self.is_dead and time.time() - self.death_time > self.config.resurrection_delay:
                        if not self.resurrection_detected:
                            self.resurrection_detected = True
                            self.resurrection_switch_done = False
                            self.user_watching_douyin_warned = False
                            print("[EVENT] 玩家复活！正在切回游戏...")

                            # 暂停抖音视频
                            self.browser_controller.pause_video()
                            time.sleep(0.1)

                            # 切换回游戏
                            if self.window_manager.lol_handle:
                                self.window_manager.bring_to_front(self.window_manager.lol_handle)
                            else:
                                self.window_manager.lol_handle = self.window_manager.find_window(self.config.lol_window_title)
                                if self.window_manager.lol_handle:
                                    self.window_manager.bring_to_front(self.window_manager.lol_handle)

                            self.resurrection_switch_done = True
                            self.is_dead = False

                    # 复活后监控用户是否自己切到浏览器
                    if self.resurrection_switch_done and not self.is_dead:
                        if self.window_manager.is_browser_window_active() and not self.user_watching_douyin_warned:
                            # 只输出警告文字，不做其他操作
                            print()
                            print(BOLD + BRIGHT_GREEN + "=" * 60)
                            print(BOLD + BRIGHT_GREEN + "=  复活了还刷抖音是不是找骂？！！！                      =")
                            print(BOLD + BRIGHT_GREEN + "=" * 60)
                            print(RESET)
                            self.user_watching_douyin_warned = True
                
                time.sleep(self.config.poll_interval)
            
            except KeyboardInterrupt:
                break
            except Exception as e:
                print(f"[ERROR] 运行错误: {e}")
                time.sleep(1)
        
        print("[INFO] 程序已退出")

if __name__ == "__main__":
    try:
        import win32gui
        import win32con
    except ImportError:
        print("[ERROR] 缺少 pywin32 库，请安装:")
        print("  pip install pywin32")
        sys.exit(1)

    try:
        import keyboard
    except ImportError:
        print("[ERROR] 缺少 keyboard 库，请安装:")
        print("  pip install keyboard")
        sys.exit(1)

    try:
        import requests
    except ImportError:
        print("[ERROR] 缺少 requests 库，请安装:")
        print("  pip install requests")
        sys.exit(1)

    try:
        import colorama
    except ImportError:
        print("[ERROR] 缺少 colorama 库，请安装:")
        print("  pip install colorama")
        sys.exit(1)
    
    app = DeathSwitch()
    app.run()