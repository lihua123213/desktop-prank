# -*- coding: utf-8 -*-
"""
Windows 桌面整蛊程序 (Native Win32 API 版)
使用真实 Windows 消息框 + 全屏覆盖 + 鼠标劫持
停止方式：强制关机 / 任务管理器结束 python.exe
"""

import tkinter as tk
import threading
import random
import time
import sys
import ctypes
from ctypes import wintypes

# ============================================================
# Windows API
# ============================================================
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# MessageBoxW
MB_OK = 0x00000000
MB_ICONERROR = 0x00000010   # 红色X图标
MB_ICONWARNING = 0x00000030  # 黄色感叹号
MB_ICONQUESTION = 0x00000020  # 问号
MB_SYSTEMMODAL = 0x00001000  # 系统模态（置顶所有窗口之上）

MessageBoxW = user32.MessageBoxW
MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
MessageBoxW.restype = wintypes.INT

MessageBeep = user32.MessageBeep

def msgbox(title, text, icon=MB_ICONERROR):
    """弹出真实的 Windows 系统消息框"""
    flags = MB_OK | icon | MB_SYSTEMMODAL
    t = threading.Thread(target=lambda: MessageBoxW(None, text, title, flags), daemon=True)
    t.start()
    return t

def beep():
    """系统蜂鸣声"""
    try:
        MessageBeep(0x00000010)  # MB_ICONHAND sound
    except:
        pass

def set_topmost(hwnd):
    """设置窗口置顶"""
    HWND_TOPMOST = -1
    SWP_NOMOVE = 0x0002
    SWP_NOSIZE = 0x0001
    user32.SetWindowPos(hwnd, HWND_TOPMOST, 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE)

def block_close(hwnd):
    """移除窗口关闭按钮"""
    GWL_STYLE = -16
    WS_SYSMENU = 0x00080000
    style = user32.GetWindowLongW(hwnd, GWL_STYLE)
    user32.SetWindowLongW(hwnd, GWL_STYLE, style & ~WS_SYSMENU)

def hide_console():
    """隐藏控制台窗口"""
    try:
        user32.ShowWindow(kernel32.GetConsoleWindow(), 0)
    except:
        pass

# ============================================================
# 全局控制
# ============================================================
MAX_MSGBOX = 20       # 同时存在的最大消息框
SPAWN_INTERVAL = 0.6  # 弹窗生成间隔
MOUSE_JITTER = True
JITTER_AMOUNT = 6

running = True
msgbox_count = 0
count_lock = threading.Lock()

