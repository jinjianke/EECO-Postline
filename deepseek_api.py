"""DeepSeek 官方 Chat Completions 代理，不向浏览器返回密钥。"""
import base64
import binascii
import json
import os
import socket
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

from flask import Blueprint, Response, jsonify, request, stream_with_context
from agent_events import AGENT_STATES, status_event
from web_events import clean_server_calls, citations, tool_status, read_sources

ENDPOINT = "https://api.deepseek.com/chat/completions"
MODELS = [
    {"id": "deepseek-flash", "name": "DeepSeek Flash · 图文", "vision": True, "web_search": True},
    {"id": "deepseek-v4-pro", "name": "DeepSeek Pro · 文字", "vision": False, "web_search": False},
]
MODEL_IDS = {model["id"] for model in MODELS}


class ConfigError(ValueError):
    pass


def load_settings(directory):
    path = directory / "deepseek.local.json"
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    except (OSError, ValueError):
        raise ConfigError("本地 deepseek.local.json 格式无效，请检查 JSON 内容。") from None
    if not isinstance(settings, dict):
        raise ConfigError("deepseek.local.json 必须是 JSON 对象。")
    key = os.environ.get("DEEPSEEK_API_KEY") or settings.get("api_key", "")
    model = os.environ.get("DEEPSEEK_MODEL") or settings.get("model", "deepseek-flash")
    prompt = settings.get("system_prompt", "")
    max_tokens = settings.get("max_tokens", 4096)
    if not isinstance(key, str) or any(ch.isspace() for ch in key):
        raise ConfigError("API Key 格式无效，请移除空格和换行。")
    if not isinstance(model, str) or model not in MODEL_IDS:
        raise ConfigError("请配置支持的 DeepSeek 官方模型。")
    if not isinstance(prompt, str) or len(prompt) > 20000:
        raise ConfigError("system_prompt 必须是长度不超过 20000 的字符串。")
    if type(max_tokens) is not int or not 1 <= max_tokens <= 16384:
        raise ConfigError("max_tokens 必须是 1 到 16384 的整数。")
    return {"key": key, "model": model, "prompt": prompt, "max_tokens": max_tokens}


def normalize_messages(data, model):
    if not isinstance(data, dict):
        raise ValueError("请求体必须是 JSON 对象。")
    messages = data.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= 80:
        raise ValueError("每次请发送 1 到 80 条消息，过长的对话请新建会话。")
    result, characters = [], 0
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
            raise ValueError("消息角色或格式无效。")
        role, text = message["role"], message.get("text", "")
        images = message.get("images", [])
        if not isinstance(text, str) or len(text) > 20000:
            raise ValueError("单条消息文字不能超过 20000 字符。")
        characters += len(text)
        if characters > 200000:
            raise ValueError("对话文字过长，请新建会话。")
        if not isinstance(images, list) or len(images) > 4 or (role == "assistant" and images):
            raise ValueError("每条用户消息最多支持 4 张图片。")
        if images and model != "deepseek-flash":
            raise ValueError("此对话包含图片，请选择 DeepSeek Flash 图文模型。")
        content = [{"type": "text", "text": text}] if text else []
        for image in images:
            src = image.get("src") if isinstance(image, dict) else None
            if not isinstance(src, str):
                raise ValueError("图片格式无效。")
            header, separator, encoded = src.partition(",")
            formats = {
                "data:image/jpeg;base64": lambda raw: raw.startswith(b"\xff\xd8\xff"),
                "data:image/png;base64": lambda raw: raw.startswith(b"\x89PNG\r\n\x1a\n"),
                "data:image/webp;base64": lambda raw: raw.startswith(b"RIFF") and raw[8:12] == b"WEBP",
            }
            if not separator or header not in formats or len(encoded) > 8 * 1024 * 1024:
                raise ValueError("图片必须是有效 JPG、PNG 或 WebP，编码前不超过 6 MB。")
            try:
                raw = base64.b64decode(encoded, validate=True)
            except (ValueError, binascii.Error):
                raise ValueError("图片编码无效。") from None
            if not formats[header](raw):
                raise ValueError("图片内容与格式不匹配。")
            content.append({"type": "image_url", "image_url": {"url": src}})
        if not content:
            raise ValueError("消息不能是空内容。")
        normalized = {"role": role, "content": content if images else text}
        if role == "assistant" and model == "deepseek-flash" and message.get("server_tool_calls"):
            normalized["server_tool_calls"] = clean_server_calls(message["server_tool_calls"])
        result.append(normalized)
    if result[-1]["role"] != "user":
        raise ValueError("最后一条消息必须是用户问题。")
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def open_completion(payload, key):
    req = Request(ENDPOINT, method="POST", data=json.dumps(payload).encode("utf-8"),
                  headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                           "Accept": "text/event-stream", "User-Agent": "EECO-Postline/EecoBot"})
    return build_opener(NoRedirect()).open(req, timeout=60)


def sse(event):
    return "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"


