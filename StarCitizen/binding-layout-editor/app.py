#!/usr/bin/env python3
"""Serve a local editor for Star Citizen joystick chart layouts."""

import argparse
import json
import sys
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
BINDINGS = HERE.parent / "bindings"
sys.path.insert(0, str(BINDINGS))
from render_binding_chart import display_description, profile_entries


def load_bindings(profile, catalog):
    root = ET.parse(profile).getroot()
    catalog_data = json.loads(catalog.read_text(encoding="utf-8"))
    modes, groups = profile_entries(root, catalog_data)
    controls = {}
    for name, descriptions in sorted(groups.items()):
        raw = sorted(descriptions)
        labels = [display_description(description) for description in raw]
        controls[name] = [
            description if labels.count(label) > 1 else label
            for description, label in zip(raw, labels)
        ]
    return {
        "profile": profile.name,
        "version": catalog_data["version"],
        "mode": modes[0],
        "controls": controls,
    }


def make_handler(bindings):
    routes = {
        "/": (HERE / "index.html", "text/html; charset=utf-8"),
        "/layout.js": (HERE / "layout.js", "text/javascript; charset=utf-8"),
        "/editor.js": (HERE / "editor.js", "text/javascript; charset=utf-8"),
        "/editor.css": (HERE / "editor.css", "text/css; charset=utf-8"),
        "/chart.svg": (BINDINGS / "charts" / "vkb-gladiator-dual.geometry.svg", "image/svg+xml"),
    }
    data = json.dumps(bindings, ensure_ascii=False).encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/api/bindings":
                content, content_type = data, "application/json; charset=utf-8"
            elif path in routes:
                file, content_type = routes[path]
                try:
                    content = file.read_bytes()
                except OSError as error:
                    self.send_error(500, f"Could not read application file: {error}")
                    return
            else:
                self.send_error(404, "Not found")
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(content)

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Joystick Gobloon XML profile")
    parser.add_argument("catalog", type=Path, help="Matching Star Citizen action catalog JSON")
    parser.add_argument("--port", type=int, default=8765, help="Local port (default: 8765)")
    args = parser.parse_args()
    try:
        bindings = load_bindings(args.profile, args.catalog)
        with ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(bindings)) as server:
            print(f"Open http://127.0.0.1:{server.server_port}/ (Ctrl+C to stop)", flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    except (OSError, ET.ParseError, ValueError, KeyError) as error:
        parser.exit(1, f"binding-layout-editor: error: {error}\n")


if __name__ == "__main__":
    main()
