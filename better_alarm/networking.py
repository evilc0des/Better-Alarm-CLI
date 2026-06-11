import json
import socket


def send_command(host: str, port: int, command: dict) -> dict:
    with socket.create_connection((host, port), timeout=5) as sock:
        sock.sendall((json.dumps(command) + "\n").encode())
        response = sock.recv(4096).decode().strip()
        return json.loads(response)
