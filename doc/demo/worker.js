// Runs a capstone's demo.py in Pyodide, off the page's thread.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

async function start() {
  postMessage({ status: "Loading Python…" });
  const python = await loadPyodide();
  postMessage({ status: "Loading NumPy…" });
  await python.loadPackage("numpy"); // no demo calls anything that needs SciPy
  const sources = await fetch("python.zip");
  if (!sources.ok) throw new Error(`python.zip: ${sources.status}`);
  python.unpackArchive(await sources.arrayBuffer(), "zip", { extractDir: "/waveguide" });
  python.runPython(`
import importlib, json, sys
sys.path += ["/waveguide/implementations", "/waveguide/capstone"]

def call(demo, params):
    return json.dumps(importlib.import_module(demo + ".demo").run(**json.loads(params)))
`);
  return python.globals.get("call");
}

let ready;

onmessage = async ({ data }) => {
  try {
    ready ??= start();
    const call = await ready;
    postMessage({ status: "Running…" });
    postMessage({ result: JSON.parse(call(data.demo, JSON.stringify(data.params))) });
  } catch (error) {
    ready = undefined; // so that the next click tries again, say after a lost connection
    postMessage({ error: String(error) });
  }
};
