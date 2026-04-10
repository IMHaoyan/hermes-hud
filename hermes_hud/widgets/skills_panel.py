"""Skills panel — category breakdown and recently modified."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Static

from ..models import SkillsState


class SkillsPanel(Static):
    """Panel showing skill library overview."""

    DEFAULT_CSS = """
    SkillsPanel {
        height: auto;
        padding: 1 2;
        border: solid $accent;
    }
    """

    def __init__(self, skills: SkillsState, **kwargs):
        super().__init__(**kwargs)
        self.skills = skills

    def compose(self) -> ComposeResult:
        yield Static("[bold]⚙ 技能库[/bold]")
        yield Static("")

        yield Static(
            f"  [bold]{self.skills.total}[/bold] 技能 │ "
            f"[bold green]{self.skills.custom_count}[/bold green] 自定义 │ "
            f"{self.skills.total - self.skills.custom_count} 内置 │ "
            f"{len(self.skills.category_counts())} 个分类"
        )
        yield Static("")

        # Category bar chart
        yield Static("  [bold underline]分类[/bold underline]")
        cat_counts = self.skills.category_counts()
        max_count = max(cat_counts.values()) if cat_counts else 1
        for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
            bar_len = int(count / max_count * 25)
            bar = "▓" * bar_len
            yield Static(f"  {cat:<24} [cyan]{bar}[/cyan] {count}")

        yield Static("")

        # Recently modified
        yield Static("  [bold underline]最近修改[/bold underline]")
        for skill in self.skills.recently_modified(5):
            custom_tag = " [green]★ 自定义[/green]" if skill.is_custom else ""
            yield Static(
                f"  {skill.modified_at:%Y-%m-%d %H:%M} │ "
                f"[bold]{skill.name}[/bold] ({skill.category}){custom_tag}"
            )
