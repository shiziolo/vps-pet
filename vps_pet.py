```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vps-pet: Zero-dependency Linux terminal cyber-pet & telemetry monitor.
"""

import os
import sys
import time
import shutil
import socket

# ANSI 颜色定义
RESET = "\033[0m"
BOLD = "\033[1m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
MAGENTA = "\033[35m"
DIM = "\033[2m"

PETS = {
    "sleep": [
        [
            r"   |\      _,,,---,,_     ",
            r"   /,`.-'`'    -.  ;-;;,_ ",
            r"  |,4-  ) )-,_..;\ (  `'-'",
            r" '---''(_/--'  `-'\_)  zZ ",
        ],
        [
            r"   |\      _,,,---,,_     ",
            r"   /,`.-'`'    -.  ;-;;,_ ",
            r"  |,4-  ) )-,_..;\ (  `'-'",
            r" '---''(_/--'  `-'\_) Zz  ",
        ],
    ],
    "happy": [
        [
            r"    /\_/\           ___   ",
            r"   ( ^.^ )  ~喵~   /   \  ",
            r"    > ^ <         |  OK | ",
            r"   /|   |\         \___/  ",
        ],
        [
            r"    /\_/\           ___   ",
            r"   ( ^o^ )  ~喵!   /   \  ",
            r"    > ^ <         |  OK | ",
            r"   /  |  \         \___/  ",
        ],
    ],
    "busy": [
        [
            r"    /\_/\     ;;    ___   ",
            r"   ( O_O )   ;;    / ! \  ",
            r"    > ~ <         | BUSY| ",
            r"   /|   |\         \___/  ",
        ],
        [
            r"    /\_/\    ;;     ___   ",
            r"   ( >_< )  ;;     / ! \  ",
            r"    > ~ <         | BUSY| ",
            r"   /  |  \         \___/  ",
        ],
    ],
    "alert": [
        [
            r"    /\_/\    🔥🔥   ___   ",
            r"   ( X_X )  救命!  /SOS\  ",
            r"    > Д <         | HIGH| ",
            r"   /|   |\         \___/  ",
        ],
        [
            r"    /\_/\   🔥🔥    ___   ",
            r"   ( T_T )  好烫!  /SOS\  ",
            r"    > Д <         | HIGH| ",
            r"   /  |  \         \___/  ",
        ],
    ],
}


def read_cpu_times():
    with open("/proc/stat", "r") as f:
        parts = f.readline().split()[1:]
        vals = [int(x) for x in parts]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        total = sum(vals)
        return idle, total


def get_mem_info():
    mem = {}
    with open("/proc/meminfo", "r") as f:
        for line in f:
            k, v = line.split(":")
            mem[k.strip()] = int(v.strip().split()[0])
    total_mb = mem.get("MemTotal", 1) / 1024
    avail_mb = mem.get("MemAvailable", mem.get("MemFree", 0)) / 1024
    used_mb = max(0.0, total_mb - avail_mb)
    pct = (used_mb / total_mb) * 100
    return used_mb, total_mb, pct


def get_net_bytes():
    rx, tx = 0, 0
    with open("/proc/net/dev", "r") as f:
        for line in f.readlines()[2:]:
            if ":" not in line:
                continue
            iface, data = line.split(":", 1)
            iface = iface.strip()
            if iface == "lo":
                continue
            cols = data.split()
            rx += int(cols[0])
            tx += int(cols[8])
    return rx, tx


