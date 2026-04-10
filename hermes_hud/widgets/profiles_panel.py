"""档案面板 — 显示所有 Hermes 代理档案及统计信息。"""

from __future__ import annotations

from datetime import datetime

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Static

from ..models import ProfileInfo, ProfilesState
from . import CAPACITY_RED_PCT, CAPACITY_YELLOW_PCT


def _capacity_bar(pct: float, width: int = 20) -> str:
    """渲染容量条，如 [████████░░░░] 68%。"""
    clamped = max(0.0, min(100.0, pct))
    filled = int(clamped / 100 * width)
    empty = width - filled

    if clamped >= CAPACITY_RED_PCT:
        color = "red"
    elif clamped >= CAPACITY_YELLOW_PCT:
        color = "yellow"
    else:
        color = "green"

    bar = "█" * filled + "░" * empty
    return f"[{color}]\\[{bar}][/{color}] {clamped:.0f}%"


def _time_ago(dt: datetime | None) -> str:
    """将日期时间格式化为人类可读的'前'字符串。"""
    if dt is None:
        return "从未"
    delta = datetime.now() - dt
    secs = int(delta.total_seconds())
    if secs < 0:
        return "刚刚"
    if secs < 60:
        return f"{secs}秒前"
    if secs < 3600:
        return f"{secs // 60}分钟前"
    if secs < 86400:
        h = secs // 3600
        m = (secs % 3600) // 60
        return f"{h}小时{m}分钟前" if m else f"{h}小时前"
    days = secs // 86400
    return f"{days}天前"


def _format_tokens(n: int) -> str:
    """格式化令牌数，带 K/M 后缀。"""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.1f}K"
    return str(n)


def _status_dot(status: str) -> str:
    """返回带颜色的状态指示器。"""
    if status in ("active", "running"):
        return "[green]◉[/green]"
    if status in ("inactive", "stopped"):
        return "[red]○[/red]"
    if status == "n/a":
        return "[dim]·[/dim]"
    return "[yellow]?[/yellow]"


def _render_profile_card(p: ProfileInfo) -> str:
    """渲染单个档案为文本卡片。"""
    lines = []

    # ── 头部 ──
    name_display = p.name
    if p.is_default:
        name_display += "  [dim](默认)[/dim]"

    badge = ""
    if p.is_local:
        badge = "[cyan]本地[/cyan]"
    else:
        badge = f"[magenta]{p.provider}[/magenta]"

    # 活跃指示器
    active_parts = []
    if p.gateway_status == "active":
        active_parts.append("[green]网关运行[/green]")
    if p.server_status == "running":
        active_parts.append("[green]服务运行[/green]")
    if not active_parts:
        if p.gateway_status == "inactive" and p.server_status in ("stopped", "n/a"):
            active_parts.append("[dim]未激活[/dim]")

    active_str = "  ".join(active_parts)

    lines.append(f"  [bold]{name_display}[/bold]  {badge}  {active_str}")
    lines.append("")

    # ── 模型与后端 ──
    model_line = f"    模型     [bold]{p.model or '未设置'}[/bold]"
    if p.provider:
        model_line += f"  [dim]via {p.provider}[/dim]"
    lines.append(model_line)

    if p.base_url:
        lines.append(f"    后端     [dim]{p.base_url}[/dim]  {_status_dot(p.server_status)}")
    if p.context_length:
        lines.append(f"    上下文   [dim]{p.context_length:,} 令牌[/dim]")
    if p.skin:
        lines.append(f"    外观     [dim]{p.skin}[/dim]")

    # ── 人格 ──
    if p.soul_summary:
        summary = p.soul_summary
        if len(summary) > 80:
            summary = summary[:77] + "..."
        lines.append(f"    灵魂     [italic dim]{summary}[/italic dim]")

    lines.append("")

    # ── 使用统计 ──
    lines.append(f"    会话     [bold]{p.session_count}[/bold]  "
                 f"消息 [bold]{p.message_count}[/bold]  "
                 f"工具 [bold]{p.tool_call_count}[/bold]")

    tok_in = _format_tokens(p.total_input_tokens)
    tok_out = _format_tokens(p.total_output_tokens)
    tok_total = _format_tokens(p.total_tokens)
    lines.append(f"    令牌     [dim]{tok_total} 总计 ({tok_in} 入 / {tok_out} 出)[/dim]")

    last = _time_ago(p.last_active)
    lines.append(f"    活跃     [dim]{last}[/dim]")

    lines.append("")

    # ── 记忆 ──
    mem_bar = _capacity_bar(p.memory_capacity_pct, 15)
    user_bar = _capacity_bar(p.user_capacity_pct, 15)
    lines.append(f"    记忆     {mem_bar}  [dim]{p.memory_entries} 条, {p.memory_chars}/{p.memory_max_chars} 字[/dim]")
    lines.append(f"    用户     {user_bar}  [dim]{p.user_entries} 条, {p.user_chars}/{p.user_max_chars} 字[/dim]")

    lines.append("")

    # ── 技能与定时任务 ──
    lines.append(f"    技能     [bold]{p.skill_count}[/bold]  "
                 f"定时任务 [bold]{p.cron_job_count}[/bold]")

    # ── 工具集 ──
    if p.toolsets:
        ts_display = ", ".join(p.toolsets)
        lines.append(f"    工具集   [dim]{ts_display}[/dim]")

    # ── 压缩 ──
    if p.compression_enabled:
        comp = f"[green]开启[/green]"
        if p.compression_model:
            comp += f"  [dim]{p.compression_model}[/dim]"
        lines.append(f"    压缩     {comp}")

    # ── 服务 ──
    gw_dot = _status_dot(p.gateway_status)
    srv_dot = _status_dot(p.server_status)
    lines.append(f"    网关     {gw_dot} {p.gateway_status}  "
                 f"服务 {srv_dot} {p.server_status}")

    # ── API 密钥 ──
    if p.api_keys:
        keys_str = ", ".join(p.api_keys)
        lines.append(f"    密钥     [dim]{keys_str}[/dim]")

    # ── 别名 ──
    if p.has_alias:
        lines.append(f"    别名     [green]{p.name}[/green]  [dim](在 PATH 中)[/dim]")

    return "\n".join(lines)


class ProfilesPanel(Widget):
    """显示所有 Hermes 档案及详细统计。"""

    DEFAULT_CSS = """
    ProfilesPanel {
        height: auto;
        padding: 1 2;
    }
    """

    def __init__(self, profiles: ProfilesState, **kwargs):
        super().__init__(**kwargs)
        self.profiles = profiles

    def compose(self) -> ComposeResult:
        lines = []

        # ── 头部 ──
        total = self.profiles.total
        active = self.profiles.active_count
        local = len(self.profiles.local_profiles())

        lines.append(
            f"  [bold]档案[/bold]  "
            f"[dim]{total} 总计, {active} 活跃, {local} 本地[/dim]"
        )
        lines.append("")

        if not self.profiles.profiles:
            lines.append("  [dim]未找到档案。创建一个:[/dim]")
            lines.append("  [dim]  hermes profile create <名称>[/dim]")
        else:
            for i, profile in enumerate(self.profiles.profiles):
                if i > 0:
                    lines.append("")
                    lines.append("  [dim]─────────────────────────────────────────────────────[/dim]")
                    lines.append("")
                lines.append(_render_profile_card(profile))

        lines.append("")
        yield Static("\n".join(lines))
