import registry from './formulas.json'

export const formulasById = Object.fromEntries(registry.formulas.map((f) => [f.id, f]))
export const roles = registry.roles
