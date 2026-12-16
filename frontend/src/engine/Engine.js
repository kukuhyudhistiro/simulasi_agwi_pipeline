// Engine interface: run(op, payload) -> Promise<result>, ops and result shape as in
// docs/03_API_CONTRACT.md. Both engines execute agwi.api.dispatch in Python.
import { createPyodideEngine } from './pyodideEngine.js'
import { createHttpEngine } from './httpEngine.js'

export function createEngine() {
  // VITE_API_URL set -> FastAPI backend (optional); otherwise Pyodide in the browser.
  const api = import.meta.env.VITE_API_URL
  return api ? createHttpEngine(api) : createPyodideEngine()
}
