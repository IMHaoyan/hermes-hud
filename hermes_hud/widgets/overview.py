"""Overview panel — top-level stats and capacity gauges."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Static, ProgressBar, Label

from ..models import HUDState
from . import CAPACITY_RED_PCT, CAPACITY_YELLOW_PCT


class CapacityBar(Static):
    """A labeled capacity bar."""

    def __init__(self, label: str, current: int, maximum: int, **kwargs):
        super().__init__(**kwargs)
        self.bar_label = label
        self.current = current
        self.maximum = maximum

    def compose(self) -> ComposeResult:
        pct = (self.current / self.maximum * 100) if self.maximum > 0 else 0
        pct = max(0, min(pct, 100))
        filled = int(pct / 100 * 30)
        empty = 30 - filled

        if pct >= CAPACITY_RED_PCT:
            color = "red"
        elif pct >= CAPACITY_YELLOW_PCT:
            color = "yellow"
        else:
            color = "green"

        bar = f"[{color}]{'█' * filled}[/{color}][dim]{'░' * empty}[/dim]"
        yield Static(f"  {self.bar_label}: {bar} {self.current}/{self.maximum} ({pct:.0f}%)")


class OverviewPanel(Static):
    """Top-level overview panel."""

    DEFAULT_CSS = """
    OverviewPanel {
        height: auto;
        padding: 1 2;
        border: solid $primary;
    }
    """

    def __init__(self, state: HUDState, **kwargs):
        super().__init__(**kwargs)
        self.state = state

    def compose(self) -> ComposeResult:
        s = self.state

        # Date range
        dr = s.sessions.date_range
        if dr[0]:
            days_active = (dr[1] - dr[0]).days + 1
            date_str = f"{dr[0]:%b %d} → {dr[1]:%b %d} ({days_active}天)"
        else:
            date_str = "无会话"
            days_active = 0

        yield Static(f"[bold]☤ HERMES 自我提升仪表盘[/bold]")
        yield Static("")
        yield Static(
            f"  [bold cyan]{s.config.provider}[/bold cyan]/{s.config.model} "
            f"│ 后端: {s.config.backend} "
            f"│ 工具集: {', '.join(s.config.toolsets)}"
        )
        yield Static("")
        yield Static(
            f"  [bold]{s.sessions.total_sessions}[/bold] 会话 │ "
            f"[bold]{s.sessions.total_messages}[/bold] 消息 │ "
            f"[bold]{s.sessions.total_tool_calls}[/bold] 工具调用 │ "
            f"[bold]{s.skills.total}[/bold] 技能 │ "
            f"{date_str}"
        )
        yield Static("")

        # Memory capacity
        yield CapacityBar("内存  ", s.memory.total_chars, s.memory.max_chars)
        yield CapacityBar("用户  ", s.user.total_chars, s.user.max_chars)
