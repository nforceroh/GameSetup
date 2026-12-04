import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch

import render_binding_chart as chart


class ProfileEntriesTests(unittest.TestCase):
    def setUp(self):
        self.root = ET.fromstring("""
            <profile>
              <modes><mode>MM_SCM</mode><mode parent="MM_SCM">Flight</mode><mode>Modifier</mode></modes>
              <devices><device><device-id>left</device-id><device-name>Stick L</device-name></device></devices>
              <inputs>
                <input><device-id>left</device-id><input-type>hat</input-type><input-id>1</input-id>
                  <mode>MM_SCM</mode><action-configuration><root-action>hat</root-action></action-configuration></input>
                <input><device-id>left</device-id><input-type>button</input-type><input-id>2</input-id>
                  <mode>MM_SCM</mode><action-configuration><root-action>tempo</root-action></action-configuration></input>
                <input><device-id>left</device-id><input-type>button</input-type><input-id>2</input-id>
                  <mode>Modifier</mode><action-configuration><root-action>modifier</root-action></action-configuration></input>
              </inputs>
              <library>
                <action id="hat" type="map-to-vjoy">
                  <property><name>action-label</name><value>L-A1</value></property>
                  <property><name>vjoy-device-id</name><value>1</value></property>
                  <property><name>vjoy-input-type</name><value>hat</value></property>
                  <property><name>vjoy-input-id</name><value>1</value></property>
                </action>
                <action id="tempo" type="tempo">
                  <property><name>action-label</name><value>L-A2</value></property>
                  <short-actions><action-id>tap</action-id></short-actions>
                </action>
                <action id="tap" type="map-to-vjoy">
                  <property><name>vjoy-device-id</name><value>1</value></property>
                  <property><name>vjoy-input-type</name><value>button</value></property>
                  <property><name>vjoy-input-id</name><value>3</value></property>
                </action>
                <action id="modifier" type="map-to-vjoy">
                  <property><name>vjoy-device-id</name><value>1</value></property>
                  <property><name>vjoy-input-type</name><value>button</value></property>
                  <property><name>vjoy-input-id</name><value>33</value></property>
                </action>
              </library>
              <game-bindings><game id="star-citizen" version="4.10">
                <bind action="flight/up" output="vjoy:1:hat:1:up"/>
                <bind action="flight/fire" output="vjoy:1:button:3"/>
                <bind action="flight/shield" output="vjoy:1:button:33"/>
              </game></game-bindings>
            </profile>
        """)
        self.catalog = {
            "version": "4.10",
            "actions": [
                {"id": "flight/up", "name": "Up", "category": "Flight"},
                {"id": "flight/fire", "name": "Fire", "category": "Combat"},
                {"id": "flight/shield", "name": "Shield", "category": "Combat"},
            ],
        }

    def test_only_scm_actions_are_included(self):
        modes, entries = chart.profile_entries(self.root, self.catalog)
        self.assertEqual(modes, ["MM_SCM"])
        self.assertEqual(entries["L-A1.up"], {"Up (Flight; flight/up)": {"MM_SCM"}})
        self.assertEqual(entries["L-A2"], {"Tap: Fire (Combat; flight/fire)": {"MM_SCM"}})

    def test_missing_scm_mode_is_reported(self):
        self.root.find("./modes/mode").text = "Other"
        with self.assertRaisesRegex(ValueError, "MM_SCM"):
            chart.profile_entries(self.root, self.catalog)

    def test_scm_inherits_parent_bindings(self):
        modes = self.root.find("./modes")
        modes.insert(0, ET.fromstring("<mode>Base</mode>"))
        modes.find("./mode[.='MM_SCM']").set("parent", "Base")
        for node in self.root.findall("./inputs/input/mode"):
            if node.text == "MM_SCM":
                node.text = "Base"
        _, entries = chart.profile_entries(self.root, self.catalog)
        self.assertEqual(entries["L-A2"], {"Tap: Fire (Combat; flight/fire)": {"MM_SCM"}})

    def test_catalog_version_and_missing_action_are_reported(self):
        self.catalog["version"] = "5.0"
        with self.assertRaisesRegex(ValueError, "does not match"):
            chart.profile_entries(self.root, self.catalog)
        self.catalog["version"] = "4.10"
        self.catalog["actions"].pop()
        with self.assertRaisesRegex(ValueError, "flight/shield"):
            chart.profile_entries(self.root, self.catalog)

    def test_numeric_axis_mapping_and_macro_press(self):
        axis = {"vjoy-device-id": "2", "vjoy-input-type": "axis", "vjoy-input-id": "6"}
        self.assertEqual(chart.output_key(axis), "vjoy:2:axis:rz")
        action = ET.fromstring("""
            <action id="macro" type="macro">
              <macro-action type="vjoy"><property><name>vjoy-id</name><value>1</value></property>
                <property><name>input-type</name><value>button</value></property>
                <property><name>input-id</name><value>3</value></property>
                <property><name>value</name><value>True</value></property></macro-action>
              <macro-action type="vjoy"><property><name>vjoy-id</name><value>1</value></property>
                <property><name>input-type</name><value>button</value></property>
                <property><name>input-id</name><value>3</value></property>
                <property><name>value</name><value>False</value></property></macro-action>
            </action>
        """)
        entries = chart.collect_entries("macro", {"macro": action}, {"vjoy:1:button:3": ["Fire"]}, "L-A2")
        self.assertEqual(entries, [("L-A2", "Macro: Fire")])


class ChartLayoutTests(unittest.TestCase):
    def test_all_actions_are_rendered_with_context_and_a_control_connection(self):
        descriptions = {
            "First action (Flight; flight/first)": {"MM_SCM"},
            "Second action (Turret; turret/second)": {"MM_SCM"},
            "Third action (Flight; flight/third)": {"MM_SCM"},
        }
        grouped = {"L-A1.up": descriptions, "L-AXIS-1": {"Axis action (Flight; flight/axis)": {"MM_SCM"}}}
        anchors = {"L-A1.up": {"x": 1000, "y": 500}}
        with tempfile.TemporaryDirectory() as directory:
            svg = Path(directory) / "source.svg"
            original = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 3840 2160"><rect width="1" height="1"/></svg>'
            svg.write_bytes(original)
            with patch.object(chart.subprocess, "run") as run:
                missing = chart.render(svg, anchors, ["MM_SCM"], grouped, Path(directory) / "out.png")
            rendered = ET.fromstring(run.call_args.kwargs["input"])
            self.assertEqual(svg.read_bytes(), original)
        texts = [node.text for node in rendered.iter(f"{{{chart.SVG}}}text")]
        self.assertIn("First action (Flight)", texts)
        self.assertIn("Second action (Turret)", texts)
        self.assertIn("Third action (Flight)", texts)
        self.assertIn("Axis action (Flight)", texts)
        self.assertEqual(missing, ["L-AXIS-1"])
        self.assertEqual(
            [node.get("data-control") for node in rendered.iter(f"{{{chart.SVG}}}path")],
            ["L-A1.up"],
        )
        self.assertIn("1. L-A1.up", texts)
        self.assertEqual(
            [node.get("data-control") for node in rendered.iter(f"{{{chart.SVG}}}circle")],
            ["L-A1.up"],
        )

    def test_long_actions_wrap_without_truncation(self):
        description = "A long action name " * 8 + "(Flight; flight/action)"
        block = chart.chart_block("L-A1", [description])
        self.assertEqual(" ".join(line for line in block["lines"] if line), chart.display_description(description))


if __name__ == "__main__":
    unittest.main()
