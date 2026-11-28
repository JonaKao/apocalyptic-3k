"""Minimal client for the RPFM Server (JSON-RPC 2.0 over WebSocket), stdlib only.

RPFM 5.x removed rpfm_cli; its server (tools/rpfm/bin/rpfm_server.exe) is the
scriptable interface. Docs: tools/rpfm/docs/ (copied from the RPFM repo, docs/server).

Usage:
    with Rpfm() as r:
        r.job("session.set_game", game="three_kingdoms")
        print(r.call("session.status"))
"""
import base64
import json
import os
import pathlib
import socket
import struct
import subprocess
import time
import urllib.request

HOST, PORT = "127.0.0.1", 45127
ROOT = pathlib.Path(__file__).resolve().parent.parent
SERVER_EXE = ROOT / "tools" / "rpfm" / "bin" / "rpfm_server.exe"
GAME_KEY = "three_kingdoms"
GAME_DIR = pathlib.Path(os.environ.get(
    "APOC3K_GAME_DIR",
    r"C:\Program Files (x86)\Steam\steamapps\common\Total War THREE KINGDOMS"))


class RpfmError(RuntimeError):
    def __init__(self, error):
        super().__init__(f"{error.get('message')} ({error.get('data', {}).get('kind')})")
        self.error = error


def server_running():
    try:
        with urllib.request.urlopen(f"http://{HOST}:{PORT}/version", timeout=2) as r:
            return json.loads(r.read().decode())
    except Exception:
        return None


def ensure_server(timeout=60):
    if server_running():
        return
    if not SERVER_EXE.exists():
        raise SystemExit(f"RPFM server missing: {SERVER_EXE} (see F1 in features.json)")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    subprocess.Popen([str(SERVER_EXE)], cwd=str(SERVER_EXE.parent),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=flags)
    end = time.time() + timeout
    while time.time() < end:
        if server_running():
            return
        time.sleep(0.5)
    raise SystemExit("RPFM server did not start within %ss" % timeout)


class Rpfm:
    def __init__(self, timeout=600):
        self.timeout = timeout
        self.sock = None
        self.next_id = 1
        self.session_id = None
        self.buf = b""

    # --- WebSocket plumbing -------------------------------------------------
    def __enter__(self):
        # The server exits shortly after its last session disconnects; a client that
        # connects in that window gets reset. Retry, restarting the server if needed.
        last = None
        for attempt in range(8):
            try:
                return self._connect()
            except (OSError, RpfmError) as e:
                last = e
                try:
                    self.sock.close()
                except Exception:
                    pass
                self.buf, self.session_id = b"", None
                time.sleep(1.0 + attempt)
        raise RpfmError({"message": f"could not connect to the RPFM server: {last}"})

    def _connect(self):
        ensure_server()
        self.sock = socket.create_connection((HOST, PORT), timeout=self.timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (f"GET /ws HTTP/1.1\r\nHost: {HOST}:{PORT}\r\nUpgrade: websocket\r\n"
               f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
               f"Sec-WebSocket-Version: 13\r\n\r\n")
        self.sock.sendall(req.encode())
        while b"\r\n\r\n" not in self.buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RpfmError({"message": "handshake failed"})
            self.buf += chunk
        head, self.buf = self.buf.split(b"\r\n\r\n", 1)
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise RpfmError({"message": "handshake refused: " + head.decode(errors="replace")})
        while self.session_id is None:
            msg = self._recv_msg()
            if msg.get("method") == "session.connected":
                self.session_id = msg["params"]["session_id"]
        return self

    def __exit__(self, *exc):
        # Deliberately no session.disconnect: the server exits when its last session is
        # disconnected, which races with the next tool connecting (build.py followed by
        # build_check.py). Without it the session expires after 5 minutes and the server
        # stays up between back-to-back commands. Packs are always closed by the callers.
        try:
            self.sock.close()
        except Exception:
            pass

    def _read(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(max(65536, n - len(self.buf)))
            if not chunk:
                raise RpfmError({"message": "connection closed"})
            self.buf += chunk
        data, self.buf = self.buf[:n], self.buf[n:]
        return data

    def _send_frame(self, opcode, payload):
        header = bytes([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header += bytes([0x80 | n])
        elif n < 65536:
            header += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            header += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self.sock.sendall(header + mask + masked)

    def _recv_msg(self):
        parts = []
        while True:
            b1, b2 = self._read(2)
            fin, opcode, n = b1 & 0x80, b1 & 0x0F, b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._read(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._read(8))[0]
            mask = self._read(4) if b2 & 0x80 else None
            payload = self._read(n)
            if mask:
                payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
            if opcode == 0x9:  # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0x8:
                raise RpfmError({"message": "server closed the connection"})
            if opcode in (0x1, 0x0, 0x2):
                parts.append(payload)
                if fin:
                    return json.loads(b"".join(parts).decode("utf-8"))

    # --- JSON-RPC -------------------------------------------------------------
    def call(self, method, **params):
        rid = self.next_id
        self.next_id += 1
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params:
            msg["params"] = params
        self._send_frame(0x1, json.dumps(msg).encode("utf-8"))
        while True:
            resp = self._recv_msg()
            if resp.get("id") == rid:
                if "error" in resp:
                    raise RpfmError(resp["error"])
                return resp.get("result")

    def job(self, method, **params):
        job = self.call(method, **params)["job"]
        while True:
            st = self.call("job.wait", job=job, timeout_secs=60)
            if st["state"] == "finished":
                return st.get("result")
            if st["state"] == "failed":
                raise RpfmError(st.get("error", {}))
            if st["state"] == "cancelled":
                raise RpfmError({"message": f"job {job} cancelled"})


if __name__ == "__main__":
    import sys
    with Rpfm() as r:
        print(json.dumps(r.call(sys.argv[1] if len(sys.argv) > 1 else "session.status"), indent=1)[:4000])
