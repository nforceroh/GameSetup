#!/usr/bin/env python3
"""Export Gobloon Modifier controls joined to Star Citizen action maps."""

from __future__ import annotations

import argparse
import csv
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from jg2csv import element_properties


FIELDS: tuple[str, ...] = (
    "Device", "Input type", "Input ID", "Control", "Gobloon action",
    "Game input", "Star Citizen actions",
)
DIRECTIONS = ("up", "down", "left", "right")


def action_tree(root_id: str, actions: dict[str, ET.Element]) -> list[ET.Element]:
    result: list[ET.Element] = []

    def visit(action_id: str, ancestors: set[str]) -> None:
        if action_id in ancestors:
            raise ValueError(f"Cycle in action references at {action_id}")
        if action_id not in actions:
            raise ValueError(f"Missing action {action_id}")
        action = actions[action_id]
        result.append(action)
        for container in ("actions", "short-actions", "long-actions"):
            for child in action.findall(f"./{container}/action-id"):
                if not child.text:
                    raise ValueError(f"Empty action reference in {action_id}")
                visit(child.text, ancestors | {action_id})

    visit(root_id, set())
    return result


def game_actions(root: ET.Element) -> dict[str, list[str]]:
    if root.tag != "ActionMaps" or root.find("./ActionProfiles") is None:
        raise ValueError("Expected a Star Citizen ActionMaps file")
    result: dict[str, list[str]] = {}
    for actionmap in root.findall(".//actionmap"):
        for action in actionmap.findall("./action"):
            for rebind in action.findall("./rebind"):
                game_input = rebind.get("input")
                if not game_input:
                    continue
                name = f"{actionmap.get('name')}/{action.get('name')}"
                names = result.setdefault(game_input, [])
                if name not in names:
                    names.append(name)
    return result


def modifier_rows(profile: ET.Element, game: ET.Element) -> list[dict[str, str]]:
    if profile.tag != "profile" or profile.get("app", "").lower() != "gobloon":
        raise ValueError("Expected a Joystick Gobloon profile")
    actions = {action.attrib["id"]: action for action in profile.findall("./library/action")}
    devices = {
        device.findtext("device-id"): device.findtext("device-name")
        for device in profile.findall("./devices/device")
    }
    game_nodes = profile.findall("./game-bindings/game[@id='star-citizen']")
    if len(game_nodes) != 1:
        raise ValueError("Expected exactly one star-citizen game-bindings section")
    assignments: dict[str, str] = {}
    for device in game_nodes[0].findall("./device"):
        output, game_device = device.get("output"), device.get("game-device")
        if not output or not game_device or output in assignments:
            raise ValueError("Invalid or duplicate virtual-to-game device assignment")
        assignments[output] = game_device
    bindings = game_actions(game)
    virtual_names = {
        f"vjoy:{joystick.get('id')}": joystick.get("name")
        for joystick in profile.findall("./virtual-devices/joystick")
    }
    game_names = {
        f"js{option.get('instance')}": (option.get("Product") or "").split("  {", 1)[0].strip()
        for option in game.findall(".//options[@type='joystick']")
    }
    for output, game_device in assignments.items():
        expected, actual = virtual_names.get(output), game_names.get(game_device)
        if not expected or not actual or expected != actual:
            print(
                f"modifier_bindings: warning: cannot confirm {output} -> {game_device} "
                f"device names (profile: {expected!r}, game: {actual!r})",
                file=sys.stderr,
            )
    rows: list[dict[str, str]] = []

    for input_node in profile.findall("./inputs/input"):
        if input_node.findtext("mode") != "Modifier":
            continue
        device_id = input_node.findtext("device-id")
        input_type = input_node.findtext("input-type")
        input_id = input_node.findtext("input-id")
        root_id = input_node.findtext("./action-configuration/root-action")
        if not device_id or not devices.get(device_id) or not input_type or not input_id or not root_id:
            raise ValueError("Modifier input has missing device, input, or root action")
        tree = action_tree(root_id, actions)
        labels = [element_properties(action).get("action-label") for action in tree]
        control = next((label for label in labels if label and label != "Root"), "")
        base = {
            "Device": devices[device_id] or device_id,
            "Input type": input_type,
            "Input ID": input_id,
            "Control": control,
        }
        produced = False
        for action in tree:
            kind = action.get("type")
            properties = element_properties(action)
            if kind == "map-to-vjoy":
                vjoy_id = properties.get("vjoy-device-id")
                target_type = properties.get("vjoy-input-type")
                target_id = properties.get("vjoy-input-id")
                game_device = assignments.get(f"vjoy:{vjoy_id}")
                if not vjoy_id or not target_id or not game_device:
                    raise ValueError(f"Missing virtual device assignment or target in {action.get('id')}")
                if target_type == "button":
                    targets = [(f"{game_device}_button{target_id}", "")]
                elif target_type == "hat":
                    targets = [
                        (f"{game_device}_hat{target_id}_{direction}", direction)
                        for direction in DIRECTIONS
                    ]
                else:
                    raise ValueError(f"Unsupported Modifier virtual input type: {target_type}")
                for game_input, direction in targets:
                    rows.append({
                        **base,
                        "Control": f"{control}.{direction}" if direction else control,
                        "Gobloon action": "map-to-vjoy",
                        "Game input": game_input,
                        "Star Citizen actions": " | ".join(bindings.get(game_input, [])),
                    })
                produced = True
            elif kind == "change-mode":
                targets = [
                    element_properties(target).get("name") or ""
                    for target in action.findall("./target-mode")
                ]
                rows.append({
                    **base,
                    "Gobloon action": f"change-mode ({properties.get('change-type')}): {', '.join(targets)}",
                    "Game input": "",
                    "Star Citizen actions": "",
                })
                produced = True
            elif kind not in ("root", "description"):
                raise ValueError(f"Unsupported Modifier action type: {kind}")
        if not produced:
            rows.append({**base, "Gobloon action": "No action", "Game input": "",
                         "Star Citizen actions": ""})

    if not rows:
        raise ValueError("No inputs found in Modifier mode")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Joystick Gobloon profile XML")
    parser.add_argument("actionmaps", type=Path, help="Star Citizen actionmaps.xml")
    parser.add_argument("-o", "--output", type=Path, help="CSV path (default: <profile>_modifier_bindings.csv)")
    args = parser.parse_args(argv)
    output = args.output or args.profile.with_name(f"{args.profile.stem}_modifier_bindings.csv")
    try:
        if output.resolve() in (args.profile.resolve(), args.actionmaps.resolve()):
            raise ValueError("Output must not overwrite an input XML file")
        rows = modifier_rows(ET.parse(args.profile).getroot(), ET.parse(args.actionmaps).getroot())
        with output.open("w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(rows)
    except (ET.ParseError, OSError, ValueError, KeyError) as error:
        print(f"modifier_bindings: error: {error}", file=sys.stderr)
        return 1
    print(f"Exported {len(rows)} Modifier rows to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
