"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const Layout = require("./layout.js");

function example() {
  return {
    version: 1,
    image: Layout.IMAGE,
    viewBox: [0, 0, Layout.WIDTH, Layout.HEIGHT],
    fontSize: 24,
    boxes: [{ control: "L-A3.up", x: 100, y: 200, width: 300, height: 100 }],
  };
}

test("layout round trip preserves control and image coordinates", () => {
  const data = example();
  assert.deepEqual(Layout.validate(JSON.parse(JSON.stringify(data))), data);
});

test("invalid, duplicate, and out-of-image boxes are rejected", () => {
  const data = example();
  data.boxes.push({ ...data.boxes[0] });
  assert.throws(() => Layout.validate(data), /duplicate/);
  data.boxes = [{ ...data.boxes[0], control: "R-A3.up", x: 3800 }];
  assert.throws(() => Layout.validate(data), /Invalid/);
  data.boxes = [{ ...data.boxes[0], x: NaN }];
  assert.throws(() => Layout.validate(data), /Invalid/);
  data.viewBox = [0, 0, 100, 100];
  assert.throws(() => Layout.validate(data), /viewBox/);
});

test("all actions wrap without truncation and overflow is reported", () => {
  const actions = ["Flight ready (Flight)", "Turret laser maximum (Turret)", "Superlongunbrokenaction"];
  const measure = (value) => Array.from(value).length * 10;
  const result = Layout.wrap(actions, 120, 400, 20, measure);
  assert.equal(result.lines.join("").replace(/\s/g, ""), actions.join("").replace(/\s/g, ""));
  assert.ok(result.lines.every((line) => measure(line) <= 100));
  assert.equal(result.overflow, false);
  assert.equal(Layout.wrap(actions, 120, 30, 20, measure).overflow, true);
  assert.equal(Layout.wrap(["X"], 21, 100, 20, measure).overflow, true);
});

test("legend includes every unplaced control and its actions", () => {
  const controls = { "L-A1.up": ["Flight (Flight)", "Turret (Turret)"], "R-AXIS-1": ["Yaw (Flight)"] };
  const result = Layout.legend(controls, Object.keys(controls), 24, (value) => value.length * 10);
  const blocks = result.columns.flat();
  assert.deepEqual(blocks.map((block) => block.name).sort(), Object.keys(controls).sort());
  assert.deepEqual(blocks.find((block) => block.name === "L-A1.up").lines, controls["L-A1.up"]);
  assert.ok(result.height > 100);
  assert.equal(Layout.legend(controls, [], 24, (value) => value.length).height, 0);
});
