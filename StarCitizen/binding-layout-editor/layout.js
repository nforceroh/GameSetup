"use strict";

const Layout = (() => {
  const WIDTH = 3840;
  const HEIGHT = 2160;
  const IMAGE = "vkb-gladiator-dual.geometry.svg";
  const PADDING = 10;

  function validate(data) {
    if (!data || data.version !== 1 || data.image !== IMAGE ||
        !Array.isArray(data.viewBox) || data.viewBox.join(",") !== `0,0,${WIDTH},${HEIGHT}` ||
        !Number.isInteger(data.fontSize) || data.fontSize < 10 || data.fontSize > 60 ||
        !Array.isArray(data.boxes)) {
      throw new Error("Invalid layout version, image, viewBox, font size, or box list.");
    }
    const names = new Set();
    const boxes = data.boxes.map((box, index) => {
      if (!box || typeof box.control !== "string" || !box.control.trim() ||
          box.control !== box.control.trim() || names.has(box.control) ||
          ![box.x, box.y, box.width, box.height].every(Number.isFinite) ||
          box.x < 0 || box.y < 0 || box.width < 10 || box.height < 10 ||
          box.x + box.width > WIDTH || box.y + box.height > HEIGHT) {
        throw new Error(`Invalid or duplicate box at position ${index + 1}.`);
      }
      names.add(box.control);
      return { control: box.control, x: box.x, y: box.y, width: box.width, height: box.height };
    });
    return { version: 1, image: IMAGE, viewBox: [0, 0, WIDTH, HEIGHT], fontSize: data.fontSize, boxes };
  }

  function wrap(actions, width, height, fontSize, measure) {
    const available = width - PADDING * 2;
    const lineHeight = Math.ceil(fontSize * 1.25);
    const lines = [];
    let tooWide = available <= 0;
    for (const action of actions) {
      let line = "";
      for (const word of action.trim().split(/\s+/).filter(Boolean)) {
        const joined = line ? `${line} ${word}` : word;
        if (measure(joined) <= available) {
          line = joined;
          continue;
        }
        if (line) lines.push(line);
        line = "";
        for (const character of Array.from(word)) {
          if (line && measure(line + character) > available) {
            lines.push(line);
            line = "";
          }
          line += character;
          if (measure(line) > available) tooWide = true;
        }
      }
      if (line) lines.push(line);
    }
    return { lines, lineHeight, overflow: tooWide || PADDING * 2 + lines.length * lineHeight > height };
  }

  function legend(controls, names, fontSize, measure) {
    if (!names.length) return { columns: [[], []], height: 0 };
    const columnWidth = (WIDTH - 180) / 2;
    const columns = [[], []];
    const heights = [0, 0];
    for (const name of names) {
      const { lines, lineHeight, overflow } = wrap(
        controls[name], columnWidth, Infinity, fontSize, measure,
      );
      if (overflow) throw new Error(`Legend text for ${name} is too wide.`);
      const block = { name, lines, lineHeight, height: fontSize + 16 + lines.length * lineHeight + 20 };
      const column = heights[0] <= heights[1] ? 0 : 1;
      columns[column].push(block);
      heights[column] += block.height;
    }
    return { columns, height: Math.max(...heights) + 100 };
  }

  return { WIDTH, HEIGHT, IMAGE, PADDING, validate, wrap, legend };
})();

if (typeof module !== "undefined" && module.exports) module.exports = Layout;
