import requests
import time
import ctypes
import ctypes.wintypes
import threading
import keyboard
import sys
import json
import webbrowser
from dataclasses import dataclass
from typing import Optional

USER32 = ctypes.windll.user32
KERNEL32 = ctypes.windll.kernel32
PSAPI = ctypes.windll.psapi

@dataclass
class Config:
    api_url: str = "https://127.0.0.1:2999/liveclientdata/allgamedata"
    poll_interval: float = 0.5
    death_threshold: int = 0
    resurrection_delay: float = 1.5
    browser_url: str = "https://www.douyin.com/?recommend=1"
    lol_window_title: str = "League of Legends"
    hotkey_toggle: str = "ctrl+shift+f12"
    hotkey_exit: str = "ctrl+shift+f11"

class WindowManager:
    def __init__(self):
        self.lol_handle = None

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
        """最大化窗口"""
        if handle:
            USER32.ShowWindow(handle, 3)  # SW_MAXIMIZE

    def bring_to_front(self, handle: int):
        """将窗口置于前台"""
        if handle:
            USER32.SetForegroundWindow(handle)

    def minimize_window(self, handle: int):
        """最小化窗口"""
        if handle:
            USER32.ShowWindow(handle, 6)  # SW_MINIMIZE

    def restore_window(self, handle: int):
        """恢复窗口（从最小化状态）"""
        if handle:
            USER32.ShowWindow(handle, 9)  # SW_RESTORE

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

class LoLGameClient:
    def __init__(self, config: Config):
        self.config = config
        self.session = requests.Session()
        self.session.verify = False
        requests.packages.urllib3.disable_warnings(requests.packages.urllib3.exceptions.InsecureRequestWarning)
        self.is_connected = False

    def get_game_data(self):
        try:
            response = self.session.get(self.config.api_url, timeout=2)
            if response.status_code == 200:
                self.is_connected = True
                return response.json()
        except:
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

