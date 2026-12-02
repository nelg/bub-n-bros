#!/bin/sh
# Builds the browser version of the game into rust-client/dist/web/:
#
#   index.html          the page
#   bubbros.wasm        the Rust client, for WebAssembly
#   bubbros.js          the page's side of the client (web/bubbros.js)
#   server-worker.js    the game server, run by Pyodide in a background worker
#   bubbros-data.zip    the game server and its data (bubbob/, common/,
#                       packing/web/webgame.py)
#   mq_js_bundle.js     macroquad's loader, from the macroquad version in Cargo.lock
#
# Needs the WebAssembly target of Rust: "rustup target add wasm32-unknown-unknown"
# (on Arch Linux: pacman -S rust-wasm).
# Then:   web/build.sh && python3 -m http.server -d dist/web 8000
# and open http://localhost:8000 (browsers won't run it from a file:// address).
# Pyodide itself is loaded from cdn.jsdelivr.net.
set -e
cd "$(dirname "$0")/.."
top=$(pwd)/..

cargo build --release --target wasm32-unknown-unknown

out=dist/web
rm -rf "$out"
mkdir -p "$out"
cp target/wasm32-unknown-unknown/release/bubbros-client.wasm "$out/bubbros.wasm"
cp web/index.html web/bubbros.js web/server-worker.js "$out/"
cp "$top/http2/data/bob.png" "$out/"

# the loader has to match the macroquad the client was built with
version=$(awk '/^name = "macroquad"$/ { getline; gsub(/[^0-9.]/, ""); print; exit }' Cargo.lock)
bundle=$(find "${CARGO_HOME:-$HOME/.cargo}/registry/src" -path "*/macroquad-$version/js/mq_js_bundle.js" | head -n 1)
if [ -z "$bundle" ]; then
    echo "can't find mq_js_bundle.js for macroquad $version in the cargo registry" >&2
    exit 1
fi
cp "$bundle" "$out/mq_js_bundle.js"

# the game server and its data, with the coloured images made in advance
(cd "$top/bubbob/images" && python3 buildcolors.py >/dev/null)
(cd "$top" && rm -f "$top/rust-client/$out/bubbros-data.zip" &&
 zip -qr -9 "$top/rust-client/$out/bubbros-data.zip" bubbob common packing/web/webgame.py \
     -x '*/__pycache__/*' '*.pyc' 'bubbob/doc/*' '*/build/*' '*.c' '*.so' \
        '*/Makefile' '*/.cvsignore' 'bubbob/tmp/*' 'bubbob/images/buildcolors.py' \
        'bubbob/test_*' 'bubbob/statesaver.py' 'bubbob/setup.py')

ls -l "$out"
