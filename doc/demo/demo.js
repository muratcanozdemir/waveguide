// The controls and results of a capstone demo. The page supplies the controls in a
// <form>; their names are the arguments of the capstone's run() in demo.py.
"use strict";

(() => {
  const root = document.querySelector(".demo");
  const form = root.querySelector("form");
  const button = form.querySelector("button");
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

  function image({ title, width, height, pixels }) {
    const canvas = element("canvas", figure(title));
    canvas.width = width;
    canvas.height = height;
    const context = canvas.getContext("2d");
    const data = context.createImageData(width, height);
    const grey = atob(pixels);
    for (let i = 0; i < grey.length; i++) {
      const value = grey.charCodeAt(i);
      data.data.set([value, value, value, 255], 4 * i);
    }
    context.putImageData(data, 0, 0);
  }

  function sound({ title, wav }) {
    const player = element("audio", figure(title));
    player.controls = true;
    player.src = `data:audio/wav;base64,${wav}`;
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
    if (result.points) points(result.points);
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

  function fail(message) {
    status.textContent = `The demo could not run: ${message}`;
    button.disabled = false;
  }

  function startWorker() {
    worker = new Worker("demo/worker.js", { type: "module" });
    worker.onmessage = ({ data }) => {
      if (data.status) status.textContent = data.status;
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
