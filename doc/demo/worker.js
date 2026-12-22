// Runs a capstone's demo.py in Pyodide, off the page's thread.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

async function start() {
  postMessage({ status: "Loading Python (step 1 of 3)…" });
  const python = await loadPyodide();
  postMessage({ status: "Loading NumPy (step 2 of 3)…" });
  await python.loadPackage("numpy"); // no demo calls anything that needs SciPy
  postMessage({ status: "Loading the demo (step 3 of 3)…" });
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
    if (data.warm) return postMessage({ ready: true });
    postMessage({ status: "Running…" });
    postMessage({ result: JSON.parse(call(data.demo, JSON.stringify(data.params))) });
  } catch (error) {
    ready = undefined; // so that the next click tries again, say after a lost connection
    // Nobody asked for a result yet, so a failed early load is left for the Run button to report.
    postMessage(data.warm ? { status: "Python did not load. Run tries again." } : { error: String(error) });
  }
};
