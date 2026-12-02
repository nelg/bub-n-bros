#! /usr/bin/env python3
"""Try webgame.py (the in-browser server) with a normal client: this
program plays the part of the web page, passing the bytes between real
TCP connections and webgame's queues.

    python3 packing/web/webgame_tcp_test.py [port] [level file]
    rust-client/target/release/bubbros-client --tcp 127.0.0.1:port
"""

import os, select, socket, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import webgame


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8099
    level = sys.argv[2] if len(sys.argv) > 2 else "levels/Levels.bin"
    print("started:", webgame.start(level))
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(("127.0.0.1", port))
    server.listen(5)
    print("listening on 127.0.0.1:%d" % port, flush=True)
    peers = {}          # real socket -> webgame connection number
    delay = 0.0
    while True:
        ready, _, _ = select.select([server] + list(peers), [], [], delay)
        for s in ready:
            if s is server:
                conn, addr = server.accept()
                peers[conn] = webgame.connect()
            else:
                try:
                    data = s.recv(65536)
                except OSError:
                    data = b""
                if data:
                    webgame.feed(peers[s], data)
                else:
                    webgame.close(peers.pop(s))
                    s.close()
        delay = webgame.step()
        for s, ident in list(peers.items()):
            data = webgame.take(ident)
            if data:
                s.sendall(data)
            if webgame.is_closed(ident):
                s.close()
                del peers[s]


if __name__ == "__main__":
    main()
