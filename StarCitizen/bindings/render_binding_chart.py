#!/usr/bin/env python3
"""Render the MM_SCM bindings of a Gobloon Star Citizen profile as a PNG."""

import argparse
import json
import re
import subprocess
import sys
import textwrap
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from jg2csv import child_action_ids, element_properties, summarize_action

SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")
ET.register_namespace("serif", "http://www.serif.com/")

CONTROL = re.compile(
    r"(?:MAIN-TRIG-[LR](?:\.stage-[12])?|RAPID-TRIG-[LR](?:\.(?:up|down))?"
    r"|[LR]-(?:A[1-4]|B1|C1|D1|EN1|SW1|F[1-3]|T1)"
    r"(?:\.(?:up|down|left|right|press-in))?)"
)
AXIS_NAMES = {"1": "x", "2": "y", "3": "z", "4": "rx", "5": "ry", "6": "rz"}


def action_tree(action_id, actions, seen=None):
    seen = set() if seen is None else seen
    if action_id in seen:
        raise ValueError(f"Cycle in profile actions at {action_id}")
    action = actions.get(action_id)
    if action is None:
        raise ValueError(f"Profile references missing action {action_id}")
    yield action
    for container in ("actions", "short-actions", "long-actions"):
        for child in child_action_ids(action, container):
            yield from action_tree(child, actions, seen | {action_id})


def controls_from_profile(root, actions):
    controls = {}
    for node in root.findall("./inputs/input"):
        device = node.findtext("device-id")
        kind = node.findtext("input-type")
        number = node.findtext("input-id")
        mode = node.findtext("mode")
        action_id = node.findtext("./action-configuration/root-action")
        if not all((device, kind, number, mode, action_id)):
            raise ValueError("Profile input is missing its device, type, ID, mode or action")
        key = (device, kind, number)
        roots = controls.setdefault(key, {})
        if mode in roots:
            raise ValueError(f"Duplicate input {key} in mode {mode}")
        roots[mode] = action_id
    return controls


def control_name(key, mode_roots, actions, devices):
    names = []
    for root_id in mode_roots.values():
        for action in action_tree(root_id, actions):
            label = element_properties(action).get("action-label") or ""
            names.extend(CONTROL.findall(label))
    if names:
        return names[0]
    device, kind, number = key
    device_name = devices.get(device, device)
    side = "L" if device_name.endswith(" L") else "R" if device_name.endswith(" R") else device_name
    return f"{side}-{kind.upper()}-{number}"


def effective_root(mode, mode_roots, parents):
    seen = set()
    while mode:
        if mode in seen:
            raise ValueError(f"Cycle in profile mode inheritance at {mode}")
        seen.add(mode)
        if mode in mode_roots:
            return mode_roots[mode]
        mode = parents.get(mode)
    return None


def game_bindings(root, catalog):
    game = root.find("./game-bindings/game[@id='star-citizen']")
    if game is None:
        raise ValueError("Profile has no embedded Star Citizen game bindings")
    if game.get("version") != catalog["version"]:
        raise ValueError(f"Profile game version {game.get('version')} does not match catalog {catalog['version']}")
    descriptions = {a["id"]: a for a in catalog["actions"]}
    bindings = defaultdict(list)
    for bind in game.findall("bind"):
        action_id = bind.get("action")
        output = bind.get("output")
        if not action_id or not output:
            raise ValueError("Game binding is missing action or output")
        if action_id not in descriptions:
            raise ValueError(f"Game action is missing from catalog: {action_id}")
        action = descriptions[action_id]
        bindings[output].append(f"{action['name']} ({action['category']}; {action_id})")
    return bindings


def output_key(props, macro=False):
    device = props.get("vjoy-id" if macro else "vjoy-device-id")
    kind = props.get("input-type" if macro else "vjoy-input-type")
    number = props.get("input-id" if macro else "vjoy-input-id")
    if not all((device, kind, number)):
        raise ValueError("Virtual joystick mapping is missing its device, type or ID")
    if kind == "axis":
        if number not in AXIS_NAMES:
            raise ValueError(f"Unknown virtual joystick axis: {number}")
        number = AXIS_NAMES[number]
    return f"vjoy:{device}:{kind}:{number}"


