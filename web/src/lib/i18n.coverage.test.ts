import { readdirSync, readFileSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'
import { moreEn, moreEs } from './i18n.text.more'
import { textEn, textEs } from './i18n.text'

const en = { ...textEn, ...moreEn }
const es = { ...textEs, ...moreEs }

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f)
    return statSync(p).isDirectory() ? walk(p) : /\.(vue|ts)$/.test(f) && !/\.test\.|i18n\.text/.test(f) ? [p] : []
  })
}

// Toda frase passada para tt('...') no código precisa existir em inglês e espanhol.
describe('cobertura de tradução (tt)', () => {
  const used = new Set<string>()
  for (const file of walk(join(__dirname, '..'))) {
    const src = readFileSync(file, 'utf8')
    for (const m of src.matchAll(/\btt\(\s*'((?:\\.|[^'\\])*)'/g)) used.add((m[1] ?? '').replace(/\\'/g, "'").replace(/\\\\/g, '\\'))
  }
  it('encontra frases no código', () => expect(used.size).toBeGreaterThan(200))
  it('todas têm tradução em inglês', () => expect([...used].filter((k) => !(k in en))).toEqual([]))
  it('todas têm tradução em espanhol', () => expect([...used].filter((k) => !(k in es))).toEqual([]))
})
