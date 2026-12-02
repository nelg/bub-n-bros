# bubbros-client — Rust client in Rust

A single-file client for The Bub's Brothers, for Linux, Windows and macOS.
It needs no Python and no game files: everything (graphics, sounds,
music, levels) comes from the server, and is cached locally so that the
next game starts at once.  It speaks the same protocol as
`display/Client.py` and the Java applet, so it can join any Bub-n-Bros
server, including the old Python 2 ones.

## Playing

```bash
bubbros-client                    # find a server on this machine or the LAN
bubbros-client myhost             # find a server on that machine
bubbros-client myhost:12345       # connect to that game port
bubbros-client --fullscreen --name=Glen myhost:12345
```

Then click on one of the dragons at the bottom of the window and press
the four keys you want to use for **right, left, jump and fire**.  Click
on another dragon to add a second player on the same keyboard; click on
your dragon again to leave the game.

| Key | Action |
|---|---|
| F11 or Alt+Enter | switch full screen on and off |
| Esc | leave full screen; in a window, quit |
| F7 / F8 | volume down / up (20% steps, up to 200%) |
| F9 | mute / unmute |

These keys are shown at the top of the window until somebody joins the
game.  The game image is always scaled to fill the window, keeping its
proportions, so you can maximise or resize the window freely.

Options (`bubbros-client --help`):

| Option | Meaning |
|---|---|
| `-f`, `--fullscreen` | start in full screen; the game is scaled to fit, keeping its proportions |
| `-z N`, `--zoom=N` | initial window size in percent of the game size (default 100) |
| `-t`, `--tcp` | receive the game frames over TCP (for slow, firewalled or proxied links) |
| `-u`, `--udp` | always use UDP (default: UDP, switching to TCP if too many packets get lost) |
| `--no-sound`, `--no-music` | no sound at all / no background music |
| `--volume=N` | sound volume in percent (default 100, up to 200) |
| `--music-volume=N` | music volume in percent of the sound volume (default 100) |
| `--name=NAME`, `--player=N=NAME` | player names shown on the score board |
| `--solo` | play alone: start a game server just for this client |
| `--level=NAME` | play alone with this level set (`Levels`, `LostLevels`, `HouseOfFun`, `Arena`, `CompactLevels`, `RandomLevels`, `scratch`), skipping the choice screen |
| `--unlimited-lives` | play alone with unlimited lives (default: 5, one more every 50000 points) |
| `--single-instance` | do not start if a client was started on this screen less than 30 seconds ago; an older one is stopped and replaced (the web launcher uses this) |
| `--cache=DIR`, `--no-cache` | where downloaded game data is kept (default: the user cache directory, e.g. `~/.cache/bubnbros`) |

**Sound on Linux:** the client plays through the ALSA library.  When a
PulseAudio server is running (or PipeWire's PulseAudio replacement), it
uses ALSA's `pulse` device, so it shows up as a normal application in
the sound settings; otherwise it uses ALSA's `default` device.  Set
`QUAD_SND_ALSA_DEVICE` to force another ALSA device.

Set `BUBNBROS_VERBOSE=1` to print frame and download statistics every
10 seconds.

The game server itself is still the Python program (`bubbob/bb.py`, or
`BubBob.py` for the web launcher).

## Play alone

Started without any argument, the client first looks for a game server
on this computer.  If there is none, it opens the **Play alone** screen:
choose the level set (Levels, Lost Levels, House of Fun, Arena, Compact
Levels, Random Levels, Scratch) and whether lives are unlimited (if not:
5 lives, and an extra life every 50000 points), then press Start.  The
client starts a game server just for you and shows "Play alone mode" at
the top of the window; the server stops when you quit.  `--solo` does the
same on purpose; `--level=NAME` (and `--unlimited-lives`) skip the
screen.  With any other argument
(an address, `--fullscreen`...), the client never starts a server.

The server is the normal Python game server, packaged as one program
with PyInstaller (`packing/pyinstaller/`), so nobody needs Python
installed:

* the `bubbros-portable` release downloads built by GitHub (and the
  `bubbros-portable` Linux packages) have it **built in**: on first use
  it is unpacked into the cache folder (about 25 MB);
* otherwise (a plain `cargo build`), the client runs a `bubnbros-server`
  program found next to it or on the PATH, which can be the packaged
  server or the Python one (`bubbob/bb.py`, as installed by the Arch
  package).

To build a client with the server inside, build the server first, then
point `BUBNBROS_SERVER_BINARY` at it:

```bash
pip install pyinstaller
python3 packing/pyinstaller/build_server.py        # from bub-n-bros/
cd rust-client
BUBNBROS_SERVER_BINARY=$PWD/../packing/pyinstaller/dist/bubnbros-server \
    cargo build --release
```

The server's messages go to `play-alone-server.log` in the cache folder.

## In a web browser

`web/build.sh` builds the client for WebAssembly into `dist/web/`, a
static page that plays alone in the browser: the page runs the normal
Python game server itself, with [Pyodide](https://pyodide.org) (Python
for WebAssembly, loaded from cdn.jsdelivr.net) in a background worker.
`packing/web/webgame.py` swaps the server's sockets for message queues,
so the server code is unchanged, and the client talks to it through the
page (`src/net.rs`, `web/bubbros.js`) instead of a socket.

```bash
pacman -S rust-wasm      # or: rustup target add wasm32-unknown-unknown
web/build.sh
python3 -m http.server -d dist/web 8000      # then open http://localhost:8000
```

The first visit downloads Python (about 10 MB) and the game data (about
12 MB).  It needs WebGL; joining games on other computers is not
possible from a web page (no sockets).  `packing/web/webgame_tcp_test.py`
runs the same in-page server with a normal Python and TCP, to try it with
the desktop client.

## Building

The client is an ordinary Cargo project with no build script of its own:
on every platform it is

```bash
cd bub-n-bros/rust-client
cargo build --release
```

and the result is a single file, `target/release/bubbros-client`
(`bubbros-client.exe` on Windows), that can be copied anywhere.  What
differs between platforms is how to install Rust and the system
libraries.  See [docs/building-rust-client.md](../docs/building-rust-client.md)
for step-by-step instructions for Linux, Windows and macOS, cross-compiling,
and the GitHub workflow that builds all three.

## How it works

| File | Contents |
|---|---|
| `src/main.rs` | command line, finding the server, window, input, scaling the game image to the window or screen |
| `src/game.rs` | the protocol client (port of `display/pclient.py`): definitions, frames (UDP with protocol-3 compression, or inline over TCP), sprites, the player taskbar and key definition |
| `src/proto.rs` | message encoding (`common/msgstruct.py`) |
| `src/files.rs` | downloads checked by MD5, and the local cache (`display/caching.py`) |
| `src/audio.rs` | sound effects and background music |
| `src/discovery.rs` | finding servers with UDP pings on port 8056 (`common/hostchooser.py`) |

It uses [macroquad](https://macroquad.rs) for the window, OpenGL drawing,
input and sound, `flate2` (pure Rust zlib) and `md-5`.  See
`docs/architecture.md` for the protocol.

Not supported (yet): joining Internet games through the meta-server
(`Client.py -m`), the LAN broadcast of frames to several clients (each
client gets its own UDP stream instead, which works the same), and
left/right stereo panning of sounds.
