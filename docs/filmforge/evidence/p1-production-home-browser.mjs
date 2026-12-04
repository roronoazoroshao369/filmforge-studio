// Read-only live QA against the guarded same-origin owner Studio; no writes or real providers.
import assert from 'node:assert/strict'
import { chromium } from 'playwright'
import { basename, dirname, join } from 'node:path'
import { realpath } from 'node:fs/promises'

const run = await realpath(process.env.RUN)
assert.match(basename(run), /^owner-studio-[A-Za-z0-9]+$/)
assert.equal(dirname(run), await realpath('../.git/filmforge-s01'))
const origin = 'http://127.0.0.1:18889'
const browser = await chromium.launch({ headless: true })
try {
  const variants = [['zh-CN', 1440, 900, '工作概览'], ['en-US', 768, 812, 'Production home'],
    ['vi-VN', 768, 812, 'Trang sản xuất'], ['vi-VN', 390, 844, 'Trang sản xuất']]
  for (const [lang, width, height, title] of variants) {
    const context = await browser.newContext({ locale: lang, viewport: { width, height }, serviceWorkers: 'block' })
    await context.addInitScript(value => localStorage.setItem('jellyfish_language', value), lang)
    const page = await context.newPage()
    const errors = [], blocked = [], responses = []
    page.on('pageerror', error => errors.push(error.message))
    await page.route('**/*', route => {
      const request = route.request()
      if (new URL(request.url()).origin !== origin || !['GET', 'HEAD'].includes(request.method())) {
        blocked.push('unexpected request')
        return route.abort()
      }
      return route.continue()
    })
    page.on('response', response => {
      if (response.url().startsWith(origin + '/api/')) responses.push(response.status())
    })
    const root = await page.goto(origin + '/', { waitUntil: 'networkidle', timeout: 20000 })
    assert.equal(root.status(), 200)
    assert.equal(new URL(page.url()).pathname, '/')
    assert.equal(await page.title(), 'FilmForge Studio')
    assert.equal(await page.locator('.app-brand').innerText(), 'FilmForge Studio')
    const rail = page.getByRole('region', { name: title, exact: true })
    await rail.getByRole('heading', { name: title, exact: true, level: 1 }).waitFor()
    assert.deepEqual(await rail.getByRole('link').evaluateAll(links => links.map(link => link.getAttribute('href'))), ['/projects', '/canvases', '/assets'])
    const project = page.locator('.home-project-link').first()
    await project.waitFor({ timeout: 12000 })
    const projectHref = await project.getAttribute('href')
    assert.match(projectHref, /^\/projects\/[^/]+$/)
    assert.equal(await page.locator('.app-brand img').evaluate(img => img.complete && img.naturalWidth > 0), true)
    await rail.getByRole('link').first().focus()
    assert.equal(await rail.getByRole('link').first().evaluate(link => getComputedStyle(link).outlineStyle), 'solid')
    const geometry = await page.evaluate(() => {
      const box = selector => document.querySelector(selector).getBoundingClientRect()
      const brand = box('.app-brand'), nav = box('.app-primary-navigation'), actions = box('.app-global-actions')
      const main = document.querySelector('main')
      return {
        overflow: document.documentElement.scrollWidth > innerWidth || main.scrollWidth > main.clientWidth + 1,
        overlap: innerWidth >= 768 ? brand.right > nav.left + 1 || nav.right > actions.left + 1 : brand.right > actions.left + 1,
      }
    })
    assert.deepEqual(geometry, { overflow: false, overlap: false }, lang + width)
    assert.deepEqual(errors, [])
    assert.deepEqual(blocked, [])
    assert.ok(responses.length > 0 && responses.every(code => code === 200), JSON.stringify(responses))
    const homeApi = responses.length
    // Screenshots stay local, on the private QA host.
    await page.screenshot({ path: join(run, 'p1-final-' + lang + '-' + width + '.png'), animations: 'disabled' })
    if (lang === 'zh-CN') {
      await project.click()
      await page.waitForURL(url => url.origin === origin && url.pathname === projectHref)
      await page.getByRole('navigation', { name: '项目导航' }).waitFor()
      await page.goto(origin + '/', { waitUntil: 'networkidle' })
    }
    await rail.getByRole('link').first().click()
    await page.waitForURL(origin + '/projects')
    assert.equal(new URL(page.url()).pathname, '/projects')
    assert.deepEqual(errors, [])
    assert.deepEqual(blocked, [])
    console.log(JSON.stringify({ lang, width, height, homeApi, actualProject: true, links: true, projectsEntry: true, actualProjectWorkbench: lang === 'zh-CN', errors: errors.length, blocked: blocked.length, ...geometry }))
    await context.close()
  }
} finally { await browser.close() }
