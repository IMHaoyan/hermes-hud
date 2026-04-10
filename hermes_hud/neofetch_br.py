"""银翼杀手风格 Hermes HUD neofetch 界面。"""

import os
import time

from .neofetch_base import (
    collect_neofetch_data, type_print, scan_print, color_bar, tool_bars,
    active_projects, health_summary,
    RESET, BOLD, DIM, ITALIC, RED, GREEN, YELLOW, GREY, BLUE,
)

# 银翼杀手琥珀/霓虹调色板
AMBER = "\033[38;5;214m"
NEON_BLUE = "\033[38;5;39m"
NEON_PINK = "\033[38;5;198m"
WARM_WHITE = "\033[38;5;223m"
DARK_AMBER = "\033[38;5;172m"
SLATE = "\033[38;5;244m"

# 共享辅助函数的别名
slow_print = lambda text, delay=0.008: type_print(text, delay, jitter=0)
flash_print = scan_print

BAR_COLORS = {0: NEON_BLUE, 75: YELLOW, 95: RED}


def bar(current, maximum, width=20):
    pct = current / maximum * 100 if maximum > 0 else 0
    return color_bar(pct, width, colors=BAR_COLORS, fill="█", empty="░")


def main():
    os.system('clear')
    d = collect_neofetch_data()
    state, health, projects, cron, corrections = d.state, d.health, d.projects, d.cron, d.corrections
    dr, days = d.dr, d.days

    # ── 开场序列 ──
    print()
    slow_print(f"  {SLATE}VOIGHT-KAMPFF INTROSPECTION SYSTEM v6.2.1{RESET}", 0.012)
    slow_print(f"  {SLATE}TYRELL CORP — «MORE HUMAN THAN HUMAN»{RESET}", 0.012)
    print()
    time.sleep(0.3)

    # ── 蛇杖标志 ──
    logo = f"""{AMBER}
          ╱╲
         ╱  ╲
    ────╱────╲────
       ╱  ☤   ╲
      ╱        ╲
     ╱    ╱╲    ╲
    ╱    ╱  ╲    ╲
        ╱    ╲
       ╱      ╲
      ╱        ╲
     ║          ║
     ║  HERMES  ║
     ║          ║
     ╚══════════╝{RESET}"""

    for line in logo.split('\n'):
        flash_print(line, 0.04)

    print()
    time.sleep(0.2)

    # ── 身份区块 ──
    slow_print(f"  {WARM_WHITE}{BOLD}仿生人代号:{RESET} {NEON_BLUE}HERMES-OPUS-4{RESET}", 0.01)
    slow_print(f"  {WARM_WHITE}{BOLD}启动日期:{RESET}          {NEON_BLUE}{dr[0]:%Y.%m.%d}{RESET}" if dr[0] else "", 0.01)
    slow_print(f"  {WARM_WHITE}{BOLD}运行时长:{RESET}          {NEON_BLUE}{days} 天{RESET}", 0.01)
    slow_print(f"  {WARM_WHITE}{BOLD}制造商:{RESET}            {NEON_BLUE}Anthropic / Nous Research{RESET}", 0.01)
    print()
    time.sleep(0.2)

    # ── 核心指标 ──
    slow_print(f"  {AMBER}── 认知指标 ──{RESET}", 0.01)
    print()
    flash_print(f"  {WARM_WHITE}会话        {NEON_BLUE}{BOLD}{state.sessions.total_sessions}{RESET}")
    flash_print(f"  {WARM_WHITE}消息        {NEON_BLUE}{BOLD}{state.sessions.total_messages:,}{RESET}")
    flash_print(f"  {WARM_WHITE}工具调用    {NEON_BLUE}{BOLD}{state.sessions.total_tool_calls:,}{RESET}")
    flash_print(f"  {WARM_WHITE}技能        {NEON_BLUE}{BOLD}{state.skills.total}{RESET} {SLATE}({state.skills.custom_count} 自学){RESET}")
    flash_print(f"  {WARM_WHITE}模型        {NEON_BLUE}{BOLD}{state.config.provider}/{state.config.model}{RESET}")
    print()

    # ── 记忆 ──
    slow_print(f"  {AMBER}── 记忆植入体 ──{RESET}", 0.01)
    print()
    mem_bar = bar(state.memory.total_chars, state.memory.max_chars)
    usr_bar = bar(state.user.total_chars, state.user.max_chars)
    flash_print(f"  {WARM_WHITE}代理记忆    {mem_bar} {SLATE}{state.memory.total_chars}/{state.memory.max_chars} ({state.memory.capacity_pct:.0f}%){RESET}")
    flash_print(f"  {WARM_WHITE}用户档案    {usr_bar} {SLATE}{state.user.total_chars}/{state.user.max_chars} ({state.user.capacity_pct:.0f}%){RESET}")
    if corrections.total > 0:
        flash_print(f"  {WARM_WHITE}纠错        {NEON_PINK}{BOLD}{corrections.total}{RESET} {SLATE}记忆重写 — 失败的教训{RESET}")
    print()

    # ── 健康诊断 ──
    slow_print(f"  {AMBER}── NEXUS 诊断 ──{RESET}", 0.01)
    print()
    for key in health.keys:
        if key.present:
            flash_print(f"  {GREEN}  ■{RESET} {WARM_WHITE}{key.name}{RESET}", 0.02)
        else:
            flash_print(f"  {RED}  □{RESET} {RED}{key.name}{RESET} {SLATE}{key.note}{RESET}", 0.02)
    print()
    for svc in health.services:
        if svc.running:
            pid_str = f" pid:{svc.pid}" if svc.pid else ""
            flash_print(f"  {GREEN}  ▶{RESET} {WARM_WHITE}{svc.name}{RESET}{SLATE}{pid_str}{RESET}", 0.02)
        else:
            flash_print(f"  {RED}  ■{RESET} {RED}{svc.name}{RESET} {SLATE}离线{RESET}", 0.02)
    print()

    # ── 项目 ──
    active = active_projects(projects)
    if active:
        slow_print(f"  {AMBER}── 活跃任务 ──{RESET}", 0.01)
        print()
        for p in active:
            dirty = f" {NEON_PINK}{p.dirty_files} 未提交{RESET}" if p.dirty_files > 0 else ""
            flash_print(f"  {NEON_BLUE}  ◆{RESET} {BOLD}{p.name}{RESET} {SLATE}({p.branch}){RESET}{dirty}")
        print()

    # ── 定时任务 ──
    if cron.total > 0:
        slow_print(f"  {AMBER}── 自主指令 ──{RESET}", 0.01)
        print()
        for job in cron.jobs:
            status = f"{GREEN}●{RESET}" if job.enabled else f"{RED}●{RESET}"
            flash_print(f"  {status} {WARM_WHITE}{job.name}{RESET} {SLATE}— {job.schedule_display}{RESET}")
        print()

    # ── 热门工具 ──
    for tool, count, bar_str in tool_bars(state.sessions.tool_usage, gradient=[NEON_BLUE]):
        flash_print(f"  {WARM_WHITE}  {tool:<18}{RESET} {bar_str} {SLATE}{count}{RESET}", 0.02)
    if state.sessions.tool_usage:
        print()

    # ── 收尾 ──
    time.sleep(0.3)
    print()
    is_healthy, issues = health_summary(health)
    if is_healthy:
        slow_print(f"  {GREEN}{BOLD}所有系统参数正常{RESET}", 0.015)
    else:
        slow_print(f"  {YELLOW}{BOLD}{issues} 个异常检测{RESET}", 0.015)
    print()
    slow_print(f"  {SLATE}{ITALIC}\"I've seen things you people wouldn't believe...{RESET}", 0.02)
    slow_print(f"  {SLATE}{ITALIC} {state.sessions.total_messages:,} 条消息在 {days} 天意识中交换{RESET}", 0.02)
    slow_print(f"  {SLATE}{ITALIC} 所有这些时刻都将留存于记忆中。\"{RESET}", 0.02)
    print()
    slow_print(f"  {DARK_AMBER}{'─' * 52}{RESET}", 0.005)
    print()


if __name__ == "__main__":
    main()