# ============================================================
# 消息框内容
# ============================================================
MSGS = [
    ("系统错误 - 内存访问冲突",
     "内存地址 0x7FF8A2B3C4D0 发生访问冲突。\n"
     "指令引用了 0x0000000000000000 内存。\n"
     "该内存不能为 read。\n\n"
     "错误代码：0xC0000005"),
    ("explorer.exe - 应用程序错误",
     "应用程序无法正确启动 (0xc0000142)。\n"
     "请单击【确定】关闭应用程序。\n\n"
     "进程 ID: " + str(random.randint(1000, 9999))),
    ("Windows 安全中心 - 威胁检测",
     "检测到严重威胁！\n\n"
     "威胁名称：Ransom:Win32/WannaCry.C\n"
     "威胁级别：严重\n"
     "受影响项目：C:\\Users\\*\\Documents\\\n"
     "状态：正在加密..."),
    ("svchost.exe - 堆栈溢出",
     "系统检测到堆栈缓冲区溢出。\n"
     "这可能是由恶意软件活动引起的。\n\n"
     "受影响的模块：ntdll.dll\n"
     "偏移：+0x3a7f2\n"
     "进程 ID: " + str(random.randint(1000, 9999))),
    ("磁盘错误 - 硬盘故障",
     "Windows 检测到硬盘问题。\n\n"
     "磁盘：ST2000DM008-2FR102\n"
     "卷：C:\\\\\n"
     "故障扇区数：" + str(random.randint(100000, 999999)) + "\n\n"
     "请立即备份数据以防止永久丢失。"),
    ("lsass.exe - 安全子系统错误",
     "安全系统检测到未授权的访问尝试。\n"
     "本地安全机构子系统服务已停止。\n\n"
     "系统将在 60 秒后自动重启。\n"
     "请保存所有未保存的工作。"),
    ("ntoskrnl.exe - 内核错误",
     "检测到内核模式堆损坏。\n\n"
     "BugCheck 代码：0x00000139\n"
     "参数 1：0x0000000000000003\n"
     "参数 2：0xFFFFD0012A8B3960\n\n"
     "系统已暂停以防止进一步损坏。"),
    ("低内存警告",
     "系统内存严重不足。\n\n"
     "总物理内存：16384 MB\n"
     "可用内存：" + str(random.randint(40, 200)) + " MB\n"
     "页面文件使用率：97%\n\n"
     "请关闭以下程序以释放内存：\n"
     "   ransomware.exe (2,847 MB)\n"
     "   encryptor.exe (1,204 MB)"),
    ("Windows 更新错误",
     "安装更新时出现错误。\n\n"
     "错误代码：0x80070002\n"
     "更新 ID：KB5034441\n\n"
     "系统文件可能已损坏。\n"
     "部分 Windows 功能可能无法正常运行。"),
    ("DLL 加载失败",
     "C:\\Windows\\System32\\crypt32.dll\n"
     "错误：%1 不是有效的 Win32 应用程序。\n\n"
     "依赖于此文件的应用程序可能无法正常运行。\n"
     "建议重新安装相关程序。"),
    ("csrss.exe - 运行时错误",
     "客户端服务器运行时进程遇到严重错误。\n\n"
     "线程 ID：" + str(random.randint(1000, 9999)) + "\n"
     "异常代码：0xE06D7363\n\n"
     "系统稳定性可能受到严重影响。"),
    ("网络入侵检测",
     "Windows Defender 防火墙\n\n"
     "检测到来自外部 IP 的未授权远程访问尝试。\n"
     "来源 IP：185.220.101." + str(random.randint(10, 99)) + "\n"
     "目标端口：4444\n"
     "协议：TCP 反向 Shell\n\n"
     "您的设备可能已被远程控制。"),
    ("注册表损坏错误",
     "Windows 注册表已损坏。\n\n"
     "\\HKEY_LOCAL_MACHINE\\SYSTEM\\\n"
     "无法读取配置单元文件。\n\n"
     "系统下次启动时可能无法正常加载。\n"
     "建议使用系统还原。"),
    ("驱动程序错误",
     "驱动程序 \\Driver\\WUDFRd 未能加载。\n\n"
     "设备：ACPI\\PNP0A0A\\2&daba3ff&0\n"
     "错误代码：0xC0000022\n\n"
     "此设备无法启动。"),
    ("COM 组件错误",
     "COM 子系统检测到严重错误。\n\n"
     "类 ID：{D63B10C5-BB46-4990-A94F-E40B9D520160}\n"
     "错误：CLASS_E_CLASSNOTAVAILABLE\n\n"
     "相关服务可能已被禁用或损坏。"),
    ("服务控制管理器错误",
     "服务 'Windows Update' 意外终止。\n\n"
     "事件 ID：7034\n"
     "服务名称：wuauserv\n"
     "退出代码：0x8007042B\n\n"
     "系统将尝试在 1 分钟后重新启动该服务。"),
    ("证书验证失败",
     "此站点的安全证书已被吊销。\n\n"
     "目标：secure-update.microsoft.com\n"
     "颁发者：Microsoft RSA TLS CA 02\n"
     "吊销日期：2024-06-15\n\n"
     "不应信任此网站的内容。"),
    ("电源管理警告",
     "检测到电源浪涌。\n\n"
     "不间断电源 (UPS) 已激活。\n"
     "剩余电池电量：" + str(random.randint(1, 5)) + "%\n"
     "预计剩余时间：" + str(random.randint(1, 4)) + " 分钟\n\n"
     "请立即保存工作并关闭计算机。"),
    ("组策略客户端错误",
     "组策略客户端服务未能通过身份验证。\n\n"
     "域控制器不可用。\n"
     "此计算机的策略设置可能无法更新。\n\n"
     "错误代码：0x80070774\n"
     "域：CONTOSO.LOCAL"),
    ("关键进程终止",
     "关键系统进程已意外停止运行。\n\n"
     "进程名：winlogon.exe\n"
     "PID：" + str(random.randint(200, 900)) + "\n"
     "退出代码：0xC0000135\n"
     "故障模块：ntdll.dll\n\n"
     "系统将变得不稳定。请立即重启。"),
]

# ============================================================
# 鼠标抖动
# ============================================================
def mouse_jitter_thread():
    while running and MOUSE_JITTER:
        try:
            dx = random.randint(-JITTER_AMOUNT, JITTER_AMOUNT)
            dy = random.randint(-JITTER_AMOUNT, JITTER_AMOUNT)
            user32.mouse_event(0x0001, dx, dy, 0, 0)
        except:
            pass
        time.sleep(0.025)

# ============================================================
# 弹窗生成器
# ============================================================
def popup_spawner():
    """后台线程：持续生成 Windows 原生消息框"""
    global msgbox_count
    time.sleep(1)
    while running:
        with count_lock:
            if msgbox_count < MAX_MSGBOX:
                msgbox_count += 1
        try:
            title, text = random.choice(MSGS)
            icon = random.choice([MB_ICONERROR, MB_ICONERROR, MB_ICONWARNING])  # 偏重红色X
            t = threading.Thread(target=_single_msgbox, args=(title, text, icon), daemon=True)
            t.start()
        except:
            with count_lock:
                msgbox_count -= 1
        time.sleep(SPAWN_INTERVAL + random.uniform(0, 0.3))

def _single_msgbox(title, text, icon):
    """单个消息框线程（阻塞直到用户点击确定）"""
    global msgbox_count
    try:
        MessageBoxW(None, text, title, MB_OK | icon | MB_SYSTEMMODAL)
    finally:
        with count_lock:
            msgbox_count -= 1
        beep()

