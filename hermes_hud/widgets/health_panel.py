"""Health panel — API keys, services, system status."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.widgets import Static

from ..collectors.health import HealthState

# Provider → primary API key name
_PROVIDER_KEY_MAP = {
    "anthropic": "ANTHROPIC_API_KEY",
    "openrouter": "OPENROUTER_API_KEY",
    "fireworks": "FIREWORKS_API_KEY",
    "xai": "XAI_API_KEY",
}
_ALWAYS_CRITICAL = {"TELEGRAM_BOT_TOKEN"}


def _critical_keys(provider: str) -> set[str]:
    """Return the set of key names considered critical for the given provider."""
    primary = _PROVIDER_KEY_MAP.get(provider.lower(), "ANTHROPIC_API_KEY")
    return {primary} | _ALWAYS_CRITICAL


class HealthPanel(Static):
    """Panel showing system health status."""

    DEFAULT_CSS = """
    HealthPanel {
        height: auto;
        padding: 1 2;
    }
    """

    def __init__(self, health: HealthState, **kwargs):
        super().__init__(**kwargs)
        self.health = health

    def compose(self) -> ComposeResult:
        h = self.health

        # Overall status
        if h.all_healthy:
            yield Static("[bold green]⚿ 系统健康 — 一切正常[/bold green]")
        else:
            problems = h.keys_missing + sum(1 for s in h.services if not s.running)
            yield Static(f"[bold yellow]⚿ 系统健康 — {problems} 个问题[/bold yellow]")
        yield Static("")

        # Model & Provider
        yield Static(
            f"  模型: [bold]{h.config_provider}/{h.config_model}[/bold]"
        )
        db_size = f"{h.state_db_size / 1024 / 1024:.1f} MB" if h.state_db_size else "?"
        yield Static(
            f"  状态数据库: {'[green]存在[/green]' if h.state_db_exists else '[red]缺失[/red]'}"
            f" ({db_size})"
        )
        yield Static("")

        # API Keys
        yield Static("  [bold underline]API 密钥[/bold underline]")
        for key in h.keys:
            if key.present:
                yield Static(f"  [green]✔ {key.name}[/green]")
            else:
                note = f" — {key.note}" if key.note else ""
                yield Static(f"  [red]✗ {key.name}[/red][dim]{note}[/dim]")
        yield Static(
            f"  [dim]{h.keys_ok} 已配置, {h.keys_missing} 缺失[/dim]"
        )
        yield Static("")

        # Services
        yield Static("  [bold underline]服务[/bold underline]")
        for svc in h.services:
            if svc.running:
                pid_str = f" (pid {svc.pid})" if svc.pid else ""
                yield Static(f"  [green]✔ {svc.name}{pid_str}[/green]")
            else:
                note = f" — {svc.note}" if svc.note else ""
                yield Static(f"  [red]✗ {svc.name}[/red][dim]{note}[/dim]")
        yield Static("")

        # Quick diagnostics
        yield Static("  [bold underline]诊断[/bold underline]")

        if not h.hermes_dir_exists:
            yield Static("  [red bold]✗ 未找到 ~/.hermes 目录![/red bold]")

        critical = _critical_keys(h.config_provider)
        missing_critical = []
        missing_optional = []
        for k in h.keys:
            if not k.present:
                if k.name in critical:
                    missing_critical.append(k)
                else:
                    missing_optional.append(k)
        if missing_critical:
            for k in missing_critical:
                yield Static(f"  [red bold]⚠ {k.name} 缺失 — 核心功能受影响[/red bold]")
        if missing_optional:
            names = ", ".join(k.name for k in missing_optional)
            yield Static(f"  [yellow]◐ 可选密钥未设置: {names}[/yellow]")

        dead_services = [s for s in h.services if not s.running and "unavailable" not in (s.note or "")]
        if dead_services:
            for s in dead_services:
                yield Static(f"  [yellow]◐ {s.name} 未运行[/yellow]")

        if h.all_healthy and not missing_optional:
            yield Static("  [green]所有系统正常。[/green]")
        elif h.all_healthy:
            yield Static("  [green]核心系统正常。上方可选密钥可按需添加。[/green]")
