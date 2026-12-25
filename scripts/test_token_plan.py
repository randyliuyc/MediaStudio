"""双通道离线回归。只使用临时配置和模拟响应。"""
from contextlib import redirect_stdout, redirect_stderr
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import wave

import longsanshu as ordinary

sys.path.insert(0, str(ordinary.ROOT / ".agents/skills/mediastudio-token-plan/scripts"))
import interactive as plan

PLAN = "sk-sp-fictional-plan-credential"
NORMAL = "sk-ordinary-mock-secret"
LINK = "https://demo.oss-cn-beijing.aliyuncs.com/test?signature=fake-signature"
SPEECH = ["speech", "龙辉焱杏", "清晨。", "PLAN"]


def reply(data, status=200):
    res = MagicMock(status=status, length=0)
    res.__enter__.return_value = res
    res.read.return_value = data if isinstance(data, bytes) else json.dumps(data).encode()
    return res


class Isolation(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.env = self.root / ".env"
        self.env.write_text(f"TOKEN_PLAN_API_KEY={PLAN}\nDASHSCOPE_API_KEY={NORMAL}\n"
                            "DASHSCOPE_WORKSPACE_ID=ws-test\n")
        self.env.chmod(0o600)
        for module in (ordinary, plan):
            self.enterContext(patch.object(module, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, {"TOKEN_PLAN_API_KEY": NORMAL,
                                                 "DASHSCOPE_API_KEY": PLAN}, clear=True))
        self.enterContext(patch.object(Path, "cwd", return_value=self.root))
        self.enterContext(patch("socket.getaddrinfo", side_effect=AssertionError("DNS blocked")))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("network blocked")))
        self.https = self.enterContext(patch.object(plan.http.client, "HTTPSConnection"))
        self.conn = self.https.return_value
        self.paid = self.enterContext(patch.object(ordinary, "fetch"))

    def tearDown(self):
        self.paid.assert_not_called()

    def attempt(self, answers=SPEECH, ok=False, tty=True):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log), patch.object(log, "isatty", return_value=tty), \
                patch("sys.stdin.isatty", return_value=tty), patch("builtins.input", side_effect=answers):
            self.assertEqual(plan.main(), 0 if ok else 1)
        for secret in (PLAN, NORMAL, "ws-test", "fake-signature"):
            self.assertNotIn(secret, log.getvalue())
        if not ok:
            self.assertFalse(list(self.root.glob("build/*/*")))
        return log.getvalue()

    def test_local_only_and_missing(self):
        self.assertEqual(plan.credential(), PLAN)
        self.assertEqual(ordinary.credentials(), (NORMAL, "ws-test"))
        self.env.unlink()
        self.attempt()
        with self.assertRaises(plan.Error):
            ordinary.credentials()
        self.https.assert_not_called()

    def test_independent_config(self):
        self.env.write_text(f"TOKEN_PLAN_API_KEY={PLAN}\n")
        self.assertEqual(plan.credential(), PLAN)
        with self.assertRaises(plan.Error):
            ordinary.credentials()

    def test_key_swap_and_reserved_domain(self):
        for key, space in [(PLAN, "ws-test"), (NORMAL, "ToKeN-PlAn"), ("invalid", "ws-test")]:
            self.env.write_text(f"DASHSCOPE_API_KEY={key}\nDASHSCOPE_WORKSPACE_ID={space}\n"
                                f"TOKEN_PLAN_API_KEY={NORMAL}\n")
            self.attempt()
            with self.assertRaises(plan.Error):
                ordinary.credentials()
        self.https.assert_not_called()

    def test_invalid_file(self):
        self.env.chmod(0o644)
        self.attempt()
        self.env.chmod(0o600)
        self.env.write_text(self.env.read_text() * 2)
        self.attempt()
        self.env.rename(self.root / "real")
        self.env.symlink_to(self.root / "real")
        self.attempt()
        self.https.assert_not_called()

    def test_no_unattended_or_cancelled_request(self):
        self.attempt(tty=False)
        self.attempt(SPEECH[:-1] + [""], ok=True)
        self.https.assert_not_called()

    def test_no_model_or_voice_override(self):
        for voice in ("longsanshu_v3.1", "龙三叔", "unknown"):
            self.attempt(["speech", voice, "你好", "PLAN"])
        self.attempt(["batch", "你好", "PLAN"])
        for field, value in (("model", plan.SPEECH), ("voice", "longanlingxin")):
            data = {"model": "qwen-audio-3.1-tts-flash", "input": {"voice": "longsanshu_v3.1"}}
            (data if field == "model" else data["input"])[field] = value
            with self.assertRaises(plan.Error):
                ordinary.synthesize(data)
        self.https.assert_not_called()

    def test_prompt_guard(self):
        for bad in ("", LINK, NORMAL, PLAN, "字" * 161):
            self.attempt(["speech", "龙安灵心", bad, "PLAN"])
        self.https.assert_not_called()

    def post(self, path, model):
        self.assertEqual(self.https.call_args_list[0].args, ("token-plan.cn-beijing.maas.aliyuncs.com",))
        method, route, body, headers = self.conn.request.call_args_list[0].args
        self.assertEqual((method, route), ("POST", path))
        self.assertEqual(headers["Authorization"], "Bearer " + PLAN)
        self.assertNotIn(NORMAL.encode(), body)
        self.assertNotIn(b"ws-test", body)
        self.assertEqual(json.loads(body)["model"], model)
        return json.loads(body)

    def test_single_speech(self):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setparams((1, 2, 24000, 0, "NONE", "NONE"))
            out.writeframes(bytes(4800))
        self.conn.getresponse.side_effect = [
            reply({"output": {"audio": {"url": LINK}}, "usage": {"characters": 5}}),
            reply(buf.getvalue())]
        self.assertIn("0.10 秒", self.attempt(ok=True))
        data = self.post("/api/v1/services/audio/tts/SpeechSynthesizer", "qwen-audio-3.0-tts-plus")
        self.assertEqual(data["input"]["voice"], "qwen-audio-3.0-tts-plus-longhuiyanxing")
        self.assertEqual(self.conn.request.call_count, 2)
        self.assertEqual(self.conn.request.call_args.args, ("GET", "/test?signature=fake-signature", None, {}))
        self.assertEqual(next(self.root.glob("build/*/*.wav")).read_bytes(), buf.getvalue())

    def test_text(self):
        self.conn.getresponse.return_value = reply({"choices": [
            {"finish_reason": "stop", "message": {"content": "分镜一"}}]})
        self.attempt(["text", "写分镜", "PLAN"], ok=True)
        self.post("/compatible-mode/v1/chat/completions", "qwen3.8-flash")
        self.conn.request.assert_called_once()
        self.assertEqual(next(self.root.glob("build/*/*.txt")).read_text(), "分镜一")

    def test_image(self):
        self.conn.getresponse.side_effect = [
            reply({"output": {"choices": [{"message": {"content": [{"image": LINK}]}}]}}),
            reply(b"\xff\xd8\xfftest\xff\xd9")]
        self.attempt(["image", "瓷瓶", "PLAN"], ok=True)
        data = self.post("/api/v1/services/aigc/multimodal-generation/generation", "qwen-image-3.0-pro")
        self.assertEqual(data["parameters"]["n"], 1)
        self.assertEqual(self.conn.request.call_count, 2)
        self.assertEqual(self.conn.request.call_args.args[-1], {})

    def test_http_errors_no_redirect_or_retry(self):
        for status in (301, 307, 401, 402, 403, 429, 503):
            self.conn.reset_mock()
            self.conn.getresponse.return_value = reply(PLAN, status)
            self.assertIn(str(status), self.attempt())
            self.conn.request.assert_called_once()

    def test_download_errors(self):
        for url in ("file:///tmp/a", "https://outside.invalid", LINK.replace(".com/", ".com.evil/"),
                    LINK.replace("demo.", "user@demo.")):
            self.conn.reset_mock()
            self.conn.getresponse.return_value = reply({"output": {"audio": {"url": url}}})
            self.attempt()
            self.conn.request.assert_called_once()
        for data in (reply(b"broken"), reply(b"", 302)):
            self.conn.reset_mock()
            self.conn.getresponse.side_effect = [reply({"output": {"audio": {"url": LINK}}}), data]
            self.attempt()
            self.assertEqual(self.conn.request.call_count, 2)
            self.assertEqual(self.conn.request.call_args.args[0], "GET")

    def test_invalid_response_and_timeout(self):
        for result in (reply(b"invalid"), reply({"error": PLAN}), reply({"code": "QuotaExceeded"}),
                       reply({}), TimeoutError(LINK), reply(b"x" * (4 * plan.MIB + 1))):
            self.conn.reset_mock()
            self.conn.getresponse.side_effect = [result]
            self.attempt()
            self.conn.request.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
