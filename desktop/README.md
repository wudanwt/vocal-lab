# Development desktop shell (Tauri 2)

Not a self-contained packaged installer. Requires the Python backend already running on 127.0.0.1:8765. No native IPC commands, no shell/filesystem plugin or global Tauri object exposed. Do not expose backend to LAN. The external WebView loads only the loopback studio; no embedded backend/sidecar or native audio driver yet.

Install platform prerequisites from https://v2.tauri.app/start/prerequisites/ (Rust, Node, Xcode CLI tools on macOS, C++ build tools/WebView2 on Windows).

From repository root in terminal 1:
```bash
python -m tools.launch_studio --no-browser
```
Terminal 2:
```bash
cd desktop
npm install
npm run tauri -- dev
```
Optional compilation check: `npm run tauri -- build --no-bundle`. Native install bundles intentionally disabled; do not distribute this prototype. macOS usage descriptions supplied for future bundling; WebView microphone/camera/Web MIDI support must be tested on actual OS and hardware. Browser studio remains the supported fallback.