def completion_events(upstream):
    finish_reason = None
    generating = False
    tool_cache, cited_sources, page_sources = {}, [], []
    try:
        yield sse(status_event("waiting", "request"))
        while True:
            line = upstream.readline(1024 * 1024)
            if not line:
                raise ValueError("upstream ended before DONE")
            if not line.startswith(b"data:"):
                continue
            value = line[5:].strip()
            if value == b"[DONE]":
                yield sse({"type": "done", "finish_reason": finish_reason})
                return
            chunk = json.loads(value)
            if chunk.get("error"):
                raise ValueError("upstream stream error")
            for choice in chunk.get("choices", []):
                tool_event = tool_status(choice.get("server_tool_event"), tool_cache)
                if tool_event:
                    yield sse(tool_event)
                # 只输出正式回答，不把 reasoning_content 当成回答显示或存储。
                content = choice.get("delta", {}).get("content")
                if isinstance(content, str) and content:
                    if not generating:
                        generating = True
                        yield sse(status_event("generating", "answer"))
                    yield sse({"type": "delta", "text": content})
                delta = choice.get("delta", {})
                if delta.get("server_tool_calls"):
                    steps = clean_server_calls(delta["server_tool_calls"])
                    yield sse({"type": "context", "server_tool_calls": steps})
                    page_sources = read_sources(steps)
                if delta.get("annotations"):
                    cited_sources = citations(delta["annotations"])
                if delta.get("server_tool_calls") or delta.get("annotations"):
                    combined = {source["url"]: source for source in page_sources + cited_sources}
                    yield sse({"type": "sources", "sources": list(combined.values())})
                if choice.get("finish_reason"):
                    finish_reason = choice["finish_reason"]
    except (OSError, ValueError, TypeError, AttributeError):
        yield sse({"type": "error", "message": "回答连接中断或超时，已保留收到的内容，可重新回答。"})
    finally:
        upstream.close()


def create_blueprint(data_directory):
    bp = Blueprint("deepseek", __name__)

    @bp.get("/api/eecobot/config")
    def config():
        try:
            settings = load_settings(data_directory())
            return jsonify(ready=bool(settings["key"]), models=MODELS, default_model=settings["model"], agent_states=AGENT_STATES,
                           message="" if settings["key"] else "请在程序目录 deepseek.local.json 中填写 DeepSeek API Key。")
        except ConfigError as error:
            return jsonify(ready=False, models=MODELS, default_model="deepseek-flash", message=str(error), agent_states=AGENT_STATES)

    @bp.post("/api/eecobot/chat")
    def chat():
        request.max_content_length = 32 * 1024 * 1024
        if request.headers.get("Origin") and request.headers["Origin"].rstrip("/") != request.host_url.rstrip("/"):
            return jsonify(error="不允许跨站发起问答。"), 403
        try:
            settings = load_settings(data_directory())
        except ConfigError as error:
            return jsonify(error=str(error)), 503
        if not settings["key"]:
            return jsonify(error="尚未配置 DeepSeek API Key，请填写 deepseek.local.json。"), 503
        data = request.get_json(silent=True)
        model = data.get("model", settings["model"]) if isinstance(data, dict) else settings["model"]
        if not isinstance(model, str) or model not in MODEL_IDS:
            return jsonify(error="请选择支持的 DeepSeek 官方模型。"), 400
        web_search = data.get("web_search", False) if isinstance(data, dict) else False
        if type(web_search) is not bool:
            return jsonify(error="联网搜索开关格式无效。"), 400
        if web_search and model != "deepseek-flash":
            return jsonify(error="联网搜索当前仅支持 DeepSeek Flash，请切换模型。"), 400
        try:
            messages = normalize_messages(data, model)
        except ValueError as error:
            return jsonify(error=str(error)), 400
        if settings["prompt"]:
            messages.insert(0, {"role": "system", "content": settings["prompt"]})
        payload = {"model": model, "messages": messages, "stream": True,
                   "max_tokens": settings["max_tokens"], "thinking": {"type": "disabled"}}
        if web_search:
            payload["tools"] = [{"type": "deepseek_web_search"}, {"type": "deepseek_read_url"}]
        try:
            upstream = open_completion(payload, settings["key"])
        except HTTPError as error:
            status = error.code
            error.close()
            messages_by_status = {
                400: "DeepSeek 拒绝了请求，请检查模型、图片或对话内容。",
                401: "DeepSeek API Key 无效，请检查本地配置。",
                402: "DeepSeek 账户余额不足，请充值后重试。",
                429: "DeepSeek 请求过于频繁，请稍后重试。",
            }
            return jsonify(error=messages_by_status.get(status, "DeepSeek 服务暂时不可用，请稍后重试。")), 502
        except (URLError, OSError, socket.timeout):
            return jsonify(error="无法连接 DeepSeek，请检查网络后重试。"), 502
        return Response(stream_with_context(completion_events(upstream)), mimetype="text/event-stream",
                        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    @bp.errorhandler(413)
    def too_large(error):
        return jsonify(error="本次对话图片过多，请减少图片或新建会话。"), 413

    return bp