def collect_entries(action_id, actions, bindings, anchor, qualifier="", seen=None):
    seen = set() if seen is None else seen
    if action_id in seen:
        raise ValueError(f"Cycle in profile actions at {action_id}")
    action = actions.get(action_id)
    if action is None:
        raise ValueError(f"Profile references missing action {action_id}")
    seen = seen | {action_id}
    kind = action.get("type")
    props = element_properties(action)
    entries = []

    def add_output(output, prefix):
        matching = [(key, descriptions) for key, descriptions in bindings.items()
                    if key == output or key.startswith(output + ":")]
        if not matching:
            entries.append((anchor, f"{prefix}{output} (no game action bound)"))
        for key, descriptions in matching:
            direction = key[len(output):].lstrip(":")
            position = f"{anchor}.{direction}" if direction else anchor
            for description in descriptions:
                entries.append((position, f"{prefix}{description}"))

    if kind == "map-to-vjoy":
        add_output(output_key(props), qualifier)
    elif kind == "macro":
        for macro in action.findall("./macro-action"):
            if macro.get("type") == "vjoy":
                macro_props = element_properties(macro)
                if macro_props.get("value") == "True":
                    add_output(output_key(macro_props, macro=True), qualifier + "Macro: ")
        summaries = summarize_action(action_id, actions)
        if any(m.get("type") == "key" for m in action.findall("./macro-action")):
            entries.extend((anchor, qualifier + summary) for summary in summaries)
    elif kind in ("change-mode", "map-to-mouse", "map-to-logical-device"):
        entries.extend((anchor, qualifier + text) for text in summarize_action(action_id, actions))
    elif kind not in ("root", "tempo", "smart-toggle", "description", "response-curve", "text-to-speech"):
        raise ValueError(f"Unsupported profile action type: {kind}")

    for container, prefix in (("actions", ""), ("short-actions", "Tap: "), ("long-actions", "Hold: ")):
        for child in child_action_ids(action, container):
            entries.extend(collect_entries(child, actions, bindings, anchor, qualifier + prefix, seen))
    return entries


def profile_entries(root, catalog):
    bindings = game_bindings(root, catalog)
    actions = {a.get("id"): a for a in root.findall("./library/action") if a.get("id")}
    modes = [m.text for m in root.findall("./modes/mode") if m.text]
    parents = {m.text: m.get("parent") for m in root.findall("./modes/mode") if m.text}
    devices = {d.findtext("device-id"): d.findtext("device-name") or ""
               for d in root.findall("./devices/device")}
    if "MM_SCM" not in modes:
        raise ValueError("Profile has no MM_SCM mode")
    modes = ["MM_SCM"]
    grouped = defaultdict(lambda: defaultdict(set))
    for key, roots in controls_from_profile(root, actions).items():
        root_id = effective_root("MM_SCM", roots, parents)
        if root_id is None:
            continue
        name = control_name(key, roots, actions, devices)
        if name == "L-D1":
            name = "MODIFIER-L"
        for anchor, description in collect_entries(root_id, actions, bindings, name):
            grouped[anchor][description].add("MM_SCM")
    return modes, grouped


def text(parent, x, y, value, **attributes):
    node = ET.SubElement(parent, f"{{{SVG}}}text", {"x": str(x), "y": str(y), **attributes})
    node.text = value
    return node


def display_description(description):
    name, separator, suffix = description.rpartition(" (")
    if separator and "; " in suffix and suffix.endswith(")"):
        category, _action_id = suffix[:-1].split("; ", 1)
        return f"{name} ({category})"
    return description


def chart_block(name, descriptions):
    labels = [display_description(description) for description in sorted(descriptions)]
    duplicates = {label for label in labels if labels.count(label) > 1}
    lines = []
    for description, label in zip(sorted(descriptions), labels):
        if label in duplicates:
            label = description
        lines.extend(textwrap.wrap(label, width=48, break_on_hyphens=False))
        lines.append("")
    return {"name": name, "lines": lines, "height": 42 + len(lines) * 26 + 18}


def split_columns(blocks):
    columns = ([], [])
    heights = [0, 0]
    for block in blocks:
        column = 0 if heights[0] <= heights[1] else 1
        columns[column].append(block)
        heights[column] += block["height"]
    return columns


