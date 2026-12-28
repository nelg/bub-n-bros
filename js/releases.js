// The files of the current release.  To publish a new release, change
// VERSION and the file list (name: size in bytes, as on the release page).

const VERSION = "2.6.0";
const RELEASE_PAGE = "https://github.com/nelg/bub-n-bros/releases/tag/v" + VERSION;
const DOWNLOAD_BASE = "https://github.com/nelg/bub-n-bros/releases/download/v" + VERSION + "/";

const RELEASE_FILES = {
  "bubbros-portable-2.6.0-1-omv2590.znver1.openmandriva.rpm": 24986062,
  "bubbros-portable-2.6.0-1-x86_64.pkg.tar.zst": 24515132,
  "bubbros-portable-2.6.0-1.fc45.x86_64.fedora.rpm": 24580950,
  "bubbros-portable-aarch64-apple-darwin.tar.gz": 23467877,
  "bubbros-portable-x86_64-apple-darwin.tar.gz": 23777379,
  "bubbros-portable-x86_64-pc-windows-msvc.zip": 23580401,
  "bubbros-portable-x86_64-unknown-linux-gnu.tar.gz": 37960508,
  "bubbros-portable_2.6.0-1_amd64-debian-trixie.deb": 22171348,
  "bubbros-portable_2.6.0-1_amd64-ubuntu-24.04.deb": 21319972,
  "bubbros-server-portable-2.6.0-1-omv2590.znver1.openmandriva.rpm": 24981468,
  "bubbros-server-portable-2.6.0-1-x86_64.pkg.tar.zst": 24507235,
  "bubbros-server-portable-2.6.0-1.fc45.x86_64.fedora.rpm": 24579727,
  "bubbros-server-portable-aarch64-apple-darwin.tar.gz": 22688339,
  "bubbros-server-portable-x86_64-apple-darwin.tar.gz": 23137691,
  "bubbros-server-portable-x86_64-pc-windows-msvc.zip": 23000862,
  "bubbros-server-portable-x86_64-unknown-linux-gnu.tar.gz": 37297177,
  "bubbros-server-portable_2.6.0-1_amd64-debian-trixie.deb": 22166936,
  "bubbros-server-portable_2.6.0-1_amd64-ubuntu-24.04.deb": 21316054,
  "bubbros-python-2.6.0-1-omv2590.znver1.openmandriva.rpm": 10890639,
  "bubbros-python-2.6.0-1-x86_64.pkg.tar.zst": 13743165,
  "bubbros-python-2.6.0-1.fc45.x86_64.fedora.rpm": 10929395,
  "bubbros-python-2.6.0.tar.gz": 12872853,
  "bubbros-python-2.6.0.zip": 12944906,
  "bubbros-python_2.6.0-1_amd64-debian-trixie.deb": 9954824,
  "bubbros-python_2.6.0-1_amd64-ubuntu-24.04.deb": 10543334,
  "bubbros-web-2.6.0.zip": 11880248,
  "bubbros-python-dbgsym_2.6.0-1_amd64-debian-trixie.deb": 39200,
  "bubbros-python-debuginfo-2.6.0-1-omv2590.znver1.openmandriva.rpm": 39712,
  "bubbros-python-debuginfo-2.6.0-1.fc45.x86_64.fedora.rpm": 3699450,
  "bubbros-python-debugsource-2.6.0-1-omv2590.znver1.openmandriva.rpm": 17078,
  "bubbros-python-debugsource-2.6.0-1.fc45.x86_64.fedora.rpm": 52550,
};

// What each kind of file is, for the table.
const KINDS = {
  "portable": "Portable: the Rust client with the game server built in. One program, no Python needed. Plays alone or joins games.",
  "server-portable": "Portable server: the game server with its own Python inside, for hosting games others join. Linux packages also include the Rust client.",
  "python": "Python: the game for your own Python 3 (needs pygame). Server, web launcher and Python clients; the Linux packages add the Rust client.",
  "web": "Web: the Rust client for web browsers, with the game server running in the page. Unzip and serve from any web server (it is also on this site: Play in your browser).",
  "debug": "Debugging information for the python package. Not needed to play.",
};

const SYSTEMS = {
  "windows": "Windows (64-bit)",
  "macos-arm": "macOS, Apple Silicon (M1 and newer)",
  "macos-intel": "macOS, Intel",
  "linux-generic": "Linux, any distribution (x86-64)",
  "ubuntu": "Ubuntu 24.04 and newer",
  "debian": "Debian 13 (trixie)",
  "fedora": "Fedora",
  "openmandriva": "OpenMandriva",
  "arch": "Arch Linux",
  "browser": "Web browsers (needs a web server)",
  "any": "Any system with Python 3 and pygame",
};

function describeFile(name) {
  let kind = "python";
  if (/-(dbgsym|debuginfo|debugsource)/.test(name)) kind = "debug";
  else if (name.startsWith("bubbros-web")) kind = "web";
  else if (name.startsWith("bubbros-server-portable")) kind = "server-portable";
  else if (name.startsWith("bubbros-portable")) kind = "portable";
  let system = "any", format = "";
  if (name.includes("windows")) { system = "windows"; format = "Zip archive"; }
  else if (name.includes("aarch64-apple-darwin")) { system = "macos-arm"; format = "tar.gz archive"; }
  else if (name.includes("x86_64-apple-darwin")) { system = "macos-intel"; format = "tar.gz archive"; }
  else if (name.includes("linux-gnu")) { system = "linux-generic"; format = "tar.gz archive"; }
  else if (name.includes("ubuntu")) { system = "ubuntu"; format = "Debian package (.deb)"; }
  else if (name.includes("debian")) { system = "debian"; format = "Debian package (.deb)"; }
  else if (name.includes("fedora")) { system = "fedora"; format = "RPM package"; }
  else if (name.includes("openmandriva")) { system = "openmandriva"; format = "RPM package"; }
  else if (name.endsWith(".pkg.tar.zst")) { system = "arch"; format = "Arch Linux package"; }
  else if (kind == "web") { system = "browser"; format = "Zip archive"; }
  else if (name.endsWith(".zip")) { format = "Zip archive (best for Windows)"; }
  else if (name.endsWith(".tar.gz")) { format = "tar.gz archive (macOS, Linux)"; }
  return { kind, system, format };
}

function humanSize(bytes) {
  if (bytes >= 1e6) return (bytes / 1e6).toFixed(1) + " MB";
  return Math.max(1, Math.round(bytes / 1e3)) + " kB";
}
