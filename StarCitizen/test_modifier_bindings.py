import csv
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from modifier_bindings import main, modifier_rows


PROFILE = """\
<profile app="Gobloon">
  <devices><device><device-id>left</device-id><device-name>Left stick</device-name></device></devices>
  <virtual-devices><joystick id="1" name="Virtual left"/></virtual-devices>
  <game-bindings><game id="star-citizen"><device output="vjoy:1" game-device="js1"/></game></game-bindings>
  <inputs>
    <input><device-id>left</device-id><input-type>button</input-type><input-id>1</input-id><mode>Modifier</mode>
      <action-configuration><root-action>button-root</root-action></action-configuration></input>
    <input><device-id>left</device-id><input-type>hat</input-type><input-id>1</input-id><mode>Modifier</mode>
      <action-configuration><root-action>hat-root</root-action></action-configuration></input>
    <input><device-id>left</device-id><input-type>button</input-type><input-id>2</input-id><mode>Modifier</mode>
      <action-configuration><root-action>empty-root</root-action></action-configuration></input>
    <input><device-id>left</device-id><input-type>button</input-type><input-id>3</input-id><mode>MM_SCM</mode>
      <action-configuration><root-action>empty-root</root-action></action-configuration></input>
  </inputs>
  <library>
    <action id="button-root" type="root"><actions><action-id>button</action-id></actions>
      <property><name>action-label</name><value>Trigger</value></property></action>
    <action id="button" type="map-to-vjoy">
      <property><name>vjoy-device-id</name><value>1</value></property>
      <property><name>vjoy-input-type</name><value>button</value></property>
      <property><name>vjoy-input-id</name><value>31</value></property></action>
    <action id="hat-root" type="root"><actions><action-id>hat</action-id></actions>
      <property><name>action-label</name><value>Root</value></property></action>
    <action id="hat" type="map-to-vjoy">
      <property><name>action-label</name><value>L-A1</value></property>
      <property><name>vjoy-device-id</name><value>1</value></property>
      <property><name>vjoy-input-type</name><value>hat</value></property>
      <property><name>vjoy-input-id</name><value>2</value></property></action>
    <action id="empty-root" type="root"><actions/>
      <property><name>action-label</name><value>Empty</value></property></action>
  </library>
</profile>
"""

GAME = """\
<ActionMaps><ActionProfiles>
  <options type="joystick" instance="1" Product="Virtual left  {guid}"/>
  <actionmap name="flight">
    <action name="first"><rebind input="js1_button31"/></action>
    <action name="second"><rebind input="js1_button31"/></action>
    <action name="up"><rebind input="js1_hat2_up"/></action>
  </actionmap>
</ActionProfiles></ActionMaps>
"""


class ModifierBindingsTests(unittest.TestCase):
    def test_explicit_bindings_hats_and_unassigned_controls(self):
        rows = modifier_rows(ET.fromstring(PROFILE), ET.fromstring(GAME))
        self.assertEqual(len(rows), 6)
        self.assertEqual(rows[0]["Star Citizen actions"], "flight/first | flight/second")
        self.assertEqual(rows[1]["Control"], "L-A1.up")
        self.assertEqual(rows[1]["Star Citizen actions"], "flight/up")
        self.assertEqual(rows[2]["Star Citizen actions"], "")
        self.assertEqual(rows[-1]["Gobloon action"], "No action")

    def test_missing_action_fails(self):
        with self.assertRaisesRegex(ValueError, "Missing action"):
            modifier_rows(ET.fromstring(PROFILE.replace("button</action-id>", "missing</action-id>")),
                          ET.fromstring(GAME))

    def test_cli_writes_spreadsheet_and_refuses_to_overwrite_input(self):
        with tempfile.TemporaryDirectory() as directory:
            profile = Path(directory) / "profile.xml"
            game = Path(directory) / "actionmaps.xml"
            output = Path(directory) / "out.csv"
            profile.write_text(PROFILE, encoding="utf-8")
            game.write_text(GAME, encoding="utf-8")
            self.assertEqual(main([str(profile), str(game), "-o", str(output)]), 0)
            with output.open(encoding="utf-8-sig", newline="") as file:
                self.assertEqual(len(list(csv.DictReader(file))), 6)
            self.assertEqual(main([str(profile), str(game), "-o", str(profile)]), 1)
            self.assertEqual(profile.read_text(encoding="utf-8"), PROFILE)


if __name__ == "__main__":
    unittest.main()