def render(svg_path, anchors, modes, grouped, output):
    root = ET.parse(svg_path).getroot()
    if root.get("viewBox") != "0 0 3840 2160":
        raise ValueError("Unexpected SVG viewBox; chart anchors require 3840x2160")
    missing = sorted(name for name in grouped if name not in anchors)
    left = []
    right = []
    for name in sorted((name for name in grouped if name in anchors),
                       key=lambda name: (anchors[name]["y"], anchors[name]["x"], name)):
        block = chart_block(name, grouped[name])
        (left if anchors[name]["x"] < 1920 else right).append(block)

    left_columns = split_columns(left)
    right_columns = split_columns(right)
    for index, block in enumerate(left + right, 1):
        block["number"] = index
    side_columns = [left_columns[0], left_columns[1], right_columns[0], right_columns[1]]
    side_height = max((sum(block["height"] for block in column) for column in side_columns), default=0)
    chart_height = max(2160, side_height + 120)
    diagram_x = 1500
    diagram_y = (chart_height - 2160) / 2
    width = 6840
    legend_columns = split_columns([chart_block(name, grouped[name]) for name in missing])
    legend_height = max((sum(block["height"] for block in column) for column in legend_columns), default=0)
    height = chart_height + (legend_height + 120 if missing else 0)
    if height > 32767:
        raise ValueError(f"Chart is too tall to render ({height}px); reduce the profile size")
    original = list(root)
    for child in original:
        root.remove(child)
    root.set("viewBox", f"0 0 {width} {height}")
    root.set("width", str(width))
    root.set("height", str(height))
    ET.SubElement(root, f"{{{SVG}}}rect", {"width": str(width), "height": str(height), "fill": "#121414"})
    diagram = ET.SubElement(root, f"{{{SVG}}}g", {"transform": f"translate({diagram_x},{diagram_y})"})
    for child in original:
        diagram.append(child)

    connections = ET.SubElement(root, f"{{{SVG}}}g", {
        "fill": "none", "stroke": "#92a6b0", "stroke-width": "2", "opacity": "0.55",
    })
    panels = ET.SubElement(root, f"{{{SVG}}}g", {
        "font-family": "DejaVu Sans Mono, monospace", "font-size": "20",
    })
    text(panels, diagram_x + 60, diagram_y + 65, f"{', '.join(modes)} mode", fill="#ffffff",
         **{"font-family": "sans-serif", "font-size": "30", "font-weight": "bold"})

    def draw_block(block, x, y, block_width=700):
        ET.SubElement(panels, f"{{{SVG}}}rect", {
            "x": str(x), "y": str(y), "width": str(block_width),
            "height": str(block["height"] - 8), "rx": "6", "fill": "#1a2023",
        })
        heading = f'{block["number"]}. {block["name"]}' if "number" in block else block["name"]
        text(panels, x + 12, y + 28, heading, fill="#ffb231", **{"font-weight": "bold"})
        for index, line in enumerate(block["lines"]):
            if line:
                text(panels, x + 12, y + 55 + index * 26, line, fill="#ffffff")

    for column_index, blocks in enumerate(side_columns):
        x = (30, 770, 5380, 6120)[column_index]
        y = 60
        for block in blocks:
            anchor = anchors[block["name"]]
            start_x = x + 700 if column_index < 2 else x
            start_y = y + 22
            end_x = diagram_x + anchor["x"]
            end_y = diagram_y + anchor["y"]
            ET.SubElement(connections, f"{{{SVG}}}path", {
                "d": f"M {start_x} {start_y} L {end_x} {end_y}",
                "data-control": block["name"],
            })
            ET.SubElement(panels, f"{{{SVG}}}circle", {
                "cx": str(end_x), "cy": str(end_y), "r": "14",
                "fill": "#121414", "stroke": "#ffb231", "stroke-width": "2",
                "data-control": block["name"],
            })
            text(panels, end_x, end_y + 5, str(block["number"]), fill="#ffffff",
                 **{"font-size": "14", "text-anchor": "middle"})
            draw_block(block, x, y)
            y += block["height"]

    if missing:
        text(panels, 60, chart_height + 55, "Axes and other inputs without chart positions",
             fill="#ffffff", **{"font-family": "sans-serif", "font-size": "32"})
        for column, blocks in enumerate(legend_columns):
            x, y = 60 + column * 3380, chart_height + 90
            for block in blocks:
                draw_block(block, x, y)
                y += block["height"]
    subprocess.run(
        ["rsvg-convert", "--format=png", "--output", str(output)],
        input=ET.tostring(root, encoding="utf-8"),
        check=True,
    )
    return missing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path, help="Joystick Gobloon XML profile")
    parser.add_argument("catalog", type=Path, help="Star Citizen action catalog JSON")
    parser.add_argument("-o", "--output", type=Path, default=Path("binding-chart.png"))
    args = parser.parse_args()
    try:
        root = ET.parse(args.profile).getroot()
        catalog = json.loads(args.catalog.read_text(encoding="utf-8"))
        anchors = json.loads((HERE / "chart-anchors.json").read_text(encoding="utf-8"))
        modes, grouped = profile_entries(root, catalog)
        missing = render(HERE / "charts/vkb-gladiator-dual.geometry.svg", anchors, modes, grouped, args.output)
    except (OSError, ET.ParseError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"render_binding_chart: error: {error}\n")
    print(f"Wrote {args.output} with {len(grouped)} control groups in MM_SCM mode")
    if missing:
        print("Controls shown only in the legend (no chart anchor): " + ", ".join(missing), file=sys.stderr)


if __name__ == "__main__":
    main()
