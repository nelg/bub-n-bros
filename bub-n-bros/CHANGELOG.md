# Changelog

## 2.6.0 (2026-12-28)

### Network

- Protocol 4, from alexmyczko/bubbros: the server sends each client a
  UDP token (`MSG_UDP_TOKEN`); the client sends it back from its UDP
  port, and the server sends the frames to the address that datagram
  came from, out of its game port.  Games now work through home routers
  (NAT) without opening ports for the clients.  The game's sockets go
  through a transport layer (`common/transport.py`), the meta-server can
  set up UDP connections through the game port, the HTTP server runs in
  threads of its own, and the client falls back to TCP when the frames
  cannot come over UDP.  The Python and Rust clients speak protocol 4,
  and still play with older servers; older clients still play with this
  server.

### Security

- The client trusts game servers less, now that anyone can list a game
  on the public server list: file names from a server must stay inside
  the game's data, and the sizes of images, files and compressed data are
  limited.  A bad message from a client disconnects only that client.
- The web launcher's control page answers only this computer (also
  against DNS rebinding), checks what each request asks for, reads its
  settings as data (never as code), and uses an unguessable key in its
  URLs; the pages for other players (the Java client's files, the
  meta-server's list) stay public.  The cheat page needs
  `BUBBROS_CHEATS=1`.  Error pages no longer show Python tracebacks (they
  go to the log); idle connections time out.
- The two points above are from alexmyczko/bubbros, with their tests
  (`tests/`).
- The Rust client has the same limits: 16 MB for a decompressed message,
  1 MB for a frame and 64 MB for a file, so a hostile server cannot use
  up the player's memory.
- A UDP token message without its token no longer stops the game for
  everybody (a fault in protocol 4, never in a release).

### Changed

- Internet games work again: the meta-server (the list of Internet games)
  is now `bubble.aiei.ch`, run by Alex Myczko, instead of the long gone
  `ctpug.org.za`.  It can be changed on the Options page (Network
  options), or with `BUBBROS_METASERVER=host[:port[:httpport]]` (empty
  for none); the main page says when the list is unset or unreachable,
  and whether your game is listed.  `metaserver/metaserver.py` runs a
  list of your own (with `metaserver/bubbros-metaserver.service` for
  systemd), and drops misbehaving peers.  From alexmyczko/bubbros.
- Music is streamed while it plays, as the game was designed to do: the
  pygame and Rust clients no longer ask the server for a whole tune at
  once (only the web build still does, where the server is in the page).
- pygame sound: sounds and music play at their own volume instead of
  being made louder; F7 / F8 / F9 still change the volume and mute.
- pygame sound: SDL chooses the audio system itself; the client no longer
  forces PulseAudio.  The sound settings show the game's name.
- The web pages no longer offer the Java applet, which no browser runs
  any more.  The game server's page shows the game's address and the
  commands to join it with the Rust, Python and Java clients, and the
  goodbye page links to the new and the original website.

### Added

- The native Windows display and sound driver (`display/windows/wingame.c`,
  built with `python setup.py build_ext -i` in `display/`) is ported to
  Python 3: resizable and scaled window, full screen, slightly
  transparent bubbles and game controllers.  Downloaded sounds also open
  on Windows with pygame, and the web launcher no longer leaves a console
  window open.  From alexmyczko/bubbros; a GitHub workflow
  (windows-driver) builds it.
- pygame client: game controllers (gamepads).  Their buttons, sticks and
  D-pads are chosen like keys when you pick your keys; controllers can be
  plugged in during the game; `--controller=no` (or the Options page)
  turns them off.  From alexmyczko/bubbros.
- The Java client (`java/pclient.java`), once a web applet, runs on its
  own: `java pclient host:port [httpport] [name]`, with sound.  The
  prebuilt classes are rebuilt for Java 11.  From alexmyczko/bubbros.

### Fixed

- Ties, such as players with equal points on the scoreboard, were broken
  by memory address, so the same game could come out differently from one
  run to the next (and `tests/test_timeline.py` failed at random).  On
  the scoreboard they now go by player number, elsewhere by list order.
- The `linux` sound driver (OSS, `/dev/dsp`, or `$AUDIODEV`) works on
  Python 3 again: it talks to the device itself instead of through
  `linuxaudiodev`.  It still needs `audioop` (`pip install audioop-lts`
  on Python 3.13 and later).  From alexmyczko/bubbros.
- The clock (Time Machine) bonuses are back.  Instead of copying the
  running generators (the Python 2 `statesaver` extension), the game
  keeps a checkpoint of each board when play starts and the players'
  inputs, and goes back in time by replaying them (`bubbob/timeline.py`,
  tested in `tests/test_timeline.py`).  From alexmyczko/bubbros.
- X11 display (`xshm`): no crash when the X display cannot be opened
  (a message instead); falls back to plain drawing when shared memory
  cannot be attached (over `ssh -X`, or in a container); a 64-bit buffer
  overflow when drawing on 32-bit-per-pixel screens; image sizes checked.
  From alexmyczko/bubbros.

### Merged pull requests

All of them are on https://github.com/nelg/bub-n-bros/pulls.  "Imported"
means that the work comes from
[alexmyczko/bubbros](https://github.com/alexmyczko/bubbros).

- #1 Run the Java client on its own, without a browser (imported)
- #2 Internet games again: the bubble.aiei.ch meta-server (imported)
- #3 Security fixes (imported)
- #4 Protocol 4: games through home routers, transport layer (imported;
  the Rust client's side is new)
- #5 X11 display driver fixes (imported)
- #6 pygame client: game controllers (imported)
- #7 Native Windows display and sound driver on Python 3 (imported)
- #8 The Time Machine (clock) bonus is back (imported)
- #9 OSS sound driver works again (imported)
- #10 Music: stream it while it plays, no prefetch
- #11 pygame sound: leave SDL's choice of audio backend alone
- #12 #2 to #9, #11 and #14 merged together; sounds at their own volume;
  no Java applet in the web pages
- #13 Rust client: limit the data a server can send
- #14 Server: a UDP message without its token no longer freezes the game
- #15 Break ties without memory addresses (random Time Machine test
  failures)

### Thanks

To the people of alexmyczko/bubbros whose work was imported: Juan Manuel
Méndez Rey, anzz1, and Alex Myczko, who also runs the meta-server.

## 2.5.0 (2026-12-02)

### Added

- The Rust client runs in a web browser (`rust-client/web/`): a static
  page where the normal Python game server runs inside the page with
  Pyodide (`packing/web/webgame.py` replaces its sockets with message
  queues; the server code is unchanged), for playing alone or with
  several players on one keyboard.  Sound effects and music are decoded
  by the page itself, so that they play in every browser.
  It is on the website ("Play in your browser"), and releases include it
  as `bubbros-web-VERSION.zip`.

## 2.4.0 (2026-11-24)

### Added

- Play alone: the Rust client, started without arguments when no game
  server runs on the computer (or with `--solo`), starts a server just
  for itself and shows "Play alone mode".  A start screen chooses the
  level set and unlimited lives (otherwise 5 lives, one more every 50000
  points); `--level=NAME` and `--unlimited-lives` skip it.  The server is the Python
  server packaged as one executable with PyInstaller
  (`packing/pyinstaller/`); the GitHub workflow builds it on Linux,
  Windows and macOS, embeds it in the client and also publishes it on
  its own.  A server started this way stops when the client ends, even
  if the client is killed.
- Three forms of the game, as GitHub release downloads and as Linux
  packages that conflict with each other: **python** (`bubbros-python`:
  the game on the system's Python, with all the clients),
  **server-portable** (`bubbros-server-portable`: the server as one
  PyInstaller program with its own Python; `bubnbros-server --web` is the
  web launcher) and **portable** (`bubbros-portable`: the Rust client
  with that server built in, one file).  Packaging: `debian/` for Debian
  and Ubuntu, `packing/rpm/bubbros.spec` for Fedora and the Mandriva
  family, and the Arch PKGBUILD (now a split package), sharing
  `packing/linux/`; a GitHub workflow builds and tests them.  The menu
  entries are "Bub-n-Bros server" (the web launcher) and "Bub-n-Bros
  play alone" (`bubbros-client --solo`).
- The packaged server also contains the web launcher pages.  Built with
  `build_server.py --rust-client-only` (as for the portable downloads
  and packages), it leaves out the Python clients and the Java applet,
  and its web launcher only offers the Rust client.  The python form is
  unchanged.
- Play alone removes the built-in server it unpacked into the cache
  when the client quits.

### Fixed

- `bubbros`, `bubnbros-server` and `bubnbros-client` find the game when
  started through a relative symbolic link (as Debian packages install
  them), not only an absolute one.
- The Linux portable downloads crashed ("illegal
  instruction") on processors without BMI2 (before Intel Haswell / AMD
  Excavator): the Python bundled into the server is now a generic
  x86-64 build.
- Rust client: `--help` exits with code 0 (wrong arguments still exit
  with 2).  It builds again with Rust 1.75 (Ubuntu 24.04): `Cargo.lock`
  is in Cargo 1.75's format and locks macroquad 0.4.13 and fontdue 0.7
  (newer ones need Rust 1.80 to 1.87), and `build.rs` uses the older
  `cargo:` instruction syntax.

### Changed

- Program names: the native client (Rust) is now `bubbros-client` (it
  was `bubnbros-client` when built, `bubbros-native` when installed),
  and the Linux packages install the Python client as
  `bubbros-client-python` (was `bubnbros-client`).  The web launcher
  still finds a `bubbros-native` installed by older packages.
- The web launcher's settings are saved in `~/.bubnbros` (they were in
  `http2/config.txt`, which is still read if there is no `~/.bubnbros`
  yet), and the colored images are only generated when
  `bubbob/images/buildcolors.py` is there.  So an installed, read-only
  copy of the game works without changes, and the Arch package no
  longer needs its patch; the Debian and RPM packages have none.
- Rust client: the one-client-per-screen lock no longer needs Rust
  1.89, so the client builds with the Rust versions of current
  distributions (1.75 or newer).

## 2.3.4 (2026-11-23)

### Changed

- The one-client-per-screen lock expires: a client started from the web
  launcher more than 30 seconds after the running one stops it (if it
  runs as the same user, e.g. a stuck client) and takes its place.  The
  lock file now holds the running client's process id and start time.

## 2.3.3 (2026-11-23)

### Changed

- Clients started from the web launcher ("Join") run only once per
  screen: if a Bub-n-Bros client (Python or native) is already running on
  the same display, the new one logs "already running" and exits.  This
  is the new `--single-instance` option of both clients, which the
  launcher always passes; clients started by hand are not limited.

## 2.3.2 (2026-11-23)

### Changed

- The web launcher uses the native client by default when it is
  installed (a client chosen in the settings is kept).  `Client.py`
  itself is unchanged: without `-d` it still picks an installed Python
  display driver.

## 2.3.1 (2026-11-23)

### Fixed

- pygame client: on systems where PulseAudio is the sound server and
  PipeWire also runs, SDL played through PipeWire (often on HDMI
  speakers) instead of PulseAudio; it now uses PulseAudio when it is
  running (display/sdlaudio.py), and shows up as "The Bub's Brothers"
  in the sound settings.

## 2.3.0 (2026-11-23)

### Fixed

- `make docs` did nothing, because of the new `docs/` directory.
- pygame client: the sounds and music were very quiet (the game's 8-bit
  recordings only use a third to a half of the available range); they
  are now played amplified.
- pygame client: no music when the client did not have its own copy of
  the game files; it now fetches the music from the server quickly and
  starts it once complete.

### Added

- The web launcher offers the native client in its settings ("native");
  "Join" then starts `bubbros-native` (or a build in
  `rust-client/target/release/`) instead of the Python client.
- Native client: build instructions for Linux, Windows and macOS
  (`docs/building-native-client.md`) and an INSTALL.txt section; the Arch
  Linux package builds it too and installs it as `bubbros-native`.

- Python clients (pygame, GTK, X): F7 / F8 turn the volume down / up in
  20% steps and F9 mutes (pygame sound driver); Esc quits when in a
  window; the window can be resized or maximised and the game is scaled
  to fill it; the client's keys are shown at the top of the screen until
  somebody joins the game.

## 2.2.0 (2026-11-23)

### Added

- `rust-client/`: a native client written in Rust, built as a single
  binary for Linux, Windows and macOS.  It needs neither Python nor the
  game files (everything is downloaded from the server and cached), and
  supports full screen, window resizing, sound and music (started within
  seconds by downloading it ahead of the server's stream), volume keys
  (F7 / F8, F9 to mute), several players per client, UDP or TCP frames
  and LAN server discovery.  On Linux it plays through PulseAudio when it
  is running.  A GitHub workflow builds it for all three systems.

## 2.1.0 (2026-11-23)

### Added

- Full screen in all Python clients (pygame, GTK and X): start with
  `--fullscreen=yes`, or press F11 (or Alt+Enter) at any time; Esc leaves
  full screen.  The game is scaled to fit the screen, keeping its
  proportions (the X driver uses the XRender extension for this).

## 2.0.1 (2026-11-23)

### Added

- Developer documentation in `docs/`: architecture (with diagrams), code
  layout, how the game engine works, and a guide to creating levels with an
  example level set (`docs/examples/TutorialLevels.py`).

## 2.0.0 (2026-11-23)

Port of the whole game from Python 2 to Python 3 (tested with Python 3.14).
Python 2 is no longer supported.  The network protocol is unchanged, so
2.0.0 servers and clients still play with 1.x ones and with the Java applet.

### Changed

- All of the code (server, clients, web launcher, meta-server, tools) now
  runs on Python 3.  The network protocol, image and sound data are handled
  as bytes throughout.
- GTK display driver rewritten for GTK 3 with PyGObject and cairo (PyGTK 2
  does not exist for Python 3).  The `--zoom` option is kept.
- The `xshm` C extension used by the X display driver is ported to the
  Python 3 C API and builds with setuptools (`make`).
- The embedded Python snippets in the web launcher's HTML pages are
  converted to Python 3.
- `audioop`, `cgi`, `md5` and `sys.setcheckinterval` are no longer used,
  since they are gone from current Python versions.
- Arch Linux packaging (`packing/arch`) updated for Python 3 and pygame.

### Fixed

- The web launcher's error pages now show the server traceback, and the
  traceback is also logged.
- `test_rnglevel.py` and `save_rnglevel.py` run again outside a game.

### Removed / known limitations

- The clock bonus is disabled: it needs the `statesaver` extension, which
  copies running generators and cannot be built for Python 3.
- The `linux` sound driver needs `linuxaudiodev`, which does not exist in
  Python 3; use the pygame sound driver.
- The native Windows driver (`display/windows/wingame.c`) is not ported;
  use pygame on Windows.

## 1.6.2 and earlier

Python 2 releases by Armin Rigo and contributors, see
http://bub-n-bros.sourceforge.net and the git history.
