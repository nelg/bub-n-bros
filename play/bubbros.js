// The Bub's Brothers in the browser: the page's side of src/net.rs.
//
// macroquad's loader (mq_js_bundle.js) runs the client's WebAssembly and
// gives it WebGL, sound and input.  This file adds the game server: it runs
// in a background worker (server-worker.js, Python in WebAssembly), and the
// bytes between the client and the server go through here.
//
// It must load after mq_js_bundle.js and before load("bubbros.wasm").

"use strict";

(function () {
    const canvas = document.querySelector("#glcanvas");
    let worker = null;
    let status = "";
    let closed = null;          // why the connection ended
    const incoming = [];        // Uint8Arrays from the server, oldest first

    function text(ptr, len) {
        return new TextDecoder().decode(new Uint8Array(wasm_memory.buffer, ptr, len));
    }

    function put(text_or_bytes, out_ptr, cap) {
        const bytes = typeof text_or_bytes == "string"
            ? new TextEncoder().encode(text_or_bytes) : text_or_bytes;
        const n = Math.min(cap, bytes.length);
        new Uint8Array(wasm_memory.buffer, out_ptr, n).set(bytes.subarray(0, n));
        return n;
    }

    // ---------------------------------------------------------------- the server

    function server_start(level_ptr, level_len, unlimited) {
        const level = text(level_ptr, level_len);
        status = "Starting...";
        worker = new Worker("server-worker.js");
        worker.onmessage = function (event) {
            const m = event.data;
            if (m.type == "data") {
                incoming.push(m.bytes);
            } else if (m.type == "status") {
                status = m.text;
            } else if (m.type == "error") {
                status = m.text;
                closed = m.text;
                console.error(m.text);
            }
        };
        worker.onerror = function (event) {
            closed = status = "The game server could not start: " + (event.message || "error");
            console.error(closed);
        };
        worker.postMessage({ type: "start", level: level, unlimited: unlimited != 0 });
    }

    function net_send(ptr, len) {
        if (worker) {
            // a copy: the WebAssembly memory is not ours to give away
            const bytes = new Uint8Array(wasm_memory.buffer, ptr, len).slice();
            worker.postMessage({ type: "data", bytes: bytes }, [bytes.buffer]);
        }
    }

    function net_recv(out_ptr, cap) {
        if (!incoming.length) {
            return closed === null ? 0 : -1;
        }
        let done = 0;
        while (incoming.length && done < cap) {
            const chunk = incoming[0];
            const n = put(chunk, out_ptr + done, cap - done);
            done += n;
            if (n < chunk.length) {
                incoming[0] = chunk.subarray(n);
            } else {
                incoming.shift();
            }
        }
        return done;
    }

    function get_status(out_ptr, cap) {
        return status ? put(status, out_ptr, cap) : 0;
    }

    // ---------------------------------------------------------------- sound

    // Browsers only let a page make sound after a click or key press.
    // macroquad's loader resumes its audio context on the first one only;
    // some browsers (Chromium, Opera) need it again, so try on every one
    // until the sound is running.
    let audio_reported = "";
    function unlock_audio() {
        if (typeof audio_context == "undefined" || !audio_context) {
            return;
        }
        if (audio_context.state != "running") {
            audio_context.resume().catch(function (e) {
                console.warn("cannot start the sound: " + e);
            });
        }
        if (audio_context.state != audio_reported) {
            audio_reported = audio_context.state;
            console.log("sound: " + audio_reported);
        }
    }
    for (const type of ["keydown", "mousedown", "pointerdown", "touchend", "click"]) {
        window.addEventListener(type, unlock_audio, true);
    }

    // The game's sounds and music are plain PCM WAV files (mostly 8-bit).
    // macroquad's loader hands them to the browser's decoder, which in some
    // browsers (Opera) cannot decode them ("Unable to decode audio data").
    // Read them here instead and give the browser the samples directly.
    function wav_to_buffer(bytes) {
        const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const tag = (o) => String.fromCharCode(bytes[o], bytes[o + 1], bytes[o + 2], bytes[o + 3]);
        if (bytes.length < 12 || tag(0) != "RIFF" || tag(8) != "WAVE") {
            return null;
        }
        let pos = 12, fmt = null;
        while (pos + 8 <= bytes.length) {
            const id = tag(pos), size = v.getUint32(pos + 4, true);
            if (id == "fmt ") {
                fmt = {
                    format: v.getUint16(pos + 8, true),
                    channels: v.getUint16(pos + 10, true),
                    rate: v.getUint32(pos + 12, true),
                    bits: v.getUint16(pos + 22, true),
                };
            } else if (id == "data" && fmt) {
                if (fmt.format != 1 || ![8, 16].includes(fmt.bits) || fmt.channels < 1) {
                    return null;
                }
                const bps = fmt.bits / 8, step = bps * fmt.channels;
                const len = Math.min(size, bytes.length - pos - 8);
                const frames = Math.floor(len / step);
                if (frames < 1) {
                    return null;
                }
                const buffer = audio_context.createBuffer(fmt.channels, frames, fmt.rate);
                for (let c = 0; c < fmt.channels; c++) {
                    const out = buffer.getChannelData(c);
                    let p = pos + 8 + c * bps;
                    for (let i = 0; i < frames; i++, p += step) {
                        out[i] = fmt.bits == 8 ? (bytes[p] - 128) / 128 : v.getInt16(p, true) / 32768;
                    }
                }
                return buffer;
            }
            pos += 8 + size + (size & 1);
        }
        return null;
    }

    if (typeof audio_add_buffer == "function") {
        const browser_decode = audio_add_buffer;
        // eslint-disable-next-line no-global-assign
        audio_add_buffer = function (ptr, len) {
            let buffer = null;
            try {
                buffer = wav_to_buffer(new Uint8Array(wasm_memory.buffer, ptr, len));
            } catch (e) {
                buffer = null;
            }
            if (!buffer) {
                return browser_decode(ptr, len);   // not a plain WAV file
            }
            const key = sound_key_next;
            sound_key_next += 1;
            sounds.set(key, buffer);
            return key;
        };
    }

    // ---------------------------------------------------------------- input

    // Runs before macroquad's own key handler (capture phase).
    canvas.addEventListener("keydown", function (event) {
        // Alt+Enter: full screen; it has to be asked for inside the key event
        if (event.code == "Enter" && event.altKey && !event.repeat) {
            if (document.fullscreenElement) {
                document.exitFullscreen();
            } else if (canvas.requestFullscreen) {
                canvas.requestFullscreen();
            }
        }
        // game keys must not scroll the page or open browser features;
        // browser shortcuts (Ctrl, Cmd, F5, F11, F12) are left alone
        const browser_key = event.ctrlKey || event.metaKey || ["F5", "F11", "F12"].includes(event.code);
        if (!browser_key) {
            event.preventDefault();
        }
    }, true);
    canvas.addEventListener("contextmenu", function (event) { event.preventDefault(); });
    canvas.addEventListener("mousedown", function () { canvas.focus(); });
    window.addEventListener("keydown", function () {
        if (document.activeElement != canvas) {
            canvas.focus();
        }
    }, true);
    canvas.focus();

    // ---------------------------------------------------------------- loading

    // the functions the client imports (declared in src/net.rs)
    Object.assign(importObject.env, {
        bub_server_start: server_start,
        bub_net_send: net_send,
        bub_net_recv: net_recv,
        bub_status: get_status,
    });
})();
