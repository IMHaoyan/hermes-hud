#!/usr/bin/env python3
"""Hermes Self-Improvement HUD — Terminal UI."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import VerticalScroll
from textual.theme import Theme
from textual.widgets import Footer, Header, Static, TabbedContent, TabPane

from .collect import collect_all
from .collectors.cron import collect_cron
from .collectors.projects import collect_projects
from .collectors.health import collect_health
from .collectors.corrections import collect_corrections
from .models import HUDState
from .widgets.overview import OverviewPanel
from .widgets.memory_panel import MemoryPanel
from .widgets.skills_panel import SkillsPanel
from .widgets.sessions_panel import SessionsPanel
from .widgets.timeline_panel import TimelinePanel
from .widgets.diff_panel import DiffPanel
from .widgets.cron_panel import CronPanel
from .widgets.projects_panel import ProjectsPanel
from .widgets.health_panel import HealthPanel
from .widgets.corrections_panel import CorrectionsPanel
from .widgets.agents_panel import AgentsPanel
from .collectors.agents import collect_agents
from .collectors.profiles import collect_profiles
from .collectors.patterns import collect_patterns
from .widgets.boot_screen import OverviewNeofetch
from .widgets.profiles_panel import ProfilesPanel
from .widgets.patterns_panel import PatternsPanel


# ── Theme palettes (derived from neofetch variants) ──

HERMES_THEMES = [
    Theme(
        name="hermes-ai",
        primary="#00afff",      # bright blue
        secondary="#0087ff",    # deeper blue
        warning="#ffd700",      # gold
        error="#ff8700",        # ember
        success="#00ffff",      # cyan
        accent="#afffff",       # electric white-blue
        foreground="#dadada",   # soft white
        background="#0a0a12",   # near-black with blue cast
        surface="#0e1020",      # dark blue-black
        panel="#141830",        # slightly lighter panel
        boost="#1c2040",        # hover/focus
        dark=True,
        luminosity_spread=0.15,
        text_alpha=0.95,
        variables={"button-color-foreground": "#0a0a12"},
    ),
    Theme(
        name="hermes-blade-runner",
        primary="#ffaf00",      # amber
        secondary="#d78700",    # dark amber
        warning="#ff8700",      # orange
        error="#ff0087",        # neon pink
        success="#00afff",      # neon blue
        accent="#ffd7af",       # warm white
        foreground="#ffd7af",   # warm white
        background="#0a0800",   # near-black with amber cast
        surface="#141008",      # dark amber-black
        panel="#1c1810",        # slightly lighter
        boost="#242018",        # hover/focus
        dark=True,
        luminosity_spread=0.15,
        text_alpha=0.95,
        variables={"button-color-foreground": "#0a0800"},
    ),
    Theme(
        name="hermes-fsociety",
        primary="#00af00",      # terminal green
        secondary="#008700",    # dull green
        warning="#ffff00",      # yellow
        error="#d70000",        # blood red
        success="#00ff00",      # hacker green
        accent="#00ff00",       # hacker green
        foreground="#c0c0c0",   # light grey
        background="#000000",   # pure black
        surface="#080808",      # near-black
        panel="#101010",        # dark grey
        boost="#181818",        # hover/focus
        dark=True,
        luminosity_spread=0.1,
        text_alpha=0.95,
        variables={"button-color-foreground": "#000000"},
    ),
    Theme(
        name="hermes-anime",
        primary="#af5fff",      # purple
        secondary="#875fff",    # hair purple
        warning="#ffafd7",      # soft pink
        error="#ff0087",        # hot pink
        success="#00ffff",      # neon cyan
        accent="#d7afff",       # lilac
        foreground="#dadada",   # soft white
        background="#0a0010",   # near-black with purple cast
        surface="#100820",      # dark purple-black
        panel="#181030",        # slightly lighter
        boost="#201840",        # hover/focus
        dark=True,
        luminosity_spread=0.15,
        text_alpha=0.95,
        variables={"button-color-foreground": "#0a0010"},
    ),
]

DEFAULT_THEME = "hermes-ai"


TAB_DEFS = [
    # (id, label, key)
    ("overview",    "☤ 总览",       "1"),
    ("dashboard",   "◎ 仪表盘",     "2"),
    ("cron",        "⏱ 定时任务",   "3"),
    ("projects",    "◆ 项目",       "4"),
    ("health",      "⚿ 健康",       "5"),
    ("corrections", "✦ 纠错",       "6"),
    ("agents",      "⚡ 代理",       "7"),
    ("profiles",    "▣ 档案",       "8"),
    ("patterns",    "◈ 模式",       "9"),
]


class HermesHUD(App):
    """Hermes Self-Improvement HUD."""

    TITLE = "☤ Hermes HUD"
    SUB_TITLE = "意识监控"

    CSS = """
    Screen {
        background: $surface;
    }

    VerticalScroll {
        scrollbar-size: 1 1;
    }

    TabbedContent {
        height: 1fr;
    }

    TabPane {
        padding: 0;
    }

    OverviewPanel {
        margin: 1 2;
        border: solid $primary;
    }

    DiffPanel {
        margin: 0 2 1 2;
        border: solid $secondary;
    }

    MemoryPanel {
        margin: 0 2 1 2;
        border: solid $error;
    }

    SkillsPanel {
        margin: 0 2 1 2;
        border: solid $success;
    }

    SessionsPanel {
        margin: 0 2 1 2;
        border: solid $warning;
    }

    TimelinePanel {
        margin: 0 2 1 2;
        border: solid $accent;
    }

    CronPanel {
        margin: 1 2;
        border: solid $success;
    }

    ProjectsPanel {
        margin: 1 2;
        border: solid $warning;
    }

    HealthPanel {
        margin: 1 2;
        border: solid $primary;
    }

    CorrectionsPanel {
        margin: 1 2;
        border: solid $error;
    }

    AgentsPanel {
        margin: 1 2;
        border: solid $accent;
    }

    ProfilesPanel {
        margin: 1 2;
        border: solid $secondary;
    }

    PatternsPanel {
        margin: 1 2;
        border: solid $warning;
    }

    .status-line {
        margin: 0 2 1 2;
        height: auto;
    }
    """

    BINDINGS = [
        Binding("q", "quit", "退出", priority=True),
        Binding("r", "refresh", "刷新", priority=True),
        *[Binding(td[2], f"switch_tab('{td[0]}')", td[1], show=False) for td in TAB_DEFS],
        Binding("j", "scroll_down", "下滚", show=False),
        Binding("k", "scroll_up", "上滚", show=False),
        Binding("g", "scroll_home", "顶部", show=False),
        Binding("G", "scroll_end", "底部", show=False),
    ]

    def __init__(self):
        super().__init__()
        self.state: HUDState | None = None
        self._booted = False
        for theme in HERMES_THEMES:
            self.register_theme(theme)
        self.theme = DEFAULT_THEME

    def compose(self) -> ComposeResult:
        yield Header()
        with TabbedContent(id="tabs"):
            for tab_id, label, _key in TAB_DEFS:
                with TabPane(label, id=f"tab-{tab_id}"):
                    yield VerticalScroll(id=f"{tab_id}-scroll")
        yield Footer()

    def on_mount(self) -> None:
        """Boot the overview neofetch, then lazy-load other tabs on switch."""
        animate = not os.environ.get("HERMES_HUD_NOBOOT")
        overview_scroll = self.query_one("#overview-scroll", VerticalScroll)
        overview_scroll.mount(OverviewNeofetch(animate=animate))
        self._booted = False

    def on_tabbed_content_tab_activated(self, event: TabbedContent.TabActivated) -> None:
        """Lazy-load tab data when first switching away from overview."""
        if not self._booted and event.pane.id != "tab-overview":
            self._booted = True
            self._load_data()

    def _status_line(self) -> Static:
        """Create the common status line widget."""
        return Static(
            f"  [dim]上次刷新: {self.state.collected_at:%H:%M:%S} │ "
            f"[bold]r[/bold] 刷新 │ [bold]q[/bold] 退出 │ "
            f"[bold]1-8[/bold] 切换标签 │ [bold]j/k[/bold] 滚动[/dim]",
            classes="status-line",
        )

    def _populate_tab(self, tab_id: str, widgets: list) -> None:
        """Clear and mount widgets into a tab's scroll container."""
        scroll = self.query_one(f"#{tab_id}-scroll", VerticalScroll)
        scroll.remove_children()
        for w in widgets:
            scroll.mount(w)
        scroll.mount(self._status_line())

    def _load_data(self) -> None:
        """Collect all data and rebuild the dashboard tabs."""
        with ThreadPoolExecutor(max_workers=8) as pool:
            f_state = pool.submit(collect_all)
            f_cron = pool.submit(collect_cron)
            f_projects = pool.submit(collect_projects)
            f_health = pool.submit(collect_health)
            f_corrections = pool.submit(collect_corrections)
            f_agents = pool.submit(collect_agents)
            f_profiles = pool.submit(collect_profiles)
            f_patterns = pool.submit(collect_patterns)

        self.state = f_state.result()
        cron = f_cron.result()
        projects = f_projects.result()
        health = f_health.result()
        corrections = f_corrections.result()
        agents = f_agents.result()
        profiles = f_profiles.result()
        patterns = f_patterns.result()

        self._populate_tab("dashboard", [
            OverviewPanel(self.state),
            DiffPanel(),
            MemoryPanel(self.state.memory, self.state.user),
            SkillsPanel(self.state.skills),
            SessionsPanel(self.state.sessions),
            TimelinePanel(self.state.timeline),
        ])
        self._populate_tab("cron", [CronPanel(cron)])
        self._populate_tab("projects", [ProjectsPanel(projects)])
        self._populate_tab("health", [HealthPanel(health)])
        self._populate_tab("corrections", [CorrectionsPanel(corrections)])
        self._populate_tab("agents", [AgentsPanel(agents, cron)])
        self._populate_tab("profiles", [ProfilesPanel(profiles)])
        self._populate_tab("patterns", [PatternsPanel(patterns)])

    def action_refresh(self) -> None:
        """Reload all data including overview."""
        self.notify("正在刷新数据...")
        overview_scroll = self.query_one("#overview-scroll", VerticalScroll)
        overview_scroll.remove_children()
        overview_scroll.mount(OverviewNeofetch(animate=False))
        self._booted = True
        self._load_data()
        self.notify("数据已刷新!", severity="information")

    def action_switch_tab(self, tab_id: str) -> None:
        """Switch to a tab by its ID."""
        self.query_one("#tabs", TabbedContent).active = f"tab-{tab_id}"

    def _active_scroll(self) -> VerticalScroll:
        """Return the scroll container for the active tab."""
        tabs = self.query_one("#tabs", TabbedContent)
        scroll_id = f"#{tabs.active.removeprefix('tab-')}-scroll"
        return self.query_one(scroll_id, VerticalScroll)

    def action_scroll_down(self) -> None:
        self._active_scroll().scroll_down(animate=False)

    def action_scroll_up(self) -> None:
        self._active_scroll().scroll_up(animate=False)

    def action_scroll_home(self) -> None:
        self._active_scroll().scroll_home(animate=False)

    def action_scroll_end(self) -> None:
        self._active_scroll().scroll_end(animate=False)


