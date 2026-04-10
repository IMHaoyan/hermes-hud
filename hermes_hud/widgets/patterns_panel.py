"""提示模式面板 — 任务聚类、重复请求、高峰时段、工具工作流。"""

from __future__ import annotations

from rich.markup import escape
from textual.app import ComposeResult
from textual.widgets import Static

from ..models import PatternsState

_SPARKLINE_BLOCKS = " ▁▂▃▄▅▆▇█"


class PatternsPanel(Static):
    """面板：提示模式分析。"""

    DEFAULT_CSS = """
    PatternsPanel {
        height: auto;
        padding: 1 2;
    }
    """

    def __init__(self, patterns: PatternsState, **kwargs):
        super().__init__(**kwargs)
        self.patterns = patterns

    def compose(self) -> ComposeResult:
        p = self.patterns

        yield Static("[bold]◈ 提示模式[/bold]")
        yield Static(
            f"  已分析: [bold]{p.total_user_messages:,}[/bold] 条用户消息 "
            f"跨越 [bold]{p.total_sessions}[/bold] 个会话"
        )
        yield Static("")

        yield Static("  [bold underline]你让代理做什么[/bold underline]")
        if p.clusters:
            max_count = p.clusters[0].count
            for c in p.clusters:
                bar_len = int(c.count / max(max_count, 1) * 28)
                bar = "█" * bar_len + "░" * (28 - bar_len)
                pct = int(c.count / max(p.total_sessions, 1) * 100)
                yield Static(
                    f"  [bold]{c.label:<12}[/bold] [cyan]{bar}[/cyan] "
                    f"{c.count} 会话 ({pct}%)  "
                    f"[dim]平均 {c.avg_messages:.0f} 消息, {c.avg_tool_calls:.0f} 工具[/dim]"
                )
        else:
            yield Static("  [dim]暂无会话数据[/dim]")
        yield Static("")

        yield Static("  [bold underline]你的工作时段[/bold underline]")
        if p.hourly_activity:
            max_sessions = max(h.sessions for h in p.hourly_activity) or 1
            parts = []
            for h in p.hourly_activity:
                idx = int(h.sessions / max_sessions * (len(_SPARKLINE_BLOCKS) - 1))
                char = _SPARKLINE_BLOCKS[idx]
                if h.sessions == max_sessions and max_sessions > 0:
                    parts.append(f"[green]{h.hour:02d}[bold]{char}[/bold][/green]")
                elif h.sessions > max_sessions * 0.5:
                    parts.append(f"[yellow]{h.hour:02d}{char}[/yellow]")
                else:
                    parts.append(f"[dim]{h.hour:02d}{char}[/dim]")
            yield Static("  " + "  ".join(parts[:12]))
            yield Static("  " + "  ".join(parts[12:]))
            if p.peak_hour is not None:
                peak = p.hourly_activity[p.peak_hour]
                yield Static(
                    f"  高峰: [bold green]{p.peak_hour:02d}:00[/bold green] "
                    f"[dim]({peak.sessions} 会话)[/dim]"
                )
        yield Static("")

        yield Static("  [bold underline]重复请求[/bold underline]")
        if p.repeated_prompts:
            for r in p.repeated_prompts:
                text = escape(r.pattern[:70])
                if r.could_be_skill:
                    yield Static(
                        f"  [bold yellow]⚡[/bold yellow] [italic]\"{text}\"[/italic] "
                        f"— [bold]{r.count}[/bold] 次  "
                        f"[yellow dim](可以做成技能?)[/yellow dim]"
                    )
                else:
                    yield Static(
                        f"     [dim]\"{text}\"[/dim] "
                        f"— {r.count} 次"
                    )
        else:
            yield Static("  [dim]未检测到重复请求[/dim]")
        yield Static("")

        yield Static("  [bold underline]常用工具链[/bold underline]")
        if p.tool_workflows:
            max_wf = p.tool_workflows[0].count if p.tool_workflows else 1
            for wf in p.tool_workflows:
                seq = " [dim]→[/dim] ".join(
                    f"[cyan]{escape(t)}[/cyan]" for t in wf.tool_sequence
                )
                bar_len = int(wf.count / max(max_wf, 1) * 16)
                bar = "▓" * bar_len
                yield Static(f"  {seq}   [magenta]{bar}[/magenta] {wf.count}")
        else:
            yield Static("  [dim]未发现工具序列[/dim]")
