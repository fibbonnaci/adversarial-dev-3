import http.server
import threading
from contextlib import contextmanager
from functools import partial
from collections.abc import Generator


@contextmanager
def serve_directory(directory: str, port: int = 8765) -> Generator[str, None, None]:
    """Serve a directory over HTTP in a background thread. Yields the base URL."""
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=directory)
    handler.log_message = lambda *args, **kwargs: None  # silence logs

    server = http.server.HTTPServer(("127.0.0.1", port), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{port}"
    finally:
        server.shutdown()
