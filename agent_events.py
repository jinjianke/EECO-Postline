"""公开的运行状态协议。不包含推理正文，预留状态不允许实际发出。"""
AGENT_STATES = {
    "submitting": {"label": "正在发送", "implemented": True, "source": "client"},
    "waiting": {"label": "等待模型响应", "implemented": True, "source": "client"},
    "searching": {"label": "正在搜索", "implemented": True, "source": "provider"},
    "reading_web": {"label": "正在读取网页", "implemented": True, "source": "provider"},
    "generating": {"label": "正在生成回答", "implemented": True, "source": "provider"},
    "completed": {"label": "已完成", "implemented": True, "source": "lifecycle"},
    "stopped": {"label": "已停止", "implemented": True, "source": "client"},
    "failed": {"label": "运行失败", "implemented": True, "source": "lifecycle"},
    "opening_file": {"label": "正在打开文件", "implemented": False, "source": "future"},
    "reading_file": {"label": "正在读取文件", "implemented": False, "source": "future"},
    "extracting_document": {"label": "正在解析文档", "implemented": False, "source": "future"},
    "reading_homework": {"label": "正在读取当天作业", "implemented": False, "source": "future"},
    "running_tool": {"label": "正在执行工具", "implemented": False, "source": "future"},
    "awaiting_confirmation": {"label": "等待操作确认", "implemented": False, "source": "future"},
}
PHASES = {"running", "completed", "failed", "stopped"}


def status_event(state, step_id, phase="running", detail=""):
    if state not in AGENT_STATES or not AGENT_STATES[state]["implemented"]:
        raise ValueError("状态尚未接入")
    if phase not in PHASES:
        raise ValueError("状态阶段无效")
    return {"type": "agent_status", "state": state, "step_id": step_id,
            "phase": phase, "detail": str(detail)[:500]}
