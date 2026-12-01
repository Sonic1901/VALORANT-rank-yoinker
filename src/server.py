import functools
import json
import logging
import os
import socket
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from websocket_server import WebsocketServer

from src.constants import version

logging.getLogger('websocket_server.websocket_server').disabled = True

# websocket.enableTrace(True)


class _QuietStaticHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        return


def _candidate_docs_dirs():
    """Return likely bundled docs directories for source and frozen builds."""
    roots = []

    # cx_Freeze places vry.exe beside the bundled docs/ directory.  Prefer that
    # location explicitly instead of relying on a module __file__ path, which can
    # point inside the frozen lib/ tree.
    if getattr(sys, "frozen", False):
        executable = getattr(sys, "executable", "")
        if executable:
            roots.append(Path(executable).resolve().parent)

    project_root = Path(__file__).resolve().parents[1]
    roots.append(project_root)

    # Be tolerant of frozen module paths that resolve PROJECT_ROOT to <app>/lib.
    # Source launches may use the repository root as the current directory.
    roots.append(Path.cwd().resolve())

    seen = set()
    for root in roots:
        docs_dir = (root / "docs").resolve()
        key = os.path.normcase(str(docs_dir))
        if key in seen:
            continue
        seen.add(key)
        yield docs_dir


def _resolve_docs_dir():
    """Find a docs directory that actually contains the tracker entrypoint."""
    for docs_dir in _candidate_docs_dirs():
        if (docs_dir / "matchLoadouts.html").is_file():
            return docs_dir
    return None


DEFAULT_PORT = 1100
# How many ports after the configured one to try before letting Windows pick.
PORT_FALLBACK_SPAN = 20


class _ExclusiveWebsocketServer(WebsocketServer):
    """WebsocketServer that refuses to share its port.

    The stock server sets SO_REUSEADDR, which on Windows lets a bind succeed
    on a port another program is already using. Claim the port exclusively
    instead, so a busy port fails the bind and the next candidate is tried.
    """

    allow_reuse_address = False

    def server_bind(self):
        exclusive = getattr(socket, "SO_EXCLUSIVEADDRUSE", None)
        if exclusive is not None:
            self.socket.setsockopt(socket.SOL_SOCKET, exclusive, 1)
        super().server_bind()


def _candidate_ports(configured_port):
    """Configured port first, then the next few, then 0 (any free port)."""
    try:
        start = int(configured_port)
    except (TypeError, ValueError):
        start = DEFAULT_PORT
    if not 1 <= start <= 65535:
        start = DEFAULT_PORT
    ports = [p for p in range(start, start + PORT_FALLBACK_SPAN + 1) if p <= 65535]
    ports.append(0)
    return ports


class Server:
    def __init__(self, log, Error):
        self.Error = Error
        self.log = log
        self.lastMessages = {}
        self.server = None
        self.port = None
        self.docs_server = None
        self.docs_port = None

    def _read_configured_port(self):
        try:
            with open(os.path.join(os.getenv("APPDATA"), "vry", "config.json"), "r") as conf:
                return json.load(conf).get("port", DEFAULT_PORT)
        except Exception as exc:
            self.log(f"could not read port from config.json ({exc}); using {DEFAULT_PORT}")
            return DEFAULT_PORT

    def _bind_websocket_server(self, configured_port):
        """Bind the first usable port, or return None if none can be opened.

        On some PCs Windows reserves port ranges for Hyper-V/WSL/Docker, or
        hands low ports to other apps' outgoing connections, so the configured
        port can be unavailable through no fault of vRY's.
        """
        for candidate in _candidate_ports(configured_port):
            try:
                server = _ExclusiveWebsocketServer(host="0.0.0.0", port=candidate)
            except OSError as exc:
                self.log(f"websocket port {candidate or 'auto'} unavailable: {exc}")
                continue
            if server.port != configured_port:
                self.log(
                    f"configured port {configured_port} unavailable; "
                    f"using port {server.port} instead"
                )
            return server
        return None

    def start_server(self):
        configured_port = self._read_configured_port()
        server = self._bind_websocket_server(configured_port)
        if server is None:
            self.Error.PortError(configured_port)
            return

        self.server = server
        self.port = server.port
        # The GUI and the launcher read this to find the backend.
        os.environ["VRY_WS_PORT"] = str(self.port)
        self.server.set_fn_new_client(self.handle_new_client)
        self.server.run_forever(threaded=True)
        self.log(f"websocket server listening on port {self.port}")
        port = self.port

        # The tracker HTTP server is optional.  A problem locating/serving the
        # static UI must not make the working websocket server look like a port
        # or firewall failure.
        try:
            self.start_docs_server(port)
        except Exception as exc:
            self.docs_server = None
            self.docs_port = None
            fallback = self.get_match_loadouts_url(port)
            os.environ["VRY_TRACKER_URL"] = fallback
            self.log(f"tracker UI local server failed ({exc}); using {fallback}")

    def start_docs_server(self, websocket_port):
        """Serve the bundled tracker UI over localhost so terminal links use HTTP."""
        docs_dir = _resolve_docs_dir()
        if docs_dir is None:
            self.docs_server = None
            self.docs_port = None
            fallback = self.get_match_loadouts_url(websocket_port)
            os.environ["VRY_TRACKER_URL"] = fallback
            self.log(f"tracker UI files were not found; using {fallback}")
            return

        handler = functools.partial(_QuietStaticHandler, directory=str(docs_dir))

        preferred_port = websocket_port + 1 if int(websocket_port) < 65535 else 0
        try:
            self.docs_server = ThreadingHTTPServer(
                ("127.0.0.1", preferred_port), handler
            )
        except OSError:
            # Avoid failing vRY just because the adjacent port is already occupied.
            self.docs_server = ThreadingHTTPServer(("127.0.0.1", 0), handler)

        self.docs_port = self.docs_server.server_address[1]
        threading.Thread(
            target=self.docs_server.serve_forever,
            name="vry-docs-server",
            daemon=True,
        ).start()

        browser_url = self.get_match_loadouts_url(websocket_port)
        os.environ["VRY_TRACKER_URL"] = browser_url
        self.log(f"tracker UI serving {docs_dir} at {browser_url}")

    def get_match_loadouts_url(self, websocket_port):
        if self.docs_port is not None:
            return (
                f"http://127.0.0.1:{self.docs_port}/matchLoadouts.html"
                f"?port={int(websocket_port)}"
            )

        # Keep a browser-openable fallback if the local docs server was not started.
        return "https://vry.netlify.app/matchLoadouts"

    def handle_new_client(self, client, server):
        self.send_payload("version",{
            "core": version
        })
        for key in self.lastMessages:
            if key not in ["chat","version"]:
                self.send_message(self.lastMessages[key])

    def send_message(self, message):
        if self.server is None:
            return
        self.server.send_message_to_all(message)

    def send_payload(self, type, payload):
        payload["type"] = type
        msg_str = json.dumps(payload)
        self.lastMessages[type] = msg_str
        # Without a websocket server there is no one to send to; keep running
        # so the terminal output still works instead of crashing mid-match.
        if self.server is None:
            return
        self.server.send_message_to_all(msg_str)
