import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from verilog_agent.config import load_llm_config
from verilog_agent.llm.openai_compat import OpenAICompatBackend


class _Handler(BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        assert body["messages"][0]["role"] == "user"
        payload = {
            "choices": [
                {"message": {"role": "assistant", "content": "module TopModule; endmodule"}}
            ]
        }
        data = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format, *args):  # noqa: A003
        return


def test_openai_compat_client_reads_chat_completion():
    server = HTTPServer(("127.0.0.1", 0), _Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address
        config = load_llm_config(
            "llamacpp",
            base_url=f"http://{host}:{port}/v1",
            model="local-model",
            api_key="local",
        )
        backend = OpenAICompatBackend(config)
        text = backend.complete([{"role": "user", "content": "hi"}])
        assert "TopModule" in text
    finally:
        server.shutdown()
        server.server_close()
