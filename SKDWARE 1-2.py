import tkinter as tk
import random
import time
import threading
import ctypes
import winsound
import os
import platform
import socket
import psutil
from datetime import datetime

DURATION = 15
MAIN_TEXT = "SKDWARE"
FPS_DELAY = 25
SHAKE_RANGE = 125
GLITCH_INTENSITY = 1.27
TRAIL_LENGTH = 13
NUM_GLITCH_BARS = 35
NUM_SCANLINES = 150
CONSOLE_SCROLL_LINES = 25
TEXT_COLORS = [
    "#FF0000", "#FF7F00", "#FFFF00", "#00FF00",
    "#00FFFF", "#0000FF", "#8B00FF", "#FF1493",
    "#FF69B4", "#00FF7F", "#7FFF00", "#FF4500"
]
BG_COLORS = [
    "#000000", "#111111", "#222222", "#333333", "#444444",
    "#550000", "#005500", "#000055", "#555500", "#550055",
    "#005555", "#FFFFFF", "#FF00FF", "#00FFFF", "#FFFF00"
]
GLITCH_CHARS = "SKDWARE#$%&@!?"

user32 = ctypes.windll.user32
EnumDisplayMonitors = user32.EnumDisplayMonitors
monitors = []

class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

def monitor_enum_proc(hMonitor, hdcMonitor, lprcMonitor, dwData):
    r = lprcMonitor.contents
    monitors.append({
        "x": r.left, "y": r.top,
        "width": r.right - r.left, "height": r.bottom - r.top
    })
    return 1

EnumDisplayMonitors(
    0, 0,
    ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.POINTER(RECT), ctypes.c_double)(monitor_enum_proc),
    0
)

def get_basic_info():
    try: username = os.getlogin()
    except: username = "Unknown"
    hostname = platform.node()
    os_version = platform.platform()
    screen_res = f"{user32.GetSystemMetrics(0)}x{user32.GetSystemMetrics(1)}"
    try: ip_address = socket.gethostbyname(socket.gethostname())
    except: ip_address = "Unknown"
    return f"User: {username}\nHost: {hostname}\nOS: {os_version}\nRes: {screen_res}\nIP: {ip_address}"

def get_cpu_ram_info():
    try: cpu = platform.processor()
    except: cpu = "Unknown"
    try: ram = f"{round(psutil.virtual_memory().total/(1024**3),2)} GB"
    except: ram = "Unknown"
    return f"CPU: {cpu}\nRAM: {ram}"

def get_disk_info():
    try:
        partitions = psutil.disk_partitions()
        disk_info = ""
        for p in partitions:
            usage = psutil.disk_usage(p.mountpoint)
            disk_info += f"{p.device}: {round(usage.percent,1)}% used\n"
        return disk_info.strip()
    except:
        return "Disk: Unknown"

def get_python_time_info():
    python_ver = platform.python_version()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"Python: {python_ver}\nTime: {now}"

def get_full_system_info():
    return "\n".join([
        get_basic_info(),
        get_cpu_ram_info(),
        get_disk_info(),
        get_python_time_info()
    ])

def play_beeps():
    for _ in range(25):
        winsound.MessageBeep(winsound.MB_ICONHAND)
        time.sleep(0.15)

class OverlayTimer:
    def __init__(self, canvas, x, y, font=("Consolas", 24), fill="#FF00FF", countdown=None):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.font = font
        self.fill = fill
        self.countdown = countdown
        self.start_time = time.time()
        self.timer_id = self.canvas.create_text(self.x, self.y,
                                                text="", font=self.font,
                                                fill=self.fill, anchor="ne")
        self.update_timer()

    def update_timer(self):
        elapsed = time.time() - self.start_time
        if self.countdown:
            remaining = max(0, int(self.countdown - elapsed))
            mins = remaining // 60
            secs = remaining % 60
            display_text = f"Timer: {mins:02}:{secs:02}"
        else:
            total = int(elapsed)
            mins = total // 60
            secs = total % 60
            display_text = f"Time: {mins:02}:{secs:02}"

        self.canvas.itemconfig(self.timer_id, text=display_text)
        self.canvas.after(500, self.update_timer)

