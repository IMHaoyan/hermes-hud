"""代理面板 — 实时代理进程、定时代理、近期会话。"""

from __future__ import annotations

import re

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Static

from ..collectors.agents import AgentsState
from ..collectors.cron import CronState

_ALERT_COLORS = {
    "approval": "yellow",
    "question": "cyan",
    "error": "red",
    "stuck": "dim",
}


class AgentsPanel(Widget):
    """显示实时代理、定时代理和近期会话活动。"""

    DEFAULT_CSS = """
    AgentsPanel {
        height: auto;
        padding: 1 2;
    }
    """

    def __init__(self, agents: AgentsState, cron: CronState, **kwargs):
        super().__init__(**kwargs)
        self.agents = agents
        self.cron = cron

    def compose(self) -> ComposeResult:
        lines = []

        # ── 头部 ──
        live = self.agents.live()
        idle = self.agents.idle()
        pane_hint = ""
        if self.agents.has_tmux:
            pane_hint = f"  [dim]{len(self.agents.tmux_panes)} 面板, {self.agents.matched_pane_count} 已映射[/dim]"
        lines.append(
            f"  [bold]代理进程[/bold]  [dim]{self.agents.live_count} 活跃, {len(idle)} 空闲[/dim]{pane_hint}"
        )
        lines.append("")

        # ── 操作队列 ──
        if self.agents.operator_alerts:
            lines.append(f"  [bold]操作队列[/bold]  [dim]{len(self.agents.operator_alerts)} 等待[/dim]")
            lines.append("")
            for alert in self.agents.operator_alerts:
                color = _ALERT_COLORS.get(alert.alert_type, "dim")
                jump = f"  [dim]→ {alert.jump_hint}[/dim]" if alert.jump_hint else ""
                lines.append(
                    f"  [{color}]⚠[/{color}] [bold]{alert.agent_name}[/bold]"
                    f"  [dim][{alert.alert_type}][/dim]"
                    f"  \"{alert.summary}\"{jump}"
                )
            lines.append("")

        # ── 活跃代理 ──
        if live:
            for agent in live:
                uptime_str = f"  [dim]运行 {agent.uptime}[/dim]" if agent.uptime else ""
                cwd_str = f"  [dim]{agent.cwd}[/dim]" if agent.cwd else ""
                mem_str = f"  [dim]{agent.mem_mb} MB[/dim]" if agent.mem_mb else ""
                pid_str = f" [dim]\\[{agent.pid}][/dim]" if agent.pid else ""
                jump_str = f"  [dim]→ {agent.tmux_jump_hint}[/dim]" if agent.tmux_jump_hint else ""

                lines.append(
                    f"  [green]  ▸[/green] [bold]{agent.name}[/bold]{pid_str}"
                    f"  [green]运行中[/green]{uptime_str}{mem_str}{cwd_str}{jump_str}"
                )

                if agent.cmdline:
                    cmd = agent.cmdline
                    if len(cmd) > 70:
                        cmd = cmd[:67] + "..."
                    lines.append(f"  [dim]    {cmd}[/dim]")
        else:
            lines.append("  [dim]  无代理进程运行[/dim]")

        lines.append("")

        # ── 空闲代理 ──
        if idle:
            for agent in idle:
                lines.append(f"  [dim]  ▸ {agent.name}    未运行[/dim]")
            lines.append("")

        # ── 未匹配的 tmux 面板 ──
        unmatched = self.agents.unmatched_interesting_panes
        if unmatched:
            lines.append(
                f"  [bold]TMUX 面板[/bold]  [dim]{len(self.agents.tmux_panes)} 总计, {self.agents.matched_pane_count} 已映射[/dim]"
            )
            lines.append("")
            for pane in unmatched:
                ref = f"{pane.session_name}:{pane.window_index}.{pane.pane_index}"
                lines.append(f"  [dim]  {pane.pane_id}  {ref}  {pane.current_command}  (未匹配)[/dim]")
            lines.append("")

        # ── 定时代理 (自主任务) ──
        if self.cron.total > 0:
            lines.append(f"  [bold]自主任务[/bold]  [dim]{self.cron.active} 活跃, {self.cron.paused} 已暂停[/dim]")
            lines.append("")

            for job in self.cron.jobs:
                if job.enabled and job.state == "scheduled":
                    dot = "[green]◉[/green]"
                    status = "[green]活跃[/green]"
                elif job.state == "paused" or not job.enabled:
                    dot = "[yellow]○[/yellow]"
                    status = "[yellow]已暂停[/yellow]"
                else:
                    dot = "[dim]○[/dim]"
                    status = f"[dim]{job.state}[/dim]"

                sched = job.schedule_display
                if sched.startswith("every "):
                    sched = sched[6:]
                m = re.match(r"^(\d+)m$", sched)
                if m:
                    mins = int(m.group(1))
                    if mins >= 60 and mins % 60 == 0:
                        sched = f"{mins // 60}h"

                last_str = ""
                if job.last_run_at:
                    last_str = f"  [dim]上次: {job.last_run_at[:16]}[/dim]"

                err_str = ""
                if job.last_error:
                    err_str = "  [bold red]✗ 错误[/bold red]"

                lines.append(
                    f"  {dot} [bold]{job.name}[/bold]  {status}"
                    f"  [dim]每 {sched}[/dim]{last_str}{err_str}"
                )

                if job.deliver and job.deliver != "local":
                    lines.append(f"  [dim]    → 投递至 {job.deliver}[/dim]")

                if job.skills:
                    lines.append(f"  [dim]    技能: {', '.join(job.skills)}[/dim]")

            lines.append("")

        # ── 近期会话 ──
        if self.agents.recent_sessions:
            lines.append(f"  [bold]近期活动[/bold]  [dim]最近 {len(self.agents.recent_sessions)} 个会话[/dim]")
            lines.append("")

            for sess in self.agents.recent_sessions:
                src = sess.source
                if src == "telegram":
                    src_badge = "[cyan]tg[/cyan]"
                elif src == "cli":
                    src_badge = "[green]cli[/green]"
                elif src == "cron":
                    src_badge = "[yellow]cron[/yellow]"
                else:
                    src_badge = f"[dim]{src}[/dim]"

                ts = ""
                if sess.started_at:
                    ts = f"{sess.started_at:%m-%d %H:%M}"

                title = sess.title or "无标题"
                if len(title) > 40:
                    title = title[:37] + "..."

                dur = ""
                if sess.duration_minutes:
                    if sess.duration_minutes < 1:
                        dur = " [dim]<1分[/dim]"
                    elif sess.duration_minutes < 60:
                        dur = f" [dim]{sess.duration_minutes:.0f}分[/dim]"
                    else:
                        h = int(sess.duration_minutes // 60)
                        m = int(sess.duration_minutes % 60)
                        dur = f" [dim]{h}时{m}分[/dim]"

                stats = f"[dim]{sess.message_count} 消息[/dim]"
                if sess.tool_call_count:
                    stats += f" [dim]{sess.tool_call_count} 工具[/dim]"

                lines.append(
                    f"  [dim]{ts}[/dim]  {src_badge:>8}  {title:<42}  {stats}{dur}"
                )

            lines.append("")

        yield Static("\n".join(lines))
