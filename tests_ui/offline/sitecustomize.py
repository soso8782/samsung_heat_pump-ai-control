"""Only on the synthetic test PYTHONPATH. Deny DNS and sockets outside loopback."""
import sys


def local_only(event, args):
    if event == "socket.connect":
        dest = args[1]
        host = dest[0] if isinstance(dest, tuple) else None
    elif event == "socket.getaddrinfo":
        host = args[0]
    else:
        return
    if host not in (None, "127.0.0.1", "::1", "localhost"):
        raise PermissionError("External network is disabled in this test")


sys.addaudithook(local_only)
