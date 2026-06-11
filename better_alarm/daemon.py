import json
import os
import socket
from pathlib import Path


def run(data_dir: Path):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.bind(("127.0.0.1", 0))
    server.listen(1)
    port = server.getsockname()[1]

    data_dir.mkdir(parents=True, exist_ok=True)
    daemon_file = data_dir / "daemon.json"
    daemon_file.write_text(json.dumps({"pid": os.getpid(), "port": port}))

    running = True
    while running:
        conn, _ = server.accept()
        with conn:
            data = conn.recv(4096)
            if not data:
                continue
            command = json.loads(data.decode().strip())
            if command.get("command") == "stop":
                running = False
                conn.sendall(b'{"status":"ok"}\n')
            elif command.get("command") == "list":
                conn.sendall(b'{"alarms":[]}\n')
            else:
                conn.sendall(b'{"status":"ok"}\n')

    server.close()
    daemon_file.unlink(missing_ok=True)
