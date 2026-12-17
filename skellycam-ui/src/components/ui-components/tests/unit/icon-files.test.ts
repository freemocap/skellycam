import assert from 'node:assert/strict'
import { existsSync, readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { test } from 'node:test'
import { fileURLToPath } from 'node:url'

const stylesDir = dirname(fileURLToPath(import.meta.resolve('@skellycam/style/styles/icons.css')))

// Q1507: a wrong file name in icons.css hid the "Open folder" icon (import-icon).
test('each url() of icons.css names a file that exists', () => {
    const css = readFileSync(resolve(stylesDir, 'icons.css'), 'utf8')
    const urls = [...css.matchAll(/url\("([^"]+)"\)/g)].map((m) => m[1])
    assert.ok(urls.length > 50)
    const missing = urls.filter((u) => !existsSync(resolve(stylesDir, u)))
    assert.deepEqual(missing, [])
    assert.match(css, /--import-icon:\s*url\("\.\.\/assets\/icons\/import_icon\.svg"\)/)
})
