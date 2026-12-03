"use strict";

(() => {
  const SVG_NS = "http://www.w3.org/2000/svg";
  const $ = (id) => document.getElementById(id);
  const chart = $("chart");
  const boxLayer = $("boxes");
  const controlInput = $("control");
  const fontInput = $("font-size");
  const status = $("status");
  const measureContext = document.createElement("canvas").getContext("2d");
  const background = new Image();
  let backgroundReady = false;
  let controls = null;
  let boxes = [];
  let selected = null;
  let drag = null;
  let dirty = false;
  let fontSize = 24;

  function message(value, error = false) {
    status.textContent = value;
    status.classList.toggle("error", error);
  }

  function element(name, attributes) {
    const node = document.createElementNS(SVG_NS, name);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    return node;
  }

  function layoutBox(box) {
    const actions = controls[box.control] || [];
    measureContext.font = `${fontInput.value}px sans-serif`;
    return Layout.wrap(actions, box.width, box.height, Number(fontInput.value),
      (value) => measureContext.measureText(value).width);
  }

  function showBindings(name) {
    const list = $("bindings");
    list.replaceChildren();
    const actions = controls[name];
    if (!name || !actions) {
      const item = document.createElement("li");
      item.textContent = name ? "No MM_SCM bindings found for this name." : "Select a control.";
      list.append(item);
      return;
    }
    for (const action of actions) {
      const item = document.createElement("li");
      item.textContent = action;
      list.append(item);
    }
  }

  function summary() {
    const overflow = boxes.filter((box) => layoutBox(box).overflow);
    const unknown = boxes.filter((box) => !controls[box.control]);
    const overlaps = boxes.filter((box) => boxes.some((other) =>
      box !== other && box.x < other.x + other.width && box.x + box.width > other.x &&
      box.y < other.y + other.height && box.y + box.height > other.y));
    const placed = new Set(boxes.map((box) => box.control));
    const unplaced = Object.keys(controls).filter((name) => !placed.has(name));
    return { overflow, unknown, overlaps, unplaced };
  }

  function render() {
    boxLayer.replaceChildren();
    const result = summary();
    for (const box of boxes) {
      const layout = layoutBox(box);
      const group = element("g", {
        "data-control": box.control,
        class: `${selected === box.control ? "selected " : ""}${layout.overflow || !controls[box.control] || result.overlaps.includes(box) ? "overflow" : ""}`,
      });
      group.append(element("rect", {
        x: box.x, y: box.y, width: box.width, height: box.height, class: "box-border",
      }));
      const label = element("text", { x: box.x, y: Math.max(22, box.y - 7), class: "box-label" });
      label.textContent = box.control;
      group.append(label);
      layout.lines.forEach((line, index) => {
        const node = element("text", {
          x: box.x + Layout.PADDING,
          y: box.y + Layout.PADDING + Number(fontInput.value) + index * layout.lineHeight,
          "font-size": fontInput.value,
          class: "preview-text",
        });
        node.textContent = line;
        group.append(node);
      });
      if (selected === box.control) {
        group.append(element("rect", {
          x: box.x + box.width - 16, y: box.y + box.height - 16,
          width: 16, height: 16, class: "handle", "data-handle": "resize",
        }));
      }
      boxLayer.append(group);
    }
    $("remove").disabled = !boxes.some((box) => box.control === selected);
    message(`${boxes.length} boxes · ${result.unplaced.length} profile controls in legend · ` +
      `${result.overflow.length} overflow · ${result.overlaps.length} overlapping · ${result.unknown.length} unknown`,
    Boolean(result.overflow.length || result.overlaps.length || result.unknown.length));
    showBindings(controlInput.value.trim());
  }

  function point(event) {
    const position = chart.createSVGPoint();
    position.x = event.clientX;
    position.y = event.clientY;
    const matrix = chart.getScreenCTM();
    if (!matrix) throw new Error("Chart coordinates are unavailable.");
    const transformed = position.matrixTransform(matrix.inverse());
    return {
      x: Math.max(0, Math.min(Layout.WIDTH, transformed.x)),
      y: Math.max(0, Math.min(Layout.HEIGHT, transformed.y)),
    };
  }

  function select(name) {
    selected = name;
    controlInput.value = name || "";
    render();
  }

  chart.addEventListener("pointerdown", (event) => {
    if (!controls || event.button !== 0 || drag) return;
    const target = event.target.closest("[data-control]");
    const start = point(event);
    if (target) {
      const name = target.dataset.control;
      const box = boxes.find((item) => item.control === name);
      select(name);
      drag = {
        kind: event.target.dataset.handle === "resize" ? "resize" : "move",
        box, start, before: { ...box }, pointerId: event.pointerId,
      };
    } else {
      const name = controlInput.value.trim();
      if (!name) {
        message("Choose or enter a control before drawing.", true);
        return;
      }
      if (boxes.some((box) => box.control === name)) {
        select(name);
        message(`${name} already has a box. Select it to move or resize it.`, true);
        return;
      }
      const box = { control: name, x: start.x, y: start.y, width: 0, height: 0 };
      boxes.push(box);
      selected = name;
      drag = { kind: "draw", box, start, pointerId: event.pointerId };
    }
    chart.setPointerCapture(event.pointerId);
    event.preventDefault();
    render();
  });

  chart.addEventListener("pointermove", (event) => {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const current = point(event);
    const { box, start } = drag;
    if (drag.kind === "draw") {
      box.x = Math.min(start.x, current.x);
      box.y = Math.min(start.y, current.y);
      box.width = Math.abs(start.x - current.x);
      box.height = Math.abs(start.y - current.y);
    } else if (drag.kind === "move") {
      box.x = Math.max(0, Math.min(Layout.WIDTH - box.width, drag.before.x + current.x - start.x));
      box.y = Math.max(0, Math.min(Layout.HEIGHT - box.height, drag.before.y + current.y - start.y));
    } else {
      box.width = Math.max(10, Math.min(Layout.WIDTH - box.x, drag.before.width + current.x - start.x));
      box.height = Math.max(10, Math.min(Layout.HEIGHT - box.y, drag.before.height + current.y - start.y));
    }
    render();
  });

  function finishDrag(event, cancelled) {
    if (!drag || event.pointerId !== drag.pointerId) return;
    const { box, kind, before } = drag;
    drag = null;
    if (cancelled || (kind === "draw" && (box.width < 10 || box.height < 10))) {
      if (kind === "draw") {
        boxes = boxes.filter((item) => item !== box);
        selected = null;
      } else {
        Object.assign(box, before);
      }
      render();
      message(cancelled ? "Drawing cancelled." : "Draw a box at least 10 × 10 image units.", true);
      return;
    }
    for (const key of ["x", "y", "width", "height"]) box[key] = Math.round(box[key] * 100) / 100;
    box.width = Math.min(box.width, Layout.WIDTH - box.x);
    box.height = Math.min(box.height, Layout.HEIGHT - box.y);
    dirty = true;
    render();
  }

  chart.addEventListener("pointerup", (event) => finishDrag(event, false));
  chart.addEventListener("pointercancel", (event) => finishDrag(event, true));

  controlInput.addEventListener("input", () => showBindings(controlInput.value.trim()));
  $("remove").addEventListener("click", () => {
    boxes = boxes.filter((box) => box.control !== selected);
    selected = null;
    dirty = true;
    render();
  });
  fontInput.addEventListener("change", () => {
    const value = Number(fontInput.value);
    if (!Number.isInteger(value) || value < 10 || value > 60) {
      fontInput.value = String(fontSize);
      message("Text size must be an integer from 10 to 60.", true);
      return;
    }
    fontSize = value;
    dirty = true;
    render();
  });
  $("zoom").addEventListener("input", (event) => {
    const value = Number(event.target.value);
    chart.style.width = `${Layout.WIDTH * value / 100}px`;
    $("zoom-value").textContent = `${value}%`;
  });

  function download(blob, name) {
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function currentLayout() {
    return Layout.validate({
      version: 1, image: Layout.IMAGE, viewBox: [0, 0, Layout.WIDTH, Layout.HEIGHT],
      fontSize: Number(fontInput.value), boxes,
    });
  }

  $("save").addEventListener("click", () => {
    try {
      const layout = currentLayout();
      download(new Blob([JSON.stringify(layout, null, 2) + "\n"], { type: "application/json" }), "binding-layout.json");
      dirty = false;
      message("Layout download started. Keep the JSON file to reopen it.");
    } catch (error) {
      message(error.message, true);
    }
  });

  $("load").addEventListener("change", async (event) => {
    const file = event.target.files[0];
    if (!file) return;
    if (dirty && !window.confirm("Discard unsaved layout changes and load this file?")) {
      event.target.value = "";
      return;
    }
    try {
      const layout = Layout.validate(JSON.parse(await file.text()));
      boxes = layout.boxes;
      fontInput.value = layout.fontSize;
      fontSize = layout.fontSize;
      selected = null;
      controlInput.value = "";
      dirty = false;
      render();
    } catch (error) {
      message(`Could not load layout: ${error.message}`, true);
    }
    event.target.value = "";
  });

  $("export").addEventListener("click", () => {
    try {
      currentLayout();
      const { overflow, unknown, overlaps, unplaced } = summary();
      if (!backgroundReady) throw new Error("The SVG image has not loaded.");
      if (!boxes.length) throw new Error("Draw at least one box before exporting.");
      if (overflow.length || unknown.length || overlaps.length) {
        throw new Error(`Fix ${overflow.length} overflowing, ${overlaps.length} overlapping and ${unknown.length} unknown boxes before exporting.`);
      }
      measureContext.font = `${fontInput.value}px sans-serif`;
      const legend = Layout.legend(controls, unplaced, Number(fontInput.value),
        (value) => measureContext.measureText(value).width);
      if (Layout.HEIGHT + legend.height > 32767) throw new Error("The legend is too tall to export.");
      const canvas = document.createElement("canvas");
      canvas.width = Layout.WIDTH;
      canvas.height = Layout.HEIGHT + legend.height;
      const context = canvas.getContext("2d");
      context.fillStyle = "#121414";
      context.fillRect(0, 0, canvas.width, canvas.height);
      context.drawImage(background, 0, 0, Layout.WIDTH, Layout.HEIGHT);
      context.font = `${fontInput.value}px sans-serif`;
      context.fillStyle = "#fff";
      context.strokeStyle = "#101417";
      context.lineWidth = 3;
      for (const box of boxes) {
        const result = layoutBox(box);
        result.lines.forEach((line, index) => {
          const x = box.x + Layout.PADDING;
          const y = box.y + Layout.PADDING + Number(fontInput.value) + index * result.lineHeight;
          context.strokeText(line, x, y);
          context.fillText(line, x, y);
        });
      }
      if (unplaced.length) {
        context.lineWidth = 0;
        context.font = "bold 30px sans-serif";
        context.fillStyle = "#fff";
        context.fillText("Controls not placed on the chart", 60, Layout.HEIGHT + 50);
        for (const [index, column] of legend.columns.entries()) {
          const x = 60 + index * ((Layout.WIDTH - 180) / 2 + 60);
          let y = Layout.HEIGHT + 90;
          for (const block of column) {
            context.font = `bold ${fontInput.value}px sans-serif`;
            context.fillStyle = "#ffb231";
            context.fillText(block.name, x, y);
            y += Number(fontInput.value) + 16;
            context.font = `${fontInput.value}px sans-serif`;
            context.fillStyle = "#fff";
            for (const line of block.lines) {
              context.fillText(line, x, y);
              y += block.lineHeight;
            }
            y += 20;
          }
        }
      }
      canvas.toBlob((blob) => {
        if (!blob) {
          message("PNG generation failed.", true);
          return;
        }
        download(blob, "binding-chart.png");
        message(`PNG download started. ${unplaced.length} controls are in the legend.`);
      }, "image/png");
    } catch (error) {
      message(error.message, true);
    }
  });

  window.addEventListener("beforeunload", (event) => {
    if (dirty) {
      event.preventDefault();
      event.returnValue = true;
    }
  });
  background.onload = () => { backgroundReady = true; };
  background.onerror = () => message("Could not load the source SVG.", true);
  background.src = "/chart.svg";
  fetch("/api/bindings")
    .then((response) => {
      if (!response.ok) throw new Error(`Profile request failed (${response.status}).`);
      return response.json();
    })
    .then((data) => {
      controls = Object.assign(Object.create(null), data.controls);
      $("profile").textContent = `${data.profile} · Star Citizen ${data.version} · ${data.mode}`;
      for (const name of Object.keys(controls)) {
        const option = document.createElement("option");
        option.value = name;
        $("controls").append(option);
      }
      for (const id of ["control", "font-size", "zoom", "save", "export"]) $(id).disabled = false;
      chart.style.width = `${Layout.WIDTH * Number($("zoom").value) / 100}px`;
      render();
    })
    .catch((error) => message(`Could not load profile: ${error.message}`, true));
})();
