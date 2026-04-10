"""差异面板 — 显示自上次快照以来的变化。"""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Static

from ..snapshot import load_snapshots, diff_report


class DiffPanel(Static):
    """面板：显示自上次快照以来的变化。"""

    DEFAULT_CSS = """
    DiffPanel {
        height: auto;
        padding: 1 2;
        border: solid $secondary;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("[bold]◐ 成长增量[/bold]")
        yield Static("")

        snapshots = load_snapshots()

        if len(snapshots) < 2:
            yield Static("  [dim]仅有一个快照。每天运行 snapshot 以追踪变化。[/dim]")
            yield Static(f"  [dim]快照数: {len(snapshots)}[/dim]")
            if snapshots:
                s = snapshots[0]
                yield Static(f"  [dim]首个快照: {s.get('timestamp', '未知')}[/dim]")
            return

        current = snapshots[-1]
        previous = snapshots[-2]

        yield Static(
            f"  对比: [dim]{previous.get('timestamp', '?')}[/dim] → "
            f"[bold]{current.get('timestamp', '?')}[/bold]"
        )
        yield Static(f"  [dim](共 {len(snapshots)} 个快照)[/dim]")
        yield Static("")

        # Render diff
        fields = [
            ("sessions", "会话", "cyan"),
            ("messages", "消息", "cyan"),
            ("tool_calls", "工具调用", "cyan"),
            ("skills", "技能", "green"),
            ("custom_skills", "自定义技能", "green bold"),
            ("memory_entries", "记忆条目", "red"),
            ("user_entries", "用户条目", "red"),
            ("tokens", "令牌", "yellow"),
        ]

        for key, label, color in fields:
            cur = current.get(key, 0)
            prev = previous.get(key, 0)
            delta = cur - prev
            if delta > 0:
                yield Static(f"  [{color}]↑ {label}: {prev:,} → {cur:,} (+{delta:,})[/{color}]")
            elif delta < 0:
                yield Static(f"  [red]↓ {label}: {prev:,} → {cur:,} ({delta:,})[/red]")
            else:
                yield Static(f"  [dim]= {label}: {cur:,} (未变化)[/dim]")

        # Category changes
        cur_cats = set(current.get("categories", []))
        prev_cats = set(previous.get("categories", []))
        new_cats = cur_cats - prev_cats
        lost_cats = prev_cats - cur_cats
        if new_cats:
            yield Static(f"  [green bold]★ 新增分类: {', '.join(sorted(new_cats))}[/green bold]")
        if lost_cats:
            yield Static(f"  [red]✗ 消失分类: {', '.join(sorted(lost_cats))}[/red]")
