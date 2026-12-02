//! The connection to the game server: a TCP socket on the desktop, and in
//! the browser build (WebAssembly) a queue of messages to the game server
//! that the page runs itself (web/bubbros.js and packing/web/webgame.py),
//! since a web page cannot open sockets.

use std::io::{ErrorKind, Read, Write};
use std::net::{SocketAddr, TcpStream};

/// True in the browser build.
pub const WEB: bool = cfg!(target_arch = "wasm32");

pub enum Conn {
    Tcp(TcpStream),
    /// the game server running in the page
    #[allow(dead_code)]
    Page,
}

#[cfg(target_arch = "wasm32")]
pub mod js {
    // functions of the page (web/bubbros.js)
    #[link(wasm_import_module = "env")]
    unsafe extern "C" {
        /// Starts the game server in the page with this level file and
        /// lives setting (0: unlimited), and connects to it.
        pub fn bub_server_start(level: *const u8, level_len: usize, unlimited: i32);
        /// Bytes for the server.
        pub fn bub_net_send(data: *const u8, len: usize);
        /// Copies bytes from the server into `out`: returns how many, 0 if
        /// there are none yet, or -1 if the connection is closed (and
        /// writes the reason).
        pub fn bub_net_recv(out: *mut u8, cap: usize) -> i32;
        /// What the page is doing while the server starts (empty when done).
        pub fn bub_status(out: *mut u8, cap: usize) -> i32;
    }
}

/// Start the game server in the page (browser build only).
#[cfg(target_arch = "wasm32")]
pub fn start_page_server(level: &str, unlimited_lives: bool) -> Conn {
    unsafe { js::bub_server_start(level.as_ptr(), level.len(), if unlimited_lives { 1 } else { 0 }) };
    Conn::Page
}

/// What the page is doing while the game server starts.
pub fn page_status() -> String {
    #[cfg(target_arch = "wasm32")]
    {
        let mut buf = vec![0u8; 512];
        let n = unsafe { js::bub_status(buf.as_mut_ptr(), buf.len()) };
        if n > 0 {
            return String::from_utf8_lossy(&buf[..n as usize]).into_owned();
        }
    }
    String::new()
}

impl Conn {
    pub fn peer_addr(&self) -> std::io::Result<SocketAddr> {
        match self {
            Conn::Tcp(s) => s.peer_addr(),
            Conn::Page => Ok(SocketAddr::from(([127, 0, 0, 1], 0))),
        }
    }

    pub fn set_nonblocking(&self, on: bool) -> std::io::Result<()> {
        match self {
            Conn::Tcp(s) => s.set_nonblocking(on),
            Conn::Page => Ok(()),
        }
    }

    pub fn set_nodelay(&self) {
        if let Conn::Tcp(s) = self {
            let _ = s.set_nodelay(true);
        }
    }

    /// True if reads never block (the page's queue).
    pub fn is_page(&self) -> bool {
        matches!(self, Conn::Page)
    }
}

impl Read for Conn {
    fn read(&mut self, buf: &mut [u8]) -> std::io::Result<usize> {
        match self {
            Conn::Tcp(s) => s.read(buf),
            Conn::Page => {
                #[cfg(target_arch = "wasm32")]
                {
                    let n = unsafe { js::bub_net_recv(buf.as_mut_ptr(), buf.len()) };
                    if n > 0 {
                        return Ok(n as usize);
                    }
                    if n < 0 {
                        return Ok(0); // closed
                    }
                }
                Err(std::io::Error::new(ErrorKind::WouldBlock, "no data yet"))
            }
        }
    }
}

impl Write for Conn {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        match self {
            Conn::Tcp(s) => s.write(buf),
            Conn::Page => {
                #[cfg(target_arch = "wasm32")]
                unsafe {
                    js::bub_net_send(buf.as_ptr(), buf.len())
                };
                Ok(buf.len())
            }
        }
    }

    fn flush(&mut self) -> std::io::Result<()> {
        match self {
            Conn::Tcp(s) => s.flush(),
            Conn::Page => Ok(()),
        }
    }
}
