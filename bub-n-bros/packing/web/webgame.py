"""The game server, running inside a web page (in Pyodide, a Python for
WebAssembly), for the browser build of the Rust client.

A page cannot open network sockets, so this replaces the server's sockets
with in-memory queues, without changing the server itself: it starts
bubbob/bb.py's BubBobGame with the module functions that open sockets
(gamesrv.opentcpsocket ...) and gamesrv.select swapped for versions that
work on queues.  The page drives it:

    import webgame
    webgame.start("levels/Levels.bin", lives=5, extralife=50000)
    conn = webgame.connect()          # a new client connection, returns its id
    webgame.feed(conn, data)          # bytes from the client
    delay = webgame.step()            # run the server; seconds until next step
    data = webgame.take(conn)         # bytes for the client
    webgame.close(conn)

It is ordinary Python, so it can also be tried with a normal Python and a
normal client: python3 packing/web/webgame_tcp_test.py (see there).
"""

import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))


class QueueSocket:
    """One client connection: what the client sent (inbuf) and what the
    server sends back (outbuf)."""

    def __init__(self, ident):
        self.ident = ident
        self.inbuf = bytearray()
        self.outbuf = bytearray()
        self.closed = False
        self.peer_closed = False

    # the parts of the socket interface that the server uses
    def setblocking(self, flag):
        pass

    def settimeout(self, value):
        pass

    def setsockopt(self, *args):
        pass

    def fileno(self):
        return 1000 + self.ident

    def getpeername(self):
        return ("browser", self.ident)

    def getsockname(self):
        return ("browser", 8000)

    def recv(self, size):
        if not self.inbuf:
            if self.peer_closed:
                return b""
            raise BlockingIOError("no data")
        data = bytes(self.inbuf[:size])
        del self.inbuf[:size]
        return data

    def send(self, data):
        if self.closed or self.peer_closed:
            raise ConnectionResetError("connection closed")
        self.outbuf += data
        return len(data)

    def sendall(self, data):
        self.send(data)

    def close(self):
        self.closed = True

    def readable(self):
        return bool(self.inbuf) or self.peer_closed


class QueueListener:
    """The server's listening socket: new connections wait in a list."""

    def __init__(self):
        self.pending = []

    def accept(self):
        conn = self.pending.pop(0)
        return conn, conn.getpeername()

    def getsockname(self):
        return ("browser", 8000)

    def fileno(self):
        return 999

    def readable(self):
        return bool(self.pending)

    def close(self):
        pass


class NullSocket:
    """Stands for the broadcast and LAN discovery sockets, which do nothing
    here (the server only prints their port numbers)."""

    def sendto(self, data, address):
        return len(data)

    def setsockopt(self, *args):
        pass

    def readable(self):
        return False

    def close(self):
        pass


gamesrv = None
listener = None
connections = {}
_next_ident = [1]


def _select(iwtd, owtd, ewtd, timeout=None):
    """select() on queues: never waits, the page calls step() again."""
    ready = [s for s in iwtd if getattr(s, "readable", lambda: False)()]
    return ready, [], []


def _patch_server():
    global gamesrv, listener
    import gamesrv as g
    gamesrv = g
    listener = QueueListener()

    def opentcpsocket(port=None):
        s = gamesrv.findsocket("LISTEN")
        if s is None:
            s = listener

            def handler(s=s):
                conn, addr = s.accept()
                gamesrv.game.newclient(conn, addr)
            gamesrv.addsocket("LISTEN", s, handler, port=8000)
        return s

    def nullsocket(role):
        def open_(*args, **kwds):
            s = gamesrv.findsocket(role)
            if s is None:
                s = NullSocket()
                gamesrv.addsocket(role, s, port=0)
            return s
        return open_

    g.opentcpsocket = opentcpsocket
    g.openpingsocket = nullsocket("PING")              # no LAN discovery
    g.openbroadcastsocket = nullsocket("BROADCAST")    # no LAN broadcast
    g.openhttpsocket = lambda *args, **kwds: None      # no web pages
    g.select = _select


def start(levelfile="levels/Levels.bin", lives=None, extralife=50000,
          root=None):
    """Start a game with this level file (relative to bubbob/)."""
    root = root or os.path.join(HERE, os.pardir, os.pardir)
    root = os.path.abspath(root)
    bubbob = os.path.join(root, "bubbob")
    for path in (os.path.join(root, "common"), bubbob):
        if path not in sys.path:
            sys.path.insert(0, path)
    os.chdir(bubbob)
    _patch_server()
    import bb
    options = {}
    if lives is not None:
        options["limitlives"] = int(lives)
        options["extralife"] = int(extralife)
    bb.BubBobGame(os.path.abspath(levelfile), **options)
    return gamesrv.game.FnDesc


def connect():
    """A new client connection; returns its number."""
    ident = _next_ident[0]
    _next_ident[0] += 1
    conn = QueueSocket(ident)
    connections[ident] = conn
    listener.pending.append(conn)
    return ident


def feed(ident, data):
    if hasattr(data, "to_py"):          # a JavaScript Uint8Array (Pyodide)
        data = data.to_py()
    conn = connections.get(ident)
    if conn is not None:
        conn.inbuf += bytes(data)


def take(ident):
    conn = connections.get(ident)
    if conn is None or not conn.outbuf:
        return b""
    data = bytes(conn.outbuf)
    conn.outbuf.clear()
    return data


def is_closed(ident):
    conn = connections.get(ident)
    return conn is None or conn.closed


def close(ident):
    conn = connections.get(ident)
    if conn is not None:
        conn.peer_closed = True


def step():
    """Run the server until it has nothing more to do right now; returns
    the number of seconds until it wants to run again."""
    game = gamesrv.game
    delay = game.mainstep() if game is not None else 1.0
    for _ in range(20):                 # handle everything that is waiting
        ready = [s for s in list(gamesrv.serversockets)
                 if getattr(s, "readable", lambda: False)()]
        if not ready:
            break
        for s in ready:
            handler = gamesrv.serversockets.get(s)
            if handler is not None:
                handler()
    for ident, conn in list(connections.items()):
        if conn.closed and not conn.outbuf:
            del connections[ident]
    return max(0.0, min(delay, 1.0))
