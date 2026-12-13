cat << 'EOF' > vps_pet.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
vps-pet v2.1: Zero-dependency Linux terminal cyber-pet & telemetry dashboard.
"""

import os
import re
import sys
import time
import shutil
import socket
import platform
import unicodedata

# ANSI 颜色定义
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[96m"
BLUE = "\033[94m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED = "\033[91m"
MAGENTA = "\033[95m"
WHITE = "\033[97m"

# 严格等宽 24 列纯 ASCII 宠物帧，确保中线绝对笔直
PETS = {
    "sleep": [
        [
            r"  |\      _,,,---,,_    ",
            r"  /,`.-'`'    -.  ;-;;,_",
            r" |,4-  ) )-,_..;\ (  `'-",
            r"'---''(_/--'  `-'\_) zZ ",
            r"    [ IDLE / SLEEP ]    ",
        ],
        [
            r"  |\      _,,,---,,_    ",
            r"  /,`.-'`'    -.  ;-;;,_",
            r" |,4-  ) )-,_..;\ (  `'-",
            r"'---''(_/--'  `-'\_) Zz ",
            r"    [ IDLE / SLEEP ]    ",
        ],
    ],
    "happy": [
        [
            r"      /\_/\             ",
            r"     ( ^.^ )  ~ Meow ~  ",
            r"      > ^ <             ",
            r"     /|   |\            ",
            r"    [ HEALTHY / OK ]    ",
        ],
        [
            r"      /\_/\             ",
            r"     ( ^o^ )  ~ Meow !  ",
            r"      > ^ <             ",
            r"     /  |  \            ",
            r"    [ HEALTHY / OK ]    ",
        ],
    ],
    "busy": [
        [
            r"      /\_/\    ;;       ",
            r"     ( O_O )   ;;       ",
            r"      > ~ <   Working   ",
            r"     /|   |\            ",
            r"    [ BUSY / LOAD ]     ",
        ],
        [
            r"      /\_/\   ;;        ",
            r"     ( >_< )  ;;        ",
            r"      > ~ <   Working   ",
            r"     /  |  \            ",
            r"    [ BUSY / LOAD ]     ",
        ],
    ],
    "alert": [
        [
            r"      /\_/\    !!       ",
            r"     ( X_X )  SOS !!    ",
            r"      > o <             ",
            r"     /|   |\            ",
            r"    [ HIGH LOAD ! ]     ",
        ],
        [
            r"      /\_/\   !!        ",
            r"     ( T_T )  HOT !!    ",
            r"      > o <             ",
            r"     /  |  \            ",
            r"    [ HIGH LOAD ! ]     ",
        ],
    ],
}


def strip_ansi(text):
    return re.sub(r"\033\[[0-9;]*m", "", text)


def disp_width(text):
    clean = strip_ansi(text)
    w = 0
    for ch in clean:
        if unicodedata.combining(ch):
            continue
        ea = unicodedata.east_asian_width(ch)
        w += 2 if ea in ("W", "F") or ord(ch) > 0x1F000 else 1
    return w


def fit_width(text, target_width):
    """按终端实际显示宽度精确补齐空格，绝不溢出"""
    cur = disp_width(text)
    if cur <= target_width:
        return text + (" " * (target_width - cur))
    # 若极端情况下超宽，按可见字符安全截断
    out, w = [], 0
    i = 0
    while i < len(text):
        if text[i] == "\033":
            m = re.match(r"\033\[[0-9;]*m", text[i:])
            if m:
                out.append(m.group(0))
                i += len(m.group(0))
                continue
        ch = text[i]
        cw = 2 if unicodedata.east_asian_width(ch) in ("W", "F") or ord(ch) > 0x1F000 else 1
        if w + cw > target_width - 1:
            out.append("…")
            w += 1
            break
        out.append(ch)
        w += cw
        i += 1
    out.append(RESET + (" " * max(0, target_width - w)))
    return "".join(out)


def read_cpu():
    with open("/proc/stat", "r") as f:
        vals = [int(x) for x in f.readline().split()[1:]]
        idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
        return idle, sum(vals)


def get_mem():
    m = {}
    with open("/proc/meminfo", "r") as f:
        for line in f:
            k, v = line.split(":")
            m[k.strip()] = int(v.strip().split()[0])
    tot = m.get("MemTotal", 1) / 1024
    avail = m.get("MemAvailable", m.get("MemFree", 0)) / 1024
    used = max(0.0, tot - avail)
    swap_tot = m.get("SwapTotal", 0) / 1024
    swap_used = max(0.0, swap_tot - m.get("SwapFree", 0) / 1024)
    return used, tot, (used / tot) * 100, swap_used, swap_tot


def get_net():
    rx = tx = 0
    with open("/proc/net/dev", "r") as f:
        for line in f.readlines()[2:]:
            if ":" in line and not line.strip().startswith("lo:"):
                cols = line.split(":", 1)[1].split()
                rx += int(cols[0])
                tx += int(cols[8])
    return rx, tx


def get_os_info():
    distro = platform.system()
    try:
        with open("/etc/os-release", "r") as f:
            for line in f:
                if line.startswith("PRETTY_NAME="):
                    raw = line.split("=", 1)[1].strip().strip('"')
                    # 去掉括号里的版本代号，例如 "Debian GNU/Linux 11 (bullseye)" -> "Debian GNU/Linux 11"
                    distro = re.sub(r"\s*\([^)]*\)", "", raw).strip()
                    break
    except Exception:
        pass
    cc = "unknown"
    try:
        with open("/proc/sys/net/ipv4/tcp_congestion_control", "r") as f:
            cc = f.read().strip()
    except Exception:
        pass
    return distro, os.cpu_count() or 1, cc


def fmt_bytes(b):
    for u in ["B", "KB", "MB", "GB", "TB"]:
        if b < 1024.0:
            return f"{b:.1f}{u}"
        b /= 1024.0
    return f"{b:.1f}PB"


def fmt_speed(bps):
    for u in ["B/s", "KB/s", "MB/s", "GB/s"]:
        if bps < 1024.0:
            return f"{bps:6.1f} {u}"
        bps /= 1024.0
    return f"{bps:6.1f} TB/s"


def make_bar(pct, width=18):
    pct_clamped = min(max(pct, 0.0), 100.0)
    filled = int(round((pct_clamped / 100.0) * width))
    color = GREEN if pct < 60 else (YELLOW if pct < 80 else RED)
    return f"{color}{'━' * filled}{DIM}{'─' * (width - filled)}{RESET}"


def render_dashboard(cpu, rx_s, tx_s, rx_tot, tx_tot, frame, center=True):
    used_m, tot_m, mem_p, sw_used, sw_tot = get_mem()
    disk = shutil.disk_usage("/")
    disk_p = (disk.used / disk.total) * 100
    sec = float(open("/proc/uptime").read().split()[0])
    days, hrs, mins = int(sec // 86400), int((sec % 86400) // 3600), int((sec % 3600) // 60)
    l1, l5, l15 = os.getloadavg()
    distro, cores, cc = get_os_info()
    hostname = socket.gethostname()

    if cpu >= 80 or mem_p >= 85:
        mood, col, badge = "alert", RED, f"{RED}{BOLD}● ALERT{RESET}"
        quote = "警报！算力或内存接近满载，建议立即检查高占用进程！"
    elif cpu >= 45 or mem_p >= 70:
        mood, col, badge = "busy", YELLOW, f"{YELLOW}{BOLD}● BUSY{RESET}"
        quote = "服务器正在高效处理任务中，各项指标稳健运行~"
    elif cpu < 12:
        mood, col, badge = "sleep", CYAN, f"{CYAN}{BOLD}● IDLE{RESET}"
        quote = (
            f"已连续安稳守护 {days} 天，当前算力充裕，本喵小憩片刻..."
            if days >= 3
            else "风平浪静，CPU 正在摸鱼，本喵先安心打个盹..."
        )
    else:
        mood, col, badge = "happy", GREEN, f"{GREEN}{BOLD}● HEALTHY{RESET}"
        quote = "系统心跳平稳，网络呼吸顺畅，一切处于最佳状态！"

    art = PETS[mood][frame % 2]
    INNER_W = 78  # 总宽 80 列，彻底杜绝右侧溢出

    def box_line(content):
        return f"{MAGENTA}│{RESET} {fit_width(content, INNER_W - 2)} {MAGENTA}│{RESET}"

    def divider():
        return f"{MAGENTA}├{'─' * INNER_W}┤{RESET}"

    title_text = " 🐱 VPS-PET 赛博体检仪 v2.1 "
    side_len = INNER_W - disp_width(title_text)
    left_bar = "─" * (side_len // 2)
    right_bar = "─" * (side_len - len(left_bar))
    top_border = f"{MAGENTA}╭{left_bar}{BOLD}{WHITE}{title_text}{RESET}{MAGENTA}{right_bar}╮{RESET}"
    bot_border = f"{MAGENTA}╰{'─' * INNER_W}╯{RESET}"

    sw_str = f"{sw_used/1024:.1f}/{sw_tot/1024:.1f}G" if sw_tot > 0 else "OFF"
    row_sys1 = f"{BOLD}主机:{RESET} {CYAN}{hostname}{RESET}   {DIM}│{RESET}   {BOLD}系统:{RESET} {WHITE}{distro}{RESET}   {DIM}│{RESET}   {badge}"
    row_sys2 = f"{BOLD}在线:{RESET} {GREEN}{days}天{hrs}时{mins}分{RESET}   {DIM}│{RESET}   {BOLD}负载:{RESET} {YELLOW}{l1:.2f} / {l5:.2f} / {l15:.2f}{RESET}   {DIM}│{RESET}   {BOLD}拥塞:{RESET} {BLUE}{cc.upper()}{RESET}"

    split_rows = [
        f"{col}{art[0]}{RESET} {DIM}│{RESET} {BOLD}CPU ({cores}核):{RESET} {make_bar(cpu)} {BOLD}{cpu:5.1f}%{RESET}",
        f"{col}{art[1]}{RESET} {DIM}│{RESET} {BOLD}内存占用:{RESET} {make_bar(mem_p)} {BOLD}{mem_p:5.1f}%{RESET} {DIM}({used_m:.0f}/{tot_m:.0f}M){RESET}",
        f"{col}{art[2]}{RESET} {DIM}│{RESET} {BOLD}磁盘空间:{RESET} {make_bar(disk_p)} {BOLD}{disk_p:5.1f}%{RESET} {DIM}({disk.used/(1024**3):.1f}/{disk.total/(1024**3):.0f}G){RESET}",
        f"{col}{art[3]}{RESET} {DIM}│{RESET} {BOLD}实时网速:{RESET} ↓{GREEN}{fmt_speed(rx_s)}{RESET}  ↑{CYAN}{fmt_speed(tx_s)}{RESET}",
        f"{col}{BOLD}{art[4]}{RESET} {DIM}│{RESET} {BOLD}累计流量:{RESET} ↓{WHITE}{fmt_bytes(rx_tot)}{RESET} ↑{WHITE}{fmt_bytes(tx_tot)}{RESET} {DIM}Swap:{sw_str}{RESET}",
    ]

    footer_hint = f"{DIM}按 Ctrl+C 退出实时看板  •  每 1.5 秒自动刷新{RESET}"

    card = [
        top_border,
        box_line(row_sys1),
        box_line(row_sys2),
        divider(),
        *[box_line(r) for r in split_rows],
        divider(),
        box_line(f"💬 {col}{quote}{RESET}"),
        bot_border,
        f"  {footer_hint}",
    ]

    if not center:
        return "\n".join(card)

    term_cols, term_rows = shutil.get_terminal_size((80, 24))
    box_total_w = INNER_W + 2
    left_pad = " " * max(0, (term_cols - box_total_w) // 2)
    top_pad_lines = max(0, (term_rows - len(card)) // 2)

    centered_lines = ["\n" * top_pad_lines] if top_pad_lines > 0 else []
    for line in card:
        centered_lines.append(left_pad + line)
    return "\n".join(centered_lines)


def main():
    once = "--once" in sys.argv
    i1, t1 = read_cpu()
    rx1, tx1 = get_net()
    ts1 = time.monotonic()
    time.sleep(0.5)

    frame = 0
    if not once:
        sys.stdout.write("\033[?25l")

    try:
        while True:
            i2, t2 = read_cpu()
            rx2, tx2 = get_net()
            ts2 = time.monotonic()

            dt = max(ts2 - ts1, 0.001)
            cpu = (1.0 - max(i2 - i1, 0) / max(t2 - t1, 1)) * 100.0
            rx_s = max(0.0, (rx2 - rx1) / dt)
            tx_s = max(0.0, (tx2 - tx1) / dt)
            i1, t1, rx1, tx1, ts1 = i2, t2, rx2, tx2, ts2

            output = render_dashboard(cpu, rx_s, tx_s, rx2, tx2, frame, center=(not once))
            if once:
                print(output)
                break

            sys.stdout.write("\033[H\033[J" + output + "\n")
            sys.stdout.flush()
            frame += 1
            time.sleep(1.5)
    except KeyboardInterrupt:
        pass
    finally:
        if not once:
            sys.stdout.write("\033[?25h\n")


if __name__ == "__main__":
    main()
EOF
chmod +x vps_pet.py && python3 vps_pet.py
