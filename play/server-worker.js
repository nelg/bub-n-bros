// The game server, in a background worker of the page: Pyodide (Python for
// WebAssembly) running the unchanged Python game server, through
// packing/web/webgame.py, which swaps its sockets for message queues.
//
// Messages from the page:   {type: "start", level, unlimited}
//                           {type: "data", bytes}        bytes from the client
// Messages to the page:     {type: "status", text}       while starting
//                           {type: "data", bytes}        bytes for the client
//                           {type: "error", text}

"use strict";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v0.28.3/full/";
importScripts(PYODIDE + "pyodide.js");

let webgame = null;
let conn = null;
let timer = null;
const waiting = []; // client bytes received before the server was ready

function status(text) {
    postMessage({ type: "status", text: text });
}

function step() {
    timer = null;
    let delay = 0.05;
    try {
        delay = webgame.step();
        const out = webgame.take(conn);
        const bytes = out.toJs();
        out.destroy();
        if (bytes.length) {
            postMessage({ type: "data", bytes: bytes }, [bytes.buffer]);
        }
    } catch (e) {
        postMessage({ type: "error", text: "The game server stopped: " + e });
        return;
    }
    timer = setTimeout(step, Math.max(0, delay * 1000));
}

function feed(bytes) {
    webgame.feed(conn, bytes);
    // answer at once, instead of at the next frame
    if (timer !== null) {
        clearTimeout(timer);
        timer = setTimeout(step, 0);
    }
}

async function start(level, unlimited) {
    try {
        status("Loading Python (only slow the first time)...");
        const pyodide = await loadPyodide({ indexURL: PYODIDE });
        status("Loading the game...");
        const response = await fetch("bubbros-data.zip");
        if (!response.ok) {
            throw new Error("cannot load bubbros-data.zip (" + response.status + ")");
        }
        pyodide.unpackArchive(await response.arrayBuffer(), "zip", { extractDir: "/game" });
        status("Starting the game server...");
        pyodide.runPython("import sys; sys.path.insert(0, '/game/packing/web')");
        webgame = pyodide.pyimport("webgame");
        const lives = unlimited ? null : 5;
        webgame.start("levels/" + level, lives, 50000, "/game");
        conn = webgame.connect();
        for (const bytes of waiting.splice(0)) {
            webgame.feed(conn, bytes);
        }
        status("");
        step();
    } catch (e) {
        postMessage({ type: "error", text: String(e && e.message || e) });
    }
}

onmessage = function (event) {
    const m = event.data;
    if (m.type == "start") {
        start(m.level, m.unlimited);
    } else if (m.type == "data") {
        if (webgame && conn !== null) {
            feed(m.bytes);
        } else {
            waiting.push(m.bytes);
        }
    }
};
