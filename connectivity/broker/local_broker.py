"""Development MQTT broker without authentication; never use this configuration in production.

It listens on loopback only. Set MQTT_LAN_BIND to the PC's LAN address so a real board can reach it.
"""
import asyncio
import os
from amqtt.broker import Broker

_HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>MQTT Broker Dashboard</title>
  <style>
    :root {
      --bg: #0f172a;
      --card-bg: #1e293b;
      --border: #334155;
      --text: #f8fafc;
      --text-muted: #94a3b8;
      --accent: #38bdf8;
      --success: #10b981;
    }
    body {
      font-family: system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
      background-color: var(--bg);
      color: var(--text);
      display: flex;
      justify-content: center;
      align-items: center;
      min-height: 100vh;
      margin: 0;
      padding: 20px;
      box-sizing: border-box;
    }
    .card {
      background: var(--card-bg);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 32px;
      max-width: 520px;
      width: 100%;
      box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
    }
    .header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-bottom: 20px;
    }
    .badge {
      background: rgba(16, 185, 129, 0.2);
      color: var(--success);
      border: 1px solid rgba(16, 185, 129, 0.4);
      padding: 4px 12px;
      border-radius: 9999px;
      font-size: 13px;
      font-weight: 600;
    }
    h1 {
      margin: 0;
      font-size: 22px;
    }
    p {
      color: var(--text-muted);
      font-size: 14px;
      line-height: 1.5;
      margin: 0 0 24px 0;
    }
    .service-list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .service-item {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 12px 16px;
      background: #0f172a;
      border: 1px solid var(--border);
      border-radius: 8px;
      text-decoration: none;
      color: var(--text);
      transition: all 0.2s ease;
    }
    .service-item:hover {
      border-color: var(--accent);
      transform: translateY(-1px);
    }
    .service-name {
      font-weight: 600;
      font-size: 14px;
    }
    .service-url {
      color: var(--accent);
      font-size: 13px;
      font-family: monospace;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="header">
      <h1>MQTT Broker</h1>
      <span class="badge">&#9679; ONLINE</span>
    </div>
    <p>Local loopback MQTT broker is running on port <code>1883</code>. You can access the other project services below:</p>
    <div class="service-list">
      <a class="service-item" href="http://localhost:5173" target="_blank">
        <span class="service-name">Frontend (UI)</span>
        <span class="service-url">http://localhost:5173 &rarr;</span>
      </a>
      <a class="service-item" href="http://127.0.0.1:8000/docs" target="_blank">
        <span class="service-name">Backend API (Swagger Docs)</span>
        <span class="service-url">http://127.0.0.1:8000/docs &rarr;</span>
      </a>
      <a class="service-item" href="http://127.0.0.1:8025" target="_blank">
        <span class="service-name">Mailpit (Email Web UI)</span>
        <span class="service-url">http://127.0.0.1:8025 &rarr;</span>
      </a>
    </div>
  </div>
</body>
</html>
""".encode("utf-8")


class HttpAwareBroker(Broker):
    async def stream_connected(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        listener_name: str,
    ) -> None:
        try:
            data = await asyncio.wait_for(reader.read(4), timeout=2.0)
        except Exception:
            writer.close()
            return

        if data in (b"GET ", b"POST", b"HEAD", b"OPTI"):
            try:
                buf = data
                while b"\r\n\r\n" not in buf and len(buf) < 4096:
                    chunk = await asyncio.wait_for(reader.read(1024), timeout=1.0)
                    if not chunk:
                        break
                    buf += chunk

                header = (
                    b"HTTP/1.1 200 OK\r\n"
                    b"Content-Type: text/html; charset=utf-8\r\n"
                    + f"Content-Length: {len(_HTML_PAGE)}\r\n".encode("ascii")
                    + b"Connection: close\r\n\r\n"
                )
                writer.write(header + _HTML_PAGE)
                await writer.drain()
            except Exception:
                pass
            finally:
                writer.close()
                await writer.wait_closed()
            return

        reader._buffer[:0] = data
        await super().stream_connected(reader, writer, listener_name=listener_name)


async def main():
    listeners = {"default": {"type": "tcp", "bind": "127.0.0.1:1883"}}
    lan = os.environ.get("MQTT_LAN_BIND")
    if lan:
        listeners["lan"] = {"type": "tcp", "bind": f"{lan}:1883"}
    broker = HttpAwareBroker(
        {
            "listeners": listeners,
            "plugins": {
                "amqtt.plugins.authentication.AnonymousAuthPlugin": {
                    "allow_anonymous": True
                }
            },
        }
    )
    await broker.start()
    addresses = ", ".join(listener["bind"] for listener in listeners.values())
    print(f"Local MQTT broker listening on {addresses} (HTTP & MQTT). Press Ctrl+C to stop.", flush=True)
    try:
        await asyncio.Event().wait()
    finally:
        await broker.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