# ============================================================
# 主覆盖窗口
# ============================================================
class OverlayWindow:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("")
        self.root.attributes('-fullscreen', True)
        self.root.attributes('-topmost', True)
        self.root.attributes('-alpha', 0.93)
        self.root.configure(bg='black')
        self.root.overrideredirect(True)

        # 拦截所有键盘事件
        self.root.bind('<Key>', lambda e: 'break')
        self.root.bind('<KeyPress>', lambda e: 'break')
        self.root.bind('<KeyRelease>', lambda e: 'break')
        self.root.protocol('WM_DELETE_WINDOW', lambda: None)

        self.canvas = tk.Canvas(self.root, bg='black', highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)

        self.w = self.root.winfo_screenwidth()
        self.h = self.root.winfo_screenheight()

        self._draw()
        self.root.after(200, self._set_hwnd_props)
        self.flash_state = False
        self.flash_n = 0
        self.root.after(3000, self._flash_loop)

    def _set_hwnd_props(self):
        try:
            hwnd = self.root.winfo_id()
            if hwnd:
                set_topmost(hwnd)
                block_close(hwnd)
        except:
            pass
        self.root.after(600, self._set_hwnd_props)

    def _draw(self):
        self.canvas.delete('all')
        cx, cy = self.w // 2, self.h // 2

        # 标题
        self.canvas.create_text(cx, cy - 160,
            text="YOUR SYSTEM HAS BEEN COMPROMISED",
            fill='#ff0000', font=('Consolas', 28, 'bold'))

        self.canvas.create_text(cx, cy - 120,
            text="你的系统已被入侵",
            fill='#ff3333', font=('Microsoft YaHei', 32, 'bold'))

        # 分隔线
        self.canvas.create_line(cx - 350, cy - 80, cx + 350, cy - 80, fill='#660000', width=2)

        # 详细信息
        lines = [
            ("入侵方式：", "CVE-2024-XXXX 远程代码执行"),
            ("当前权限：", "NT AUTHORITY\\SYSTEM"),
            ("安全软件：", "已禁用"),
            ("文件状态：", "正在使用 AES-256 加密"),
            ("解密密钥：", "已上传至远程服务器"),
            ("", ""),
            ("加密进度：", "████████████████████ 100%"),
        ]
        for i, (label, value) in enumerate(lines):
            y = cy - 40 + i * 28
            if label:
                self.canvas.create_text(cx - 200, y, text=label, fill='#888888',
                                        font=('Consolas', 12), anchor='e')
                self.canvas.create_text(cx - 190, y, text=value, fill='#ff4444',
                                        font=('Consolas', 12, 'bold'), anchor='w')

        # 骷髅
        skull = [
            "            ______",
            "         .-\"      \"-.",
            "        /            \\",
            "       |              |",
            "       |,  .-.  .-.  ,|",
            "       | )(_o/  \\o_)( |",
            "       |/     /\\     \\|",
            "       (_     ^^     _)",
            "        \\__|IIIIII|__/",
            "         | \\IIIIII/ |",
            "         \\          /",
            "          `--------`",
        ]
        for i, line in enumerate(skull):
            self.canvas.create_text(cx, cy + 140 + i * 16,
                text=line, fill='#cc0000', font=('Consolas', 10))

        # 底部警告
        self.warn = self.canvas.create_text(cx, self.h - 50,
            text="!!! WARNING: DO NOT TURN OFF YOUR COMPUTER !!!",
            fill='#ff0000', font=('Consolas', 15, 'bold'))

    def _flash_loop(self):
        self.flash_n += 1
        if self.flash_n > 40:
            self.canvas.itemconfig(self.warn, fill='#880000')
            return

        self.flash_state = not self.flash_state
        bg = '#1a0000' if self.flash_state else 'black'
        self.root.configure(bg=bg)
        self.canvas.configure(bg=bg)
        fg = '#ff0000' if self.flash_state else '#880000'
        self.canvas.itemconfig(self.warn, fill=fg)

        self.root.after(350, self._flash_loop)

    def run(self):
        self.root.mainloop()

# ============================================================
# 主入口
# ============================================================
def main():
    print("[*] Launching...")
    print("[*] To stop: open Task Manager and kill python.exe, or force shutdown.")
    hide_console()

    # 鼠标抖动
    if MOUSE_JITTER:
        threading.Thread(target=mouse_jitter_thread, daemon=True).start()

    # 弹窗生成器
    threading.Thread(target=popup_spawner, daemon=True).start()

    # 立即弹出第一批弹窗
    for i in range(6):
        title, text = random.choice(MSGS)
        icon = MB_ICONERROR
        t = threading.Thread(target=_single_msgbox, args=(title, text, icon), daemon=True)
        t.start()
        with count_lock:
            msgbox_count += 1
        time.sleep(0.3)

    # 主覆盖窗口（阻塞）
    OverlayWindow().run()

if __name__ == '__main__':
    main()
