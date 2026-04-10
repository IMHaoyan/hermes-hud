"""收集所有 Hermes HUD 数据到统一状态对象。"""

from __future__ import annotations


from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from .models import HUDState
from .collectors.memory import collect_memory
from .collectors.skills import collect_skills
from .collectors.sessions import collect_sessions
from .collectors.config import collect_config
from .collectors.timeline import build_timeline


def collect_all(hermes_dir: str | None = None) -> HUDState:
    """收集所有数据源到统一的 HUD 状态。"""
    # 配置必须先运行，这样在解析记忆文件之前就知道记忆限制
    config = collect_config(hermes_dir)

    with ThreadPoolExecutor(max_workers=4) as pool:
        f_mem = pool.submit(
            collect_memory, hermes_dir,
            config.memory_char_limit, config.user_char_limit,
        )
        f_skills = pool.submit(collect_skills, hermes_dir)
        f_sessions = pool.submit(collect_sessions, hermes_dir)

    memory, user = f_mem.result()
    skills = f_skills.result()
    sessions = f_sessions.result()

    state = HUDState(
        memory=memory,
        user=user,
        skills=skills,
        sessions=sessions,
        config=config,
        collected_at=datetime.now(),
    )

    state.timeline = build_timeline(state)

    return state


def print_summary(state: HUDState):
    """快速文本摘要，用于测试。"""
    print(f"=== Hermes HUD 状态 (采集于 {state.collected_at:%Y-%m-%d %H:%M:%S}) ===\n")

    print(f"◆ 配置: {state.config.provider}/{state.config.model} │ 后端={state.config.backend}")
    print(f"  工具集: {', '.join(state.config.toolsets)}")
    print()

    print(f"◆ 记忆: {state.memory.entry_count} 条, {state.memory.total_chars}/{state.memory.max_chars} 字 ({state.memory.capacity_pct:.0f}%)")
    cats = state.memory.count_by_category()
    print(f"  分类: {cats}")
    print()

    print(f"◆ 用户档案: {state.user.entry_count} 条, {state.user.total_chars}/{state.user.max_chars} 字 ({state.user.capacity_pct:.0f}%)")
    cats = state.user.count_by_category()
    print(f"  分类: {cats}")
    print()

    print(f"◆ 技能: {state.skills.total} 总计 ({state.skills.custom_count} 自定义)")
    cat_counts = state.skills.category_counts()
    for cat, count in sorted(cat_counts.items(), key=lambda x: -x[1]):
        print(f"  {cat}: {count}")
    print(f"  最近修改:")
    for s in state.skills.recently_modified(5):
        print(f"    {s.modified_at:%Y-%m-%d %H:%M} | {s.name} ({s.category})")
    print()

    print(f"◆ 会话: {state.sessions.total_sessions} 总计, {state.sessions.total_messages} 消息, {state.sessions.total_tool_calls} 工具调用")
    date_range = state.sessions.date_range
    if date_range[0]:
        print(f"  日期范围: {date_range[0]:%Y-%m-%d} → {date_range[1]:%Y-%m-%d}")
    sources = state.sessions.by_source()
    print(f"  平台: {sources}")
    print(f"  每日活动:")
    for ds in state.sessions.daily_stats:
        bar = "█" * min(ds.messages // 5, 40)
        print(f"    {ds.date} | {bar} {ds.messages} 消息")
    print()

    if state.sessions.tool_usage:
        print(f"◆ 常用工具:")
        for tool, count in sorted(state.sessions.tool_usage.items(), key=lambda x: -x[1])[:10]:
            print(f"    {tool}: {count}")
        print()

    print(f"◆ 时间线: {len(state.timeline)} 事件")
    # 显示里程碑和近期事件
    milestones = [e for e in state.timeline if e.event_type == "milestone"]
    for m in milestones:
        print(f"  {m.icon} {m.timestamp:%Y-%m-%d} {m.title}: {m.detail}")


if __name__ == "__main__":
    state = collect_all()
    print_summary(state)
