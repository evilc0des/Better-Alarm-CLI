import json
import socket


def send_command(host: str, port: int, command: dict) -> dict:
    with socket.create_connection((host, port), timeout=5) as sock:
        sock.sendall((json.dumps(command) + "\n").encode())
        response = b""
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response += chunk
            if b"\n" in chunk:
                break
        if not response:
            raise ConnectionError("Empty response from daemon")
        return json.loads(response.decode().strip())
