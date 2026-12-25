"""DeepSeek 网页工具事件适配。仅保留公开动作与必要的签名上下文。"""
import json
from urllib.parse import urlsplit

from agent_events import status_event


def safe_url(value):
    if not isinstance(value, str) or len(value) > 8192:
        return ""
    try:
        parts = urlsplit(value)
        if parts.scheme.lower() not in ("http", "https") or not parts.hostname or parts.username or parts.password:
            return ""
    except ValueError:
        return ""
    return value


def clean_server_calls(steps):
    if not isinstance(steps, list) or len(steps) > 100:
        raise ValueError("网页工具上下文无效。")
    if len(json.dumps(steps)) > 2 * 1024 * 1024:
        raise ValueError("网页工具上下文过大，请新建会话。")
    cleaned = []
    for step in steps:
        if not isinstance(step, dict) or type(step.get("index")) is not int:
            raise ValueError("网页工具步骤无效。")
        calls = step.get("calls")
        if not isinstance(calls, list) or len(calls) > 100:
            raise ValueError("网页工具调用无效。")
        group = {"index": step["index"], "calls": []}
        for call in calls:
            if not isinstance(call, dict) or call.get("type") not in ("deepseek_web_search", "deepseek_read_url"):
                raise ValueError("不支持的网页工具。")
            if not isinstance(call.get("action"), dict):
                raise ValueError("网页动作无效。")
            group["calls"].append({key: call[key] for key in (
                "index", "id", "type", "kind", "action", "status", "sources", "page", "signature", "error"
            ) if key in call})
        # thinking 在当前请求中关闭。不向前端发送、持久化或回传推理正文。
        cleaned.append(group)
    return cleaned


def tool_status(event, cache=None):
    if not isinstance(event, dict) or event.get("type") not in ("call_started", "call_completed"):
        return None
    call = event.get("call")
    if cache is None:
        cache = {}
    if isinstance(call, dict):
        key = (event.get("step", 0), call.get("index", 0))
        call = {**cache.get(key, {}), **call}
        cache[key] = call
    if not isinstance(call, dict) or call.get("type") not in ("deepseek_web_search", "deepseek_read_url"):
        return None
    action = call.get("action", {})
    kind = action.get("type", action.get("action"))
    state = {"search": "searching", "open_page": "reading_web", "read_link": "reading_web",
             "find_in_page": "reading_web"}.get(kind)
    if not state:
        return None
    queries = action.get("queries", [])
    detail = "、".join(str(q) for q in queries[:5]) if isinstance(queries, list) and kind == "search" else safe_url(action.get("url"))
    step_id = "web-" + str(event.get("step", 0)) + "-" + str(call.get("index", call.get("id", 0)))
    phase = "running" if event["type"] == "call_started" else "failed" if call.get("status") == "failed" else "completed"
    return status_event(state, step_id, phase, detail)


def read_sources(steps):
    result = []
    for step in steps:
        for call in step["calls"]:
            page = call.get("page", {})
            url = safe_url(page.get("url")) if isinstance(page, dict) else ""
            if url and call.get("status") == "completed":
                result.append({"url": url, "title": str(page.get("title") or url)[:300]})
    return result


def citations(annotations):
    result, seen = [], set()
    if not isinstance(annotations, list):
        return result
    for annotation in annotations:
        if not isinstance(annotation, dict) or annotation.get("type") != "url_citation":
            continue
        citation = annotation.get("url_citation", {})
        url = safe_url(citation.get("url"))
        if not url or url in seen:
            continue
        seen.add(url)
        result.append({"url": url, "title": str(citation.get("title") or url)[:300],
                       "start_index": citation.get("start_index"), "end_index": citation.get("end_index")})
    return result
