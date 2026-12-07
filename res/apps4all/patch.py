"""Bake the APPS4ALL server settings into the RustDesk client before it is compiled.

Run from the repo root, after checkout with submodules:  python3 res/apps4all/patch.py

- The built-in server and key become ours (no settings for the customer to type).
- OVERWRITE_SETTINGS is checked before the user's own settings, so these values cannot be
  changed from the app: WebSocket on (through the Cloudflare tunnel, port 443 only), our
  ID/relay/API server, and no update checks (an update would install stock RustDesk,
  which uses the public servers).
"""

import pathlib
import re
import sys

HOST = "rd.apps4all.net"
KEY = "vgvNNt7iKiSoMRSd2mQMkmirkzy7z30T0HjgWui2bfk="

OVERWRITE = {
    "custom-rendezvous-server": HOST,
    "relay-server": HOST,
    # An https API server is what makes the client use wss:// (see check_ws in websocket.rs)
    "api-server": f"https://{HOST}",
    "key": KEY,
    "allow-websocket": "Y",
    "allow-auto-update": "N",
    "enable-check-update": "N",
}

path = pathlib.Path("libs/hbb_common/src/config.rs")
src = path.read_text(encoding="utf-8")

entries = ", ".join(f'("{k}".to_owned(), "{v}".to_owned())' for k, v in OVERWRITE.items())
replacements = [
    (r'pub const RENDEZVOUS_SERVERS: &\[&str\] = &\[[^\]]*\];', f'pub const RENDEZVOUS_SERVERS: &[&str] = &["{HOST}"];'),
    (r'pub const RS_PUB_KEY: &str = "[^"]*";', f'pub const RS_PUB_KEY: &str = "{KEY}";'),
    (
        r"pub static ref OVERWRITE_SETTINGS: RwLock<HashMap<String, String>> = Default::default\(\);",
        f"pub static ref OVERWRITE_SETTINGS: RwLock<HashMap<String, String>> = RwLock::new(HashMap::from([{entries}]));",
    ),
]

for pattern, new in replacements:
    src, count = re.subn(pattern, lambda _m, new=new: new, src)
    if count != 1:
        sys.exit(f"apps4all patch: expected one match for {pattern!r}, found {count}")

path.write_text(src, encoding="utf-8")
print(f"apps4all patch applied: {HOST}, websocket on, updates off")
