"""标准库离线测试，隔离进程凭据，禁止真实网络。"""
from contextlib import redirect_stdout, redirect_stderr
import base64
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
import wave

import longsanshu as tts


class Offline(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        for name in ("config", "voices"):
            (self.root / name).symlink_to(tts.ROOT / name)
        self.enterContext(patch.object(tts, "ROOT", self.root))
        self.enterContext(patch.dict(os.environ, {}, clear=True))
        self.enterContext(patch("socket.getaddrinfo", side_effect=AssertionError("DNS blocked")))
        self.enterContext(patch("socket.socket.connect", side_effect=AssertionError("network blocked")))
        self.fetch = self.enterContext(patch.object(tts, "fetch"))
        self.env = self.root / ".env"
        self.env.write_text("DASHSCOPE_API_KEY=sk-ordinary-mock-secret\nDASHSCOPE_WORKSPACE_ID=ws-demo\n")
        self.env.chmod(0o600)
        self.link = "https://audio.oss-cn-beijing.aliyuncs.com/sample.wav?signature=private-token"
        self.response = {"request_id": "demo", "output": {"finish_reason": "stop",
                         "audio": {"data": "", "url": self.link}}, "usage": {"total_tokens": 50}}

    def cli(self, code=1, args=("--send",)):
        log = io.StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            self.assertEqual(tts.main(args), code)
        self.assertNotIn("sk-ordinary-mock-secret", log.getvalue())
        self.assertNotIn("private-token", log.getvalue())
        if code:
            self.assertFalse((self.root / "build").exists())
        return log.getvalue()

    def test_preview_even_with_key(self):
        with patch.object(tts, "credentials") as credentials:
            self.cli(0, [])
            credentials.assert_not_called()
        self.fetch.assert_not_called()

    def test_missing_key(self):
        self.env.unlink()
        self.assertIn("DASHSCOPE_API_KEY", self.cli())
        self.fetch.assert_not_called()

    def test_bad_workspace_and_permissions(self):
        self.env.write_text(self.env.read_text().replace("ws-demo", "ws.example.com/"))
        self.assertIn("空间", self.cli())
        self.env.chmod(0o644)
        self.assertIn("600", self.cli())
        self.fetch.assert_not_called()

    def wav(self):
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", "NONE"))
            w.writeframes(bytes(48000))
        return buf.getvalue()

    def test_request_and_wav(self):
        self.fetch.side_effect = [json.dumps(self.response).encode(), self.wav()]
        self.cli(0)
        post, get = [call.args[0] for call in self.fetch.call_args_list]
        self.assertEqual(post.get_method(), "POST")
        self.assertEqual(post.full_url, "https://ws-demo.cn-beijing.maas.aliyuncs.com/api/v1/services/audio/tts/SpeechSynthesizer")
        self.assertEqual(post.get_header("Authorization"), "Bearer sk-ordinary-mock-secret")
        self.assertEqual(post.get_header("Content-type"), "application/json")
        data = json.loads(post.data)
        self.assertEqual(data["model"], "qwen-audio-3.1-tts-flash")
        fields = data["input"]
        self.assertEqual(fields["voice"], "longsanshu_v3.1")
        self.assertEqual((fields["format"], fields["sample_rate"]), ("wav", 24000))
        self.assertIn("人文纪录片", fields["instruction"])
        self.assertTrue(fields["text"].startswith("这条鱼是画上去的。"))
        self.assertEqual(get.get_method(), "GET")
        self.assertEqual(get.full_url, self.link)
        self.assertIsNone(get.get_header("Authorization"))
        self.assertEqual(next(self.root.glob("build/*/*.wav")).read_bytes(), self.wav())

    def test_streaming_header_preserves_aigc_and_audio(self):
        original = self.wav()
        marker = b"AIGC" + (328).to_bytes(4, "little") + bytes(328)
        expected = bytearray(original[:36] + marker + original[36:])
        expected[4:8] = (len(expected) - 8).to_bytes(4, "little")
        stream = bytearray(expected)
        stream[4:8] = (0x7FFFFFBF).to_bytes(4, "little")
        stream[376:380] = (0x7FFFFE4B).to_bytes(4, "little")
        self.assertEqual(tts.check_wav(bytes(stream)), (bytes(expected), 1.0))
        with self.assertRaises(tts.Error):
            tts.check_wav(bytes(expected[:-4]))

    def test_sse_audio_from_one_response(self):
        wav = self.wav()
        events = [{"output": {"type": "sentence-synthesis",
                              "audio": {"data": base64.b64encode(chunk).decode()}}}
                  for chunk in (wav[:353], wav[353:])]
        events.append(self.response)
        self.fetch.return_value = "".join("event:result\r\ndata:" + json.dumps(e) + "\r\n\r\n" for e in events).encode()
        self.cli(0)
        self.fetch.assert_called_once()
        self.assertEqual(self.fetch.call_args.args[0].get_header("X-dashscope-sse"), "enable")
        self.assertEqual(next(self.root.glob("build/*/*.wav")).read_bytes(), wav)

    def test_recovery_only_get_https_no_credentials(self):
        self.fetch.return_value = self.wav()
        with patch.object(tts.getpass, "getpass", return_value=self.link.replace("https:", "http:")), \
             patch.object(tts, "credentials") as credentials:
            self.cli(0, ["--recover"])
            credentials.assert_not_called()
        self.fetch.assert_called_once()
        req = self.fetch.call_args.args[0]
        self.assertEqual(req.get_method(), "GET")
        self.assertEqual(req.full_url, self.link)
        self.assertIsNone(req.get_header("Authorization"))

    def test_incomplete_stream_no_retry(self):
        self.fetch.return_value = b'data:{"output":{"type":"sentence-synthesis","audio":{"data":"AA=="}}}\n'
        self.assertIn("未收到完成事件", self.cli())
        self.fetch.assert_called_once()

    def test_bad_audio(self):
        self.fetch.side_effect = [json.dumps(self.response).encode(), b"not-wav"]
        self.cli()

    def test_invalid_url(self):
        for url in ("http://audio.aliyuncs.com", "https://foo.aliyuncs.com.invalid", "file:///tmp/test"):
            self.response["output"]["audio"]["url"] = url
            self.fetch.return_value = json.dumps(self.response).encode()
            self.assertIn("拒绝下载", self.cli())
        self.assertEqual(self.fetch.call_count, 3)

    def test_service_error_and_malformed_reply(self):
        for reply in (b'{"code":"Denied","message":"sk-ordinary-mock-secret"}', b'{"output":{}}', b"invalid"):
            self.fetch.return_value = reply
            self.cli()
        self.assertEqual(self.fetch.call_count, 3)

    def test_no_retry_or_sensitive_errors(self):
        self.fetch.side_effect = HTTPError(self.link, 401, "sk-ordinary-mock-secret", {}, None)
        self.assertIn("401", self.cli())
        self.fetch.side_effect = TimeoutError("sk-ordinary-mock-secret")
        self.assertIn("超时", self.cli())
        self.assertEqual(self.fetch.call_count, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
