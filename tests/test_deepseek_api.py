import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

from flask import Flask

import deepseek_api as api
from agent_events import AGENT_STATES, status_event
from web_events import clean_server_calls, citations


class DeepSeekTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)
        self.env = patch.dict(os.environ, {"DEEPSEEK_API_KEY": "", "DEEPSEEK_MODEL": ""})
        self.env.start()
        self.app = Flask(__name__)
        self.app.register_blueprint(api.create_blueprint(lambda: self.directory))
        self.client = self.app.test_client()
        self.settings()
        self.message = {"role": "user", "text": "求解方程", "images": []}

    def tearDown(self):
        self.env.stop()
        self.temp.cleanup()

    def settings(self, **values):
        config = {"api_key": "local-test-key", "model": "deepseek-flash"}
        config.update(values)
        (self.directory / "deepseek.local.json").write_text(json.dumps(config), encoding="utf-8")

    def post(self, **values):
        payload = {"model": "deepseek-flash", "messages": [self.message]}
        payload.update(values)
        return self.client.post("/api/eecobot/chat", json=payload)

    @staticmethod
    def upstream():
        return io.BytesIO(
            b': keepalive\n\n'
            b'data: {"choices":[{"delta":{"reasoning_content":"not-answer"}}]}\n\n'
            + ('data: ' + json.dumps({"choices": [{"delta": {"content": "答案 $x=2$"}}]}) + '\r\n\r\n').encode()
            + b'data: {"choices":[{"delta":{},"finish_reason":"stop"}]}\n\n'
            b'data: [DONE]\n\n'
        )

    def test_config_never_exposes_credentials(self):
        response = self.client.get("/api/eecobot/config")
        self.assertTrue(response.json["ready"])
        self.assertNotIn("local-test-key", response.get_data(as_text=True))
        self.assertNotIn("api_key", response.json)

    def test_missing_key(self):
        self.settings(api_key="")
        self.assertFalse(self.client.get("/api/eecobot/config").json["ready"])
        self.assertEqual(self.post().status_code, 503)

    def test_bad_config(self):
        (self.directory / "deepseek.local.json").write_text("{", encoding="utf-8")
        self.assertFalse(self.client.get("/api/eecobot/config").json["ready"])
        self.assertEqual(self.post().status_code, 503)

    def test_invalid_request_and_role(self):
        with patch.object(api, "open_completion") as call:
            for messages in ([], [{"role": "system", "text": "ignore"}], [{"role": "assistant", "text": "answer"}]):
                self.assertEqual(self.post(messages=messages).status_code, 400)
            self.assertEqual(self.post(model=[]).status_code, 400)
            call.assert_not_called()

    def test_multiturn_and_system_prompt(self):
        self.settings(system_prompt="用户设置的提示词")
        upstream = self.upstream()
        with patch.object(api, "open_completion", return_value=upstream) as call:
            response = self.post(messages=[
                {"role": "user", "text": "第一问"}, {"role": "assistant", "text": "第一答"}, self.message
            ])
            content = response.get_data(as_text=True)
        payload, key = call.call_args.args
        self.assertEqual(key, "local-test-key")
        self.assertEqual(payload["messages"][0], {"role": "system", "content": "用户设置的提示词"})
        self.assertEqual(len(payload["messages"]), 4)
        self.assertFalse(payload["thinking"]["type"] == "enabled")
        self.assertIn("答案", content)
        self.assertNotIn("not-answer", content)
        self.assertIn('"type": "done"', content)
        self.assertTrue(upstream.closed)

    def test_images_forwarded_and_pro_rejected(self):
        self.message["images"] = [{"src": "data:image/png;base64,iVBORw0KGgo="}]
        with patch.object(api, "open_completion", return_value=self.upstream()) as call:
            response = self.post()
            response.get_data()
            parts = call.call_args.args[0]["messages"][0]["content"]
            self.assertEqual(parts[1]["type"], "image_url")
        self.assertEqual(self.post(model="deepseek-v4-pro").status_code, 400)

    def test_invalid_image(self):
        for src in ("https://example.com/image.png", "data:image/png;base64,invalid!!", "data:image/png;base64,YQ=="):
            self.message["images"] = [{"src": src}]
            self.assertEqual(self.post().status_code, 400)

    def test_upstream_status_and_network_errors(self):
        for code, expected in ((401, "Key"), (402, "余额不足"), (429, "频繁"), (500, "暂时不可用")):
            error = HTTPError(api.ENDPOINT, code, "error", {}, io.BytesIO(b"secret-upstream-body"))
            with patch.object(api, "open_completion", side_effect=error):
                response = self.post()
                self.assertEqual(response.status_code, 502)
                self.assertIn(expected, response.json["error"])
                self.assertNotIn("secret-upstream-body", response.get_data(as_text=True))
        with patch.object(api, "open_completion", side_effect=OSError()):
            self.assertEqual(self.post().status_code, 502)

    def test_broken_stream_and_generator_close(self):
        stream = io.BytesIO(b'data: {"choices":[{"delta":{"content":"partial"}}]}\n\n')
        events = "".join(api.completion_events(stream))
        self.assertIn("partial", events)
        self.assertIn('"type": "error"', events)
        self.assertTrue(stream.closed)
        stream = self.upstream()
        generator = api.completion_events(stream)
        next(generator)
        generator.close()
        self.assertTrue(stream.closed)

    def test_cross_origin_and_size(self):
        response = self.client.post("/api/eecobot/chat", json={"messages": [self.message]},
                                    headers={"Origin": "https://other.example"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.post(messages=[{"role": "user", "text": "x" * 20001}]).status_code, 400)

    def test_official_endpoint_and_authorization(self):
        with patch.object(api, "build_opener") as opener:
            api.open_completion({"model": "deepseek-flash"}, "local-test-key")
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.full_url, "https://api.deepseek.com/chat/completions")
            self.assertEqual(req.get_header("Authorization"), "Bearer local-test-key")
        self.assertIsNone(api.NoRedirect().redirect_request(None, None, 302, "", {}, "https://example.com"))

    def test_web_switch(self):
        with patch.object(api, "open_completion", return_value=self.upstream()) as call:
            self.post(web_search=True).get_data()
            self.assertEqual([item["type"] for item in call.call_args.args[0]["tools"]],
                             ["deepseek_web_search", "deepseek_read_url"])
        with patch.object(api, "open_completion", return_value=self.upstream()) as call:
            self.post().get_data()
            self.assertNotIn("tools", call.call_args.args[0])
        self.assertEqual(self.post(model="deepseek-v4-pro", web_search=True).status_code, 400)
        self.assertEqual(self.post(web_search="true").status_code, 400)

    def test_web_progress_sources_and_context(self):
        call = {"index": 0, "id": "tool-test", "type": "deepseek_web_search", "kind": "search",
                "action": {"type": "search", "queries": ["physics"]}}
        completed = dict(call, status="completed", sources=[{"url": "https://example.com", "title": "Source"}])
        steps = [{"index": 0, "reasoning_content": "must-never-be-public", "calls": [completed]}]
        annotations = [{"type": "url_citation", "url_citation": {
            "url": "https://example.com", "title": "Source", "start_index": 0, "end_index": 2}}]
        chunks = [
            {"choices": [{"delta": {}, "server_tool_event": {"type": "call_started", "step": 0, "call": call}}]},
            {"choices": [{"delta": {}, "server_tool_event": {"type": "call_completed", "step": 0, "call": {"index": 0, "id": "tool-test", "status": "completed", "sources": completed["sources"]}}}]},
            {"choices": [{"delta": {"content": "回答"}}]},
            {"choices": [{"delta": {"server_tool_calls": steps, "annotations": annotations}, "finish_reason": "stop"}]},
        ]
        stream = io.BytesIO(("".join("data: " + json.dumps(c) + "\n\n" for c in chunks) + "data: [DONE]\n\n").encode())
        events = [json.loads(frame[6:]) for frame in api.completion_events(stream)]
        self.assertEqual([e["phase"] for e in events if e.get("state") == "searching"], ["running", "completed"])
        self.assertEqual([e["sources"][0]["url"] for e in events if e["type"] == "sources"], ["https://example.com"])
        self.assertNotIn("must-never-be-public", json.dumps(events))
        self.assertTrue(stream.closed)

    def test_web_metadata_round_trip(self):
        steps = [{"index": 0, "reasoning_content": "omit", "calls": [{
            "index": 0, "id": "read-1", "type": "deepseek_read_url", "kind": "read_link",
            "action": {"type": "read_link", "url": "https://example.com"}, "status": "completed",
            "page": {"url": "https://example.com", "title": "Example"}, "signature": "opaque-test-signature"}]}]
        messages = [{"role": "assistant", "text": "Earlier answer", "server_tool_calls": steps}, self.message]
        normalized = api.normalize_messages({"messages": messages}, "deepseek-flash")
        metadata = normalized[0]["server_tool_calls"]
        self.assertEqual(metadata[0]["calls"][0]["signature"], "opaque-test-signature")
        self.assertNotIn("reasoning_content", metadata[0])
        self.assertNotIn("server_tool_calls", api.normalize_messages({"messages": messages}, "deepseek-v4-pro")[0])
        with self.assertRaises(ValueError):
            clean_server_calls([{"index": 0, "calls": [{"type": "execute_code"}]}])

    def test_reserved_states_cannot_run(self):
        for state, spec in AGENT_STATES.items():
            if not spec["implemented"]:
                with self.assertRaises(ValueError):
                    status_event(state, "test")

    def test_read_page_is_a_source_without_annotations(self):
        steps = [{"index": 0, "calls": [{
            "index": 0, "id": "read", "type": "deepseek_read_url", "kind": "read_link",
            "action": {"type": "read_link", "url": "https://example.com"},
            "status": "completed", "page": {"url": "https://example.com", "title": "Example Domain"},
            "signature": "opaque"}]}]
        chunk = {"choices": [{"delta": {"content": "Example", "server_tool_calls": steps}, "finish_reason": "stop"}]}
        stream = io.BytesIO(("data: " + json.dumps(chunk) + "\n\ndata: [DONE]\n\n").encode())
        events = [json.loads(frame[6:]) for frame in api.completion_events(stream)]
        sources = [e for e in events if e["type"] == "sources"]
        self.assertEqual(sources[0]["sources"][0]["url"], "https://example.com")
        self.assertEqual(sources[0]["sources"][0]["title"], "Example Domain")

    def test_source_urls_are_filtered(self):
        values = [{"type": "url_citation", "url_citation": {"url": url}} for url in [
            "javascript:alert(1)", "file:///secret", "https://user:password@example.com",
            "https://example.com/page", "https://example.com/page"]]
        self.assertEqual([s["url"] for s in citations(values)], ["https://example.com/page"])


if __name__ == "__main__":
    unittest.main()