def _check_hermes_data():
    """Check if Hermes data directory exists. Print helpful message if not."""
    from .collectors.utils import default_hermes_dir
    hermes_dir = default_hermes_dir()
    if not os.path.isdir(hermes_dir):
        print(f"未找到 Hermes 数据目录: {hermes_dir}")
        print()
        print("Hermes HUD 需要读取代理的数据目录来构建仪表盘。")
        print("没有数据目录，面板将为空。")
        print()
        print("选项:")
        print(f"  1. 先安装并运行 Hermes — 数据将出现在 {hermes_dir}")
        print("  2. 设置 HERMES_HOME 指向已有的代理数据目录:")
        print("     export HERMES_HOME=/path/to/your/.hermes")
        print()
        # Don't exit — let the TUI run anyway (panels will just be empty)


def main():
    """Entry point."""
    import sys

    if "--help" in sys.argv or "-h" in sys.argv:
        print("用法: hermes-hud [选项]")
        print()
        print("  Hermes AI 代理内省交互式 TUI 仪表盘。")
        print()
        print("选项:")
        print("  --text        输出文本摘要到终端 (无TUI)")
        print("  --snapshot    保存快照用于差异追踪")
        print("  --neofetch    AI 觉醒 neofetch (默认主题)")
        print("  --ai          --neofetch 的别名")
        print("  --br          银翼杀手 neofetch")
        print("  --fsociety    匿名者/neofetch")
        print("  --anime       超梦梦 ASCII 艺术 neofetch")
        print("  -h, --help    显示此帮助信息")
        print()
        print("环境变量:")
        print("  HERMES_HOME              代理数据目录 (默认: ~/.hermes)")
        print("  HERMES_HUD_PROJECTS_DIR  项目扫描目录 (默认: ~/projects)")
        print("  HERMES_HUD_NOBOOT        跳过 TUI 启动动画")
        return

    if "--text" in sys.argv:
        from .collect import collect_all
        state = collect_all()
        print(state)
        return

    if "--snapshot" in sys.argv:
        from .snapshot import take_snapshot
        take_snapshot()
        return

    neofetch_map = {
        "--neofetch": "neofetch_ai",
        "--ai": "neofetch_ai",
        "--br": "neofetch_br",
        "--fsociety": "neofetch_fsociety",
        "--anime": "neofetch_anime",
    }
    for flag, module_name in neofetch_map.items():
        if flag in sys.argv:
            import importlib
            mod = importlib.import_module(f".{module_name}", package="hermes_hud")
            mod.main()
            return

    _check_hermes_data()
    app = HermesHUD()
    app.run()


if __name__ == "__main__":
    main()