class BrowserController:
    def __init__(self, config: Config):
        self.config = config
        self.douyin_opened = False
        self.window_manager = None

    def _find_douyin_window(self) -> Optional[int]:
        """查找抖音窗口"""
        if not self.window_manager:
            return None
        keywords = ["抖音", "douyin", "tiktok", "aweme"]
        for keyword in keywords:
            handle = self.window_manager.find_window_by_title_part(keyword)
            if handle:
                return handle
        return None

    def open_browser(self):
        """打开抖音浏览器"""
        try:
            # 检查是否已有抖音窗口
            existing = self._find_douyin_window()
            if existing:
                print("[INFO] 检测到已打开的抖音窗口，复用现有窗口")
                self.douyin_opened = True
                self.window_manager.maximize_window(existing)
                self.window_manager.bring_to_front(existing)
                return

            # 打开浏览器
            url = self.config.browser_url
            webbrowser.open(url, new=2, autoraise=True)
            self.douyin_opened = True
            print(f"[INFO] 已打开浏览器访问抖音")

            # 等待浏览器加载
            time.sleep(3)

            # 查找并最大化窗口
            browser_handle = self._find_douyin_window()
            if browser_handle:
                self.window_manager.maximize_window(browser_handle)
                self.window_manager.bring_to_front(browser_handle)
                print("[INFO] 浏览器窗口已最大化")
            else:
                print("[WARN] 未找到浏览器窗口")

        except Exception as e:
            print(f"[ERROR] 打开浏览器失败: {e}")

    def switch_to_douyin(self):
        """切换到抖音窗口"""
        if not self.window_manager:
            return

        handle = self._find_douyin_window()
        if handle:
            self.window_manager.maximize_window(handle)
            self.window_manager.bring_to_front(handle)
            print("[INFO] 已切换到抖音窗口")
        else:
            print("[WARN] 未找到抖音窗口，打开新窗口")
            self.douyin_opened = False
            self.open_browser()

    def pause_video(self):
        """暂停抖音视频"""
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
        self.browser_controller.window_manager = self.window_manager
        self.is_running = True
        self.is_monitoring = True
        self.is_dead = False
        self.death_time = 0
        self.resurrection_detected = False
        self.resurrection_switch_done = False
        self.user_watching_douyin_warned = False
        self.lock = threading.Lock()
        self.on_status_change = None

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

    def toggle_monitoring(self):
        with self.lock:
            self.is_monitoring = not self.is_monitoring
        status = "开启" if self.is_monitoring else "暂停"
        print(f"[INFO] 监控已{status}")
        if self.on_status_change:
            self.on_status_change(f"监控{status}")

    def stop(self):
        with self.lock:
            self.is_running = False
            self.is_monitoring = False
        print("[INFO] 正在退出...")

    def register_hotkeys(self):
        keyboard.add_hotkey(self.config.hotkey_toggle, self.toggle_monitoring)
        keyboard.add_hotkey(self.config.hotkey_exit, self.stop)
        print("[INFO] 快捷键已注册:")
        print(f"  {self.config.hotkey_toggle} - 切换监控状态")
        print(f"  {self.config.hotkey_exit} - 退出程序")

    def run(self):
        print("=" * 50)
        print("  LOL 瘤子工具 v1.0")
        print("=" * 50)
        print("[INFO] 正在启动...")

        self.load_config()
        self.register_hotkeys()

        # 检查是否已有抖音窗口
        existing_douyin = self.browser_controller._find_douyin_window()
        if existing_douyin:
            self.browser_controller.douyin_opened = True
            print("[INFO] 检测到已打开的抖音窗口")
        else:
            self.browser_controller.douyin_opened = False

        print("[INFO] 等待游戏连接...")

        if self.on_status_change:
            self.on_status_change("等待游戏连接...")

        while self.is_running:
            try:
                with self.lock:
                    monitoring = self.is_monitoring

                if not monitoring:
                    if self.on_status_change:
                        self.on_status_change("监控已暂停")
                    time.sleep(0.5)
                    continue

                game_data = self.game_client.get_game_data()

                if not game_data:
                    if self.on_status_change:
                        self.on_status_change("等待游戏连接...")
                    time.sleep(self.config.poll_interval)
                    continue

                if self.on_status_change:
                    self.on_status_change("监控中...")

                # ===== 死亡检测 =====
                if self.game_client.is_player_dead(game_data):
                    if not self.is_dead:
                        self.is_dead = True
                        self.death_time = time.time()
                        self.resurrection_detected = False
                        self.resurrection_switch_done = False
                        self.user_watching_douyin_warned = False
                        print("[EVENT] 玩家死亡！正在切屏...")

                        # 保存游戏窗口句柄并最小化
                        self.window_manager.lol_handle = self.window_manager.find_window(self.config.lol_window_title)
                        if self.window_manager.lol_handle:
                            self.window_manager.minimize_window(self.window_manager.lol_handle)

                        # 打开或切换到抖音
                        if self.browser_controller.douyin_opened:
                            print("[INFO] 浏览器已打开，切换到抖音...")
                            self.browser_controller.switch_to_douyin()
                        else:
                            self.browser_controller.open_browser()

                        # 确保抖音窗口最大化
                        time.sleep(0.5)
                        douyin_handle = self.browser_controller._find_douyin_window()
                        if douyin_handle:
                            self.window_manager.maximize_window(douyin_handle)
                            self.window_manager.bring_to_front(douyin_handle)

                # ===== 复活检测 =====
                else:
                    if self.is_dead and time.time() - self.death_time > self.config.resurrection_delay:
                        if not self.resurrection_detected:
                            self.resurrection_detected = True
                            print("[EVENT] 玩家复活！正在切回游戏...")

                            # 先暂停抖音（此时抖音在前台）
                            self.browser_controller.pause_video()
                            time.sleep(0.2)

                            # 切回游戏窗口
                            lol_handle = self.window_manager.lol_handle
                            if lol_handle:
                                # 从最小化状态恢复游戏窗口
                                self.window_manager.restore_window(lol_handle)
                                self.window_manager.bring_to_front(lol_handle)
                                print("[INFO] 已切回游戏窗口")
                            else:
                                # 重新查找游戏窗口
                                lol_handle = self.window_manager.find_window(self.config.lol_window_title)
                                if lol_handle:
                                    self.window_manager.restore_window(lol_handle)
                                    self.window_manager.bring_to_front(lol_handle)
                                    print("[INFO] 已切回游戏窗口")
                                else:
                                    print("[WARN] 未找到游戏窗口")

                            self.resurrection_switch_done = True
                            self.is_dead = False

                # ===== 复活后监控用户行为 =====
                if self.resurrection_switch_done and not self.is_dead:
                    if self.window_manager.is_browser_window_active() and not self.user_watching_douyin_warned:
                        print()
                        print("=" * 60)
                        print("  复活了还刷抖音是不是找骂？！！！")
                        print("=" * 60)
                        self.user_watching_douyin_warned = True

                time.sleep(self.config.poll_interval)

            except Exception as e:
                print(f"[ERROR] 运行错误: {e}")
                time.sleep(1)

        print("[INFO] 程序已退出")