def get_uptime_str():
    with open("/proc/uptime", "r") as f:
        sec = float(f.readline().split()[0])
    days = int(sec // 86400)
    hours = int((sec % 86400) // 3600)
    mins = int((sec % 3600) // 60)
    return days, f"{days}天 {hours}小时 {mins}分"


def make_bar(pct, width=18):
    filled = int(round((min(max(pct, 0), 100) / 100.0) * width))
    color = GREEN if pct < 60 else (YELLOW if pct < 80 else RED)
    return f"{color}{'█' * filled}{DIM}{'░' * (width - filled)}{RESET}"


def fmt_speed(bps):
    for unit in ["B/s", "KB/s", "MB/s", "GB/s"]:
        if bps < 1024.0:
            return f"{bps:6.1f} {unit}"
        bps /= 1024.0
    return f"{bps:6.1f} TB/s"


def render_frame(cpu_pct, rx_speed, tx_speed, frame_idx):
    used_mb, total_mb, mem_pct = get_mem_info()
    disk = shutil.disk_usage("/")
    disk_pct = (disk.used / disk.total) * 100
    disk_used_gb = disk.used / (1024 ** 3)
    disk_total_gb = disk.total / (1024 ** 3)
    up_days, up_str = get_uptime_str()
    hostname = socket.gethostname()
    load1, load5, load15 = os.getloadavg()

    # 根据实时负载决定宠物情绪与语录
    if cpu_pct >= 80 or mem_pct >= 85:
        mood = "alert"
        color = RED
        quote = "警报！算力或内存快炸啦，快看看是不是有进程失控了！"
    elif cpu_pct >= 45 or mem_pct >= 70:
        mood = "busy"
        color = YELLOW
        quote = "正在全力搬砖处理请求中，请保持散热畅通~"
    elif cpu_pct < 12:
        mood = "sleep"
        color = CYAN
        quote = (
            f"已安稳守护主机 {up_days} 天，负载极低，先打个盹..."
            if up_days >= 7
            else "风平浪静，CPU 正在摸鱼，本喵先睡一觉..."
        )
    else:
        mood = "happy"
        color = GREEN
        quote = "各项指标健康，网络呼吸顺畅，状态满分！"

    art = PETS[mood][frame_idx % 2]

    lines = [
        f"{BOLD}{MAGENTA}╭────────────────── 🐱 VPS-PET 赛博体检仪 ──────────────────╮{RESET}",
        f"  {BOLD}主机:{RESET} {CYAN}{hostname}{RESET}   {BOLD}在线:{RESET} {GREEN}{up_str}{RESET}",
        f"  {BOLD}负载:{RESET} {load1:.2f}, {load5:.2f}, {load15:.2f}",
        f"{DIM}├───────────────────────────────────────────────────────────┤{RESET}",
        f"  {color}{art[0]}{RESET}   {BOLD}CPU :{RESET} {make_bar(cpu_pct)} {cpu_pct:5.1f}%",
        f"  {color}{art[1]}{RESET}   {BOLD}内存:{RESET} {make_bar(mem_pct)} {mem_pct:5.1f}% ({used_mb:.0f}/{total_mb:.0f}M)",
        f"  {color}{art[2]}{RESET}   {BOLD}磁盘:{RESET} {make_bar(disk_pct)} {disk_pct:5.1f}% ({disk_used_gb:.1f}/{disk_total_gb:.0f}G)",
        f"  {color}{art[3]}{RESET}   {BOLD}网络:{RESET} ↓{GREEN}{fmt_speed(rx_speed)}{RESET}  ↑{CYAN}{fmt_speed(tx_speed)}{RESET}",
        f"{DIM}├───────────────────────────────────────────────────────────┤{RESET}",
        f"  💬 {color}{quote}{RESET}",
        f"{BOLD}{MAGENTA}╰───────────────────────────────────────────────────────────╯{RESET}",
    ]
    return "\n".join(lines)


def main():
    once_mode = "--once" in sys.argv
    idle1, total1 = read_cpu_times()
    rx1, tx1 = get_net_bytes()
    t1 = time.monotonic()
    time.sleep(0.5)

    frame = 0
    if not once_mode:
        sys.stdout.write("\033[?25l")  # 隐藏光标

    try:
        while True:
            idle2, total2 = read_cpu_times()
            rx2, tx2 = get_net_bytes()
            t2 = time.monotonic()

            dt = max(t2 - t1, 0.001)
            d_total = max(total2 - total1, 1)
            d_idle = max(idle2 - idle1, 0)
            cpu_pct = (1.0 - d_idle / d_total) * 100.0
            rx_speed = max(0.0, (rx2 - rx1) / dt)
            tx_speed = max(0.0, (tx2 - tx1) / dt)

            idle1, total1, rx1, tx1, t1 = idle2, total2, rx2, tx2, t2

            output = render_frame(cpu_pct, rx_speed, tx_speed, frame)
            if once_mode:
                print(output)
                break

            sys.stdout.write("\033[H\033[J" + output + "\n")
            sys.stdout.write(f"{DIM}  按 Ctrl+C 退出实时监控 | 每 1.5 秒自动刷新{RESET}\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(1.5)
    except KeyboardInterrupt:
        pass
    finally:
        if not once_mode:
            sys.stdout.write("\033[?25h\n")


if __name__ == "__main__":
    main()