class TrippyOverlay:
    def __init__(self, monitor):
        self.monitor = monitor
        self.root = tk.Tk()
        self.root.geometry(f"{monitor['width']}x{monitor['height']}+{monitor['x']}+{monitor['y']}")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg="black")
        self.root.config(cursor="none")
        self.root.focus_force()

        self.root.bind_all("<Alt_L>", lambda e: "break")
        self.root.bind_all("<Alt_R>", lambda e: "break")
        self.root.bind_all("<F4>", lambda e: "break")
        self.root.bind_all("<Control_L>", lambda e: "break")
        self.root.bind_all("<Control_R>", lambda e: "break")
        self.root.protocol("WM_DELETE_WINDOW", lambda: None)

        self.canvas = tk.Canvas(self.root, bg="black", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.center_x = monitor["width"] // 2
        self.center_y = monitor["height"] // 2
        self.start_time = time.time()

        self.text_id = self.canvas.create_text(self.center_x, self.center_y,
                                               text=MAIN_TEXT, font=("Arial Black", 140),
                                               fill="red", anchor="center")

        self.info_lines = [get_full_system_info()]
        self.info_id = self.canvas.create_text(20, 20,
                                              text="\n".join(self.info_lines[-CONSOLE_SCROLL_LINES:]),
                                              font=("Consolas", 18), fill="#00FF00", anchor="nw")

        self.bars = [self.canvas.create_rectangle(0,0,10,10,fill=random.choice(TEXT_COLORS),outline="")
                     for _ in range(NUM_GLITCH_BARS)]

        self.scanlines = []
        for i in range(NUM_SCANLINES):
            y = int(i*(monitor['height']/NUM_SCANLINES))
            self.scanlines.append(self.canvas.create_rectangle(0,y,monitor['width'],y+1,fill="#000",outline=""))

        self.trail = []
        self.console_log_index = 0
        self.fake_logs = ["https://skd-v2.godaddysites.com/"]

        self.timer = OverlayTimer(self.canvas, self.monitor['width']-20, 20, countdown=DURATION)
        self.animate()

    def update_console(self):
        if self.console_log_index < len(self.fake_logs):
            self.info_lines.append(self.fake_logs[self.console_log_index])
            self.console_log_index += 1
        self.canvas.itemconfig(self.info_id, text="\n".join(self.info_lines[-CONSOLE_SCROLL_LINES:]))

    def animate_skware_text(self):
        corrupted = "".join(random.choice(GLITCH_CHARS) if random.random() < GLITCH_INTENSITY
                            else MAIN_TEXT[i % len(MAIN_TEXT)]
                            for i in range(len(MAIN_TEXT)))
        self.canvas.itemconfig(self.text_id, text=corrupted, fill=random.choice(TEXT_COLORS))
        x_off = random.randint(-SHAKE_RANGE, SHAKE_RANGE)
        y_off = random.randint(-SHAKE_RANGE, SHAKE_RANGE)
        self.canvas.coords(self.text_id, self.center_x + x_off, self.center_y + y_off)
        return corrupted

    def animate_glitch_bars(self):
        for bar in self.bars:
            x = random.randint(0, self.monitor['width'])
            y = random.randint(0, self.monitor['height'])
            w = random.randint(50, 600)
            h = random.randint(2, 10)
            self.canvas.coords(bar, x, y, x + w, y + h)
            self.canvas.itemconfig(bar, fill=random.choice(TEXT_COLORS))

    def animate_scanlines(self):
        for line in self.scanlines:
            self.canvas.itemconfig(line, fill=random.choice(["#000","#050505","#101010","#151515"]))

    def animate_burn_in_trail(self, corrupted):
        trail_item = self.canvas.create_text(
            self.center_x + random.randint(-SHAKE_RANGE, SHAKE_RANGE),
            self.center_y + random.randint(-SHAKE_RANGE, SHAKE_RANGE),
            text=corrupted,
            font=("Arial Black", random.randint(60, 120)),
            fill=random.choice(TEXT_COLORS)
        )
        self.trail.append(trail_item)
        if len(self.trail) > TRAIL_LENGTH:
            old = self.trail.pop(0)
            self.canvas.delete(old)

    def animate_background_flash(self):
        if random.random() < 0.1:
            self.root.configure(bg=random.choice(TEXT_COLORS))
        else:
            self.root.configure(bg=random.choice(BG_COLORS))

    def animate(self):
        elapsed = time.time() - self.start_time
        if elapsed >= DURATION:
            self.root.destroy()
            return

        self.update_console()
        corrupted_text = self.animate_skware_text()
        self.animate_glitch_bars()
        self.animate_scanlines()
        self.animate_burn_in_trail(corrupted_text)
        self.animate_background_flash()
        self.root.after(FPS_DELAY, self.animate)

if __name__ == "__main__":
    threading.Thread(target=play_beeps, daemon=True).start()
    overlays = [TrippyOverlay(m) for m in monitors]
    for overlay in overlays:
        overlay.root.after(0, lambda o=overlay: None)
        overlay.root.mainloop()