def run_gui():
    """运行带 GUI 的主程序"""
    import tkinter as tk
    from tkinter.scrolledtext import ScrolledText
    import queue

    # 创建消息队列用于线程间通信
    log_queue = queue.Queue()
    status_queue = queue.Queue()

    # 重定向 print 到 GUI
    original_print = print
    def gui_print(*args, **kwargs):
        msg = " ".join(str(a) for a in args)
        original_print(msg, **kwargs)
        log_queue.put(msg)

    # 替换全局 print
    import builtins
    builtins.print = gui_print

    # 创建主窗口
    root = tk.Tk()
    root.title("LOL瘤子工具")
    root.geometry("500x480")
    root.resizable(False, False)
    root.configure(bg="#1a1a2e")

    # 尝试设置图标
    try:
        icon_path = os.path.join(os.path.dirname(sys.executable if getattr(sys, 'frozen', False) else __file__), "瘤子必备.ico")
        if os.path.exists(icon_path):
            root.iconbitmap(icon_path)
    except:
        pass

    # 主框架
    main_frame = tk.Frame(root, bg="#1a1a2e")
    main_frame.pack(fill="both", expand=True, padx=15, pady=15)

    # 标题区域
    title_frame = tk.Frame(main_frame, bg="#1a1a2e")
    title_frame.pack(fill="x", pady=(0, 15))

    title_label = tk.Label(title_frame, text="LOL 瘤子工具", font=("微软雅黑", 20, "bold"), bg="#1a1a2e", fg="#00d4ff")
    title_label.pack(side="left", expand=True)

    status_indicator = tk.Label(title_frame, text="●", font=("Arial", 20), bg="#1a1a2e", fg="#333333")
    status_indicator.pack(side="right", padx=(0, 15))

    # 状态区域
    status_frame = tk.Frame(main_frame, bg="#16213e", relief="groove", bd=2)
    status_frame.pack(fill="x", pady=(0, 10))
    
    status_title = tk.Label(status_frame, text="当前状态", font=("微软雅黑", 10, "bold"), bg="#16213e", fg="#e0e0e0")
    status_title.pack(anchor="w", padx=10, pady=(5, 0))
    
    status_var = tk.StringVar(value="等待启动...")
    status_label = tk.Label(status_frame, textvariable=status_var, font=("微软雅黑", 14), bg="#16213e", fg="#e0e0e0")
    status_label.pack(fill="x", padx=10, pady=(0, 10))

    # 按钮框架 - 放在状态区域之后
    button_frame = tk.Frame(main_frame, bg="#1a1a2e")
    button_frame.pack(fill="x", pady=(0, 15))

    # 创建 DeathSwitch 实例
    app = DeathSwitch()

    # 状态回调
    def on_status_change(status):
        status_queue.put(status)

    app.on_status_change = on_status_change

    # 暂停按钮 - 使用更明显的样式
    toggle_var = tk.StringVar(value="暂停监控")
    def toggle_monitoring():
        app.toggle_monitoring()
        toggle_var.set("开启监控" if not app.is_monitoring else "暂停监控")
        if app.is_monitoring:
            status_indicator.config(fg="#00ff00")
        else:
            status_indicator.config(fg="#ff6b6b")

    toggle_btn = tk.Button(button_frame, textvariable=toggle_var, command=toggle_monitoring, width=12, font=("微软雅黑", 10), bg="#2d5a27", fg="#ffffff", activebackground="#3d7a37", relief="raised", bd=2, padx=15, pady=8)
    toggle_btn.pack(side="left", padx=10)

    # 退出按钮
    def exit_app():
        app.stop()
        root.after(500, root.destroy)

    exit_btn = tk.Button(button_frame, text="退出程序", command=exit_app, width=12, font=("微软雅黑", 10), bg="#5a2727", fg="#ffffff", activebackground="#7a3737", relief="raised", bd=2, padx=15, pady=8)
    exit_btn.pack(side="left", padx=10)

    # 重置按钮
    def reset_browser():
        app.browser_controller.douyin_opened = False
        print("[INFO] 已重置浏览器状态")

    reset_btn = tk.Button(button_frame, text="重置浏览器", command=reset_browser, width=12, font=("微软雅黑", 10), bg="#274a5a", fg="#ffffff", activebackground="#375a6a", relief="raised", bd=2, padx=15, pady=8)
    reset_btn.pack(side="left", padx=10)

    # 日志区域 - 放在按钮之后，使用expand=True
    log_frame = tk.Frame(main_frame, bg="#16213e", relief="groove", bd=2)
    log_frame.pack(fill="both", expand=True, pady=(0, 10))
    
    log_title = tk.Label(log_frame, text="运行日志", font=("微软雅黑", 10, "bold"), bg="#16213e", fg="#e0e0e0")
    log_title.pack(anchor="w", padx=10, pady=(5, 0))
    
    log_text = ScrolledText(log_frame, height=15, font=("Consolas", 10), state="disabled", bg="#1a1a2e", fg="#e0e0e0", insertbackground="#e0e0e0", selectbackground="#4a4a6a", relief="flat")
    log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    # 快捷键提示
    hotkey_frame = tk.Frame(main_frame, bg="#1a1a2e")
    hotkey_frame.pack(fill="x")

    hotkey_label1 = tk.Label(hotkey_frame, text="快捷键: ", font=("微软雅黑", 9), bg="#1a1a2e", fg="#888888")
    hotkey_label1.pack(side="left")

    hotkey_label2 = tk.Label(hotkey_frame, text="Ctrl+Shift+F12", font=("微软雅黑", 9, "bold"), bg="#1a1a2e", fg="#00d4ff")
    hotkey_label2.pack(side="left", padx=2)

    hotkey_label3 = tk.Label(hotkey_frame, text="切换监控  |  ", font=("微软雅黑", 9), bg="#1a1a2e", fg="#888888")
    hotkey_label3.pack(side="left")

    hotkey_label4 = tk.Label(hotkey_frame, text="Ctrl+Shift+F11", font=("微软雅黑", 9, "bold"), bg="#1a1a2e", fg="#ff6b6b")
    hotkey_label4.pack(side="left", padx=2)

    hotkey_label5 = tk.Label(hotkey_frame, text="退出程序", font=("微软雅黑", 9), bg="#1a1a2e", fg="#888888")
    hotkey_label5.pack(side="left")

    # 更新日志
    def update_log():
        try:
            while True:
                msg = log_queue.get_nowait()
                log_text.config(state="normal")
                
                if "[ERROR]" in msg:
                    log_text.insert("end", msg + "\n", "error")
                elif "[WARN]" in msg:
                    log_text.insert("end", msg + "\n", "warning")
                elif "[EVENT]" in msg:
                    log_text.insert("end", msg + "\n", "event")
                elif "是不是找骂" in msg:
                    log_text.insert("end", msg + "\n", "warning")
                else:
                    log_text.insert("end", msg + "\n")
                
                log_text.see("end")
                log_text.config(state="disabled")
        except queue.Empty:
            pass
        root.after(100, update_log)

    # 更新状态
    def update_status():
        try:
            while True:
                status = status_queue.get_nowait()
                status_var.set(status)
                if "监控中" in status:
                    status_indicator.config(fg="#00ff00")
                elif "暂停" in status:
                    status_indicator.config(fg="#ff6b6b")
                else:
                    status_indicator.config(fg="#ffff00")
        except queue.Empty:
            pass
        root.after(100, update_status)

    # 启动监控线程
    def start_monitor_thread():
        thread = threading.Thread(target=app.run, daemon=True)
        thread.start()
        status_indicator.config(fg="#ffff00")

    # 设置日志标签样式
    log_text.tag_configure("error", foreground="#ff6b6b")
    log_text.tag_configure("warning", foreground="#ffaa00")
    log_text.tag_configure("event", foreground="#00d4ff")

    root.after(100, update_log)
    root.after(100, update_status)
    root.after(200, start_monitor_thread)

    root.mainloop()

if __name__ == "__main__":
    import os
    
    # 检查依赖
    try:
        import requests
        import keyboard
    except ImportError as e:
        print(f"[ERROR] 缺少依赖库: {e}")
        sys.exit(1)

    run_gui()