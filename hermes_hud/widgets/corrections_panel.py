"""Corrections panel — timeline of mistakes and lessons learned."""

from __future__ import annotations

import textwrap

from textual.app import ComposeResult
from textual.widgets import Static

from ..collectors.corrections import Correction, CorrectionsState


SEVERITY_STYLES = {
    "critical": ("red bold", "⚠"),
    "major": ("yellow bold", "✦"),
    "minor": ("dim", "·"),
}


class CorrectionsPanel(Static):
    """Panel showing correction events and lessons learned."""

    DEFAULT_CSS = """
    CorrectionsPanel {
        height: auto;
        padding: 1 2;
    }
    """

    def __init__(self, corrections: CorrectionsState, **kwargs):
        super().__init__(**kwargs)
        self.corrections = corrections

    def compose(self) -> ComposeResult:
        c = self.corrections

        yield Static("[bold]✦ 纠错与经验教训[/bold]")
        yield Static("")

        # Summary
        sev = c.by_severity()
        src = c.by_source()

        yield Static(
            f"  [bold]{c.total}[/bold] 纠错已吸收 │ "
            f"[red bold]{sev.get('critical', 0)} 严重[/red bold] │ "
            f"[yellow]{sev.get('major', 0)} 重要[/yellow] │ "
            f"[dim]{sev.get('minor', 0)} 轻微[/dim]"
        )
        source_parts = []
        for s, count in sorted(src.items(), key=lambda x: -x[1]):
            source_parts.append(f"{s}: {count}")
        yield Static(f"  [dim]来源: {' │ '.join(source_parts)}[/dim]")
        yield Static("")

        if not c.corrections:
            yield Static("  [dim]暂无纠错记录。这要么很了不起，要么很可疑。[/dim]")
            return

        # Explanation
        yield Static(
            "  [dim italic]这些是我犯错的时刻，被纠正的时刻，或以艰难方式"
            "学到新知的时刻。[/dim italic]"
        )
        yield Static(
            "  [dim italic]严重 = 用户发现了具体错误。重要 = 吸收了陷阱/教训。"
            " 轻微 = 记录了限制。[/dim italic]"
        )
        yield Static("")

        # Critical first, then major, then minor
        _severity_labels = {"critical": "严重", "major": "重要", "minor": "轻微"}
        for severity_level in ["critical", "major", "minor"]:
            items = [x for x in c.corrections if x.severity == severity_level]
            if not items:
                continue

            style, icon = SEVERITY_STYLES[severity_level]
            yield Static(f"  [{style}]{'─' * 60}[/{style}]")
            yield Static(f"  [{style}]{icon} {_severity_labels[severity_level]} ({len(items)})[/{style}]")
            yield Static("")

            for cor in items:
                ts_str = cor.timestamp.strftime("%Y-%m-%d %H:%M") if cor.timestamp else ""

                # Header line
                source_tag = f"[dim]({cor.source})[/dim]"
                time_tag = f"[dim]{ts_str}[/dim] " if ts_str else ""
                yield Static(f"  [{style}]{icon}[/{style}] {time_tag}{source_tag}")

                # Detail — show the full correction text wrapped
                for line in textwrap.fill(cor.detail, width=90).split("\n"):
                    yield Static(f"    [{style}]{line}[/{style}]")

                # Session context
                if cor.session_title:
                    yield Static(f"    [dim]↳ 会话: {cor.session_title}[/dim]")

                yield Static("")
