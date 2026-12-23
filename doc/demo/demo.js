// The controls and results of a capstone demo. The page supplies the controls in a
// <form>; their names are the arguments of the capstone's run() in demo.py.
"use strict";

(() => {
  const root = document.querySelector(".demo");
  const form = root.querySelector("form");
  const button = form.querySelector("button[type=submit]");
  const status = root.querySelector(".demo-status");
  const output = root.querySelector(".demo-output");
  const name = root.dataset.demo;
  let worker;

  // mdBook turns pages with the arrow keys and searches on "s": not while using the controls.
  root.addEventListener("keydown", (event) => event.stopPropagation());

  const element = (tag, parent, text) => {
    const node = document.createElement(tag);
    if (text !== undefined) node.textContent = text;
    parent.append(node);
    return node;
  };

  const figure = (title) => {
    const box = element("figure", output);
    element("figcaption", box, title);
    return box;
  };

  // Pixels are grey (one byte each) or red, green and blue (three). click names the two
  // controls that take the place clicked, as fractions from the top left corner.
  function image({ title, width, height, pixels, click, wide }) {
    const canvas = element("canvas", figure(title));
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    const data = context.createImageData(width, height);
    const bytes = atob(pixels);
    const channels = bytes.length / (width * height);
    for (let i = 0; i < width * height; i++) {
      const value = (c) => bytes.charCodeAt(channels * i + (channels === 3 ? c : 0));
      data.data.set([value(0), value(1), value(2), 255], 4 * i);
    }
    context.putImageData(data, 0, 0);
    if (wide) canvas.className = "demo-wide";
    if (click) {
      canvas.className = "demo-wide demo-map";
      canvas.addEventListener("click", (event) => {
        if (button.disabled) return;
        const box = canvas.getBoundingClientRect();
        form.elements[click[0]].value = ((event.clientX - box.left) / box.width).toFixed(3);
        form.elements[click[1]].value = ((event.clientY - box.top) / box.height).toFixed(3);
        form.requestSubmit();
      });
    }
  }

  function sound({ title, wav }) {
    const player = element("audio", figure(title));
    player.controls = true;
    player.src = `data:audio/wav;base64,${wav}`;
  }

  const COLOURS = ["#3b82c4", "#d9480f", "#2b8a3e"];

  // Series of equal length, drawn against their index.
  function lines({ title, series }) {
    const [width, height, left, edge] = [480, 180, 36, 8];
    const box = figure(title);
    const canvas = element("canvas", box);
    canvas.width = width;
    canvas.height = height;
    canvas.className = "demo-plot demo-wide";
    const context = canvas.getContext("2d");
    const all = series.flatMap((s) => s.data);
    const low = Math.floor(Math.min(0, ...all));
    const high = Math.ceil(Math.max(low + 1, ...all));
    const x = (i, n) => left + (i * (width - left - edge)) / Math.max(n - 1, 1);
    const y = (v) => height - edge - ((v - low) * (height - 2 * edge)) / (high - low);
    context.font = "11px sans-serif";
    for (const value of [low, (low + high) / 2, high]) {
      context.fillStyle = "#555";
      context.fillText(Number(value.toFixed(1)), 4, y(value) + 4);
      context.fillStyle = "#ddd";
      context.fillRect(left, y(value), width - left - edge, 1);
    }
    series.forEach(({ name, data }, k) => {
      context.strokeStyle = COLOURS[k];
      context.lineWidth = 1.5;
      context.beginPath();
      data.forEach((v, i) => context[i ? "lineTo" : "moveTo"](x(i, data.length), y(v)));
      context.stroke();
      const key = element("span", box, `— ${name} `);
      key.style.color = COLOURS[k];
    });
  }

  function points({ title, data, ideal }) {
    const size = 240;
    const canvas = element("canvas", figure(title));
    canvas.width = canvas.height = size;
    canvas.className = "demo-plot";
    const context = canvas.getContext("2d");
    const place = (v) => size / 2 + (v * size) / 3.2;
    const dot = ([x, y], radius, colour) => {
      context.fillStyle = colour;
      context.beginPath();
      context.arc(place(x), place(-y), radius, 0, 2 * Math.PI);
      context.fill();
    };
    data.forEach((p) => dot(p, 1.5, "#3b82c4"));
    ideal.forEach((p) => dot(p, 3, "#d9480f"));
  }

  function show(result) {
    output.replaceChildren();
    (result.audio ?? []).forEach(sound);
    (result.images ?? []).forEach(image);
    [result.points ?? []].flat().forEach(points); // one constellation or several
    (result.lines ?? []).forEach(lines);
    const list = element("dl", output);
    for (const [term, value] of result.facts ?? []) {
      element("dt", list, term);
      element("dd", list, value);
    }
  }

  const values = () =>
    Object.fromEntries(
      [...form.elements]
        .filter((control) => control.name)
        .map((control) => {
          if (control.type === "checkbox") return [control.name, control.checked];
          // Typed text stays text, even when it looks like a number.
          const number = control.type === "text" ? NaN : Number(control.value);
          return [control.name, Number.isNaN(number) ? control.value : number];
        })
    );

  // Each slider shows its value beside it.
  for (const slider of form.querySelectorAll("input[type=range]")) {
    const readout = slider.parentElement.querySelector("output");
    const update = () => (readout.textContent = slider.value);
    slider.addEventListener("input", update);
    update();
  }

  // A preset sets some controls, leaves the rest as the page opened, and runs.
  for (const preset of form.querySelectorAll("[data-preset]")) {
    preset.addEventListener("click", () => {
      if (button.disabled) return;
      form.reset();
      for (const [name, value] of Object.entries(JSON.parse(preset.dataset.preset))) {
        const control = form.elements[name];
        if (control.type === "checkbox") control.checked = value;
        else control.value = value;
      }
      for (const slider of form.querySelectorAll("input[type=range]")) {
        slider.dispatchEvent(new Event("input"));
      }
      form.requestSubmit();
    });
  }

  function fail(message) {
    status.textContent = `The demo could not run: ${message}`;
    button.disabled = false;
  }

  function startWorker() {
    worker = new Worker("demo/worker.js", { type: "module" });
    worker.onmessage = ({ data }) => {
      if (data.status !== undefined) status.textContent = data.status;
      // Loaded ahead of a run: say so, unless a run is already waiting.
      if (data.ready && !button.disabled) status.textContent = "Python is ready.";
      if (data.error) fail(data.error);
      if (data.result) {
        show(data.result);
        status.textContent = "Done.";
        button.disabled = false;
      }
    };
    worker.onerror = () => {
      worker = undefined;
      fail("Python could not be loaded. Check the connection and try again.");
    };
  }

  // Python takes a while to download, so start as soon as the reader turns to the controls.
  const warm = () => {
    if (worker) return;
    startWorker();
    worker.postMessage({ warm: true });
  };
  root.addEventListener("pointerdown", warm);
  root.addEventListener("focusin", warm);

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    button.disabled = true;
    if (!worker) startWorker();
    worker.postMessage({ demo: name, params: values() });
  });

  // Until the first run, show the result of the default settings, saved when the book was built.
  fetch(`demo/${name}.example.json`)
    .then((response) => (response.ok ? response.json() : Promise.reject()))
    .then((result) => {
      if (!output.hasChildNodes()) show(result);
    })
    .catch(() => {});
})();
