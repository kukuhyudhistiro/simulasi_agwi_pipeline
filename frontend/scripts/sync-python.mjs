// Copy the Python sources the browser runs (python/lga, python/agwi and the
// vendored python/phasepack) into
// public/py/, together with a manifest the Pyodide worker uses to write them into
// its virtual file system. The same files are shown by the Code panel, so the code
// on screen is the code that runs.
import { cpSync, mkdirSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs'
import { dirname, join, relative } from 'node:path'
import { fileURLToPath } from 'node:url'

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..')
const src = join(root, 'python')
const dest = join(root, 'frontend', 'public', 'py')
const PACKAGES = ['lga', 'agwi', 'phasepack']

rmSync(dest, { recursive: true, force: true })
mkdirSync(dest, { recursive: true })
const files = []
const walk = (dir) => {
  for (const name of readdirSync(dir)) {
    const p = join(dir, name)
    if (statSync(p).isDirectory()) { if (name !== '__pycache__') walk(p) }
    else if (name.endsWith('.py') || name === 'VENDOR.json') files.push(relative(src, p))
  }
}
for (const pkg of PACKAGES) walk(join(src, pkg))
for (const f of files) {
  mkdirSync(dirname(join(dest, f)), { recursive: true })
  cpSync(join(src, f), join(dest, f))
}
writeFileSync(join(dest, 'manifest.json'), JSON.stringify({ files }, null, 2))
console.log(`sync-python: ${files.length} files -> public/py/`)
