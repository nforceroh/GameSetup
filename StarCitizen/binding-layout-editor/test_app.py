import json
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import urlopen

import app


class EditorTests(unittest.TestCase):
    def test_profile_actions_are_available_to_the_editor(self):
        profile = """<profile>
            <modes><mode>MM_SCM</mode></modes>
            <devices><device><device-id>left</device-id><device-name>Stick L</device-name></device></devices>
            <inputs><input><device-id>left</device-id><input-type>button</input-type><input-id>3</input-id>
              <mode>MM_SCM</mode><action-configuration><root-action>root</root-action></action-configuration></input></inputs>
            <library><action id="root" type="map-to-vjoy">
              <property><name>action-label</name><value>L-A2</value></property>
              <property><name>vjoy-device-id</name><value>1</value></property>
              <property><name>vjoy-input-type</name><value>button</value></property>
              <property><name>vjoy-input-id</name><value>3</value></property>
            </action></library>
            <game-bindings><game id="star-citizen" version="4.10">
              <bind action="flight/fire" output="vjoy:1:button:3"/>
            </game></game-bindings>
        </profile>"""
        catalog = {"version": "4.10", "actions": [
            {"id": "flight/fire", "name": "Fire", "category": "Flight"},
        ]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / "profile.xml").write_text(profile, encoding="utf-8")
            (path / "catalog.json").write_text(json.dumps(catalog), encoding="utf-8")
            data = app.load_bindings(path / "profile.xml", path / "catalog.json")
        self.assertEqual(data["mode"], "MM_SCM")
        self.assertEqual(data["controls"]["L-A2"], ["Fire (Flight)"])

    def test_server_exposes_only_application_resources(self):
        data = {"mode": "MM_SCM", "controls": {"L-A2": ["Fire (Flight)"]}}
        with ThreadingHTTPServer(("127.0.0.1", 0), app.make_handler(data)) as server:
            worker = threading.Thread(target=server.serve_forever)
            worker.start()
            try:
                address = f"http://127.0.0.1:{server.server_port}"
                with urlopen(address + "/api/bindings") as response:
                    self.assertEqual(json.load(response), data)
                with urlopen(address + "/chart.svg") as response:
                    self.assertEqual(response.headers.get_content_type(), "image/svg+xml")
                    self.assertIn(b"<svg", response.read()[:500])
                with urlopen(address + "/layout.js") as response:
                    self.assertEqual(response.headers.get_content_type(), "text/javascript")
                    response.read()
                with self.assertRaises(HTTPError) as error:
                    urlopen(address + "/../README.md")
                self.assertEqual(error.exception.code, 404)
                error.exception.close()
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
