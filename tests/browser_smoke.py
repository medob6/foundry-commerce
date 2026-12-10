"""Run against a fresh, seeded local demo deployment (never a live store)."""
import os
from pathlib import Path
from uuid import uuid4
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv('FOUNDRY_TEST_URL', 'http://127.0.0.1:8000')
SCREENSHOTS = os.getenv('FOUNDRY_SCREENSHOTS')
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    for label, viewport in (('desktop', {'width': 1440, 'height': 900}), ('mobile', {'width': 320, 'height': 800})):
        context = browser.new_context(viewport=viewport)
        page = context.new_page()
        page.goto(BASE, wait_until='networkidle')
        expect(page.locator('.product')).to_have_count(8)
        # Request the rendered, manifest-resolved URLs served by WhiteNoise.
        for selector in ('link[rel="icon"][href$=".ico"]',
                         'link[rel="icon"][sizes="32x32"]',
                         'link[rel="icon"][type="image/svg+xml"]',
                         'link[rel="apple-touch-icon"][sizes="180x180"]'):
            icon = page.locator(selector)
            assert icon.count() == 1, f'Missing favicon link: {selector}'
            response = page.request.get(urljoin(page.url, icon.get_attribute('href')))
            assert response.status == 200, f'Favicon returned {response.status}: {response.url}'
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal page overflow'
        page.locator('img').evaluate_all('(images) => images.forEach(i => i.loading = "eager")')
        page.wait_for_function('Array.from(document.images).every(i => i.complete)')
        assert page.locator('img').evaluate_all('(images) => images.every(i => i.naturalWidth > 0)'), 'Broken image'
        if SCREENSHOTS:
            Path(SCREENSHOTS).mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(Path(SCREENSHOTS) / f'{label}.png'), full_page=True)
        if label == 'mobile':
            page.get_by_role('button', name='MENU').click()
            expect(page.get_by_role('navigation', name='Main navigation')).to_be_visible()
        context.close()

    page = browser.new_page(viewport={'width': 1440, 'height': 900})
    page.goto(BASE + '/shop/')
    page.get_by_role('searchbox', name='SEARCH').fill('Foundry Heavyweight Tee')
    page.get_by_role('button', name='APPLY').click()
    expect(page.locator('.product')).to_have_count(1)
    page.locator('.product h3 a').click()
    page.get_by_label('QUANTITY').fill('2')
    page.get_by_role('button', name='ADD TO BAG').click()
    expect(page.locator('.bag-row')).to_contain_text('Foundry Heavyweight Tee')
    page.get_by_role('link', name='CONTINUE SHOPPING').click()
    page.get_by_role('searchbox', name='SEARCH').fill('Foundry Six Panel Cap')
    page.get_by_role('button', name='APPLY').click()
    page.locator('.product h3 a').click()
    page.get_by_role('button', name='ADD TO BAG').click()
    expect(page.locator('.bag-row')).to_have_count(2)
    page.get_by_role('link', name='DEMO CHECKOUT').click()
    page.get_by_role('link', name='Create an account').click()
    page.get_by_label('Username').fill('smoke_' + uuid4().hex[:10])
    page.get_by_label('Password:', exact=True).fill('DemoTest-Strong!935')
    page.get_by_label('Password confirmation:').fill('DemoTest-Strong!935')
    page.get_by_role('button', name='CREATE ACCOUNT').click()
    page.goto(BASE + '/checkout/')
    page.get_by_role('button', name='PLACE DEMO ORDER').click()
    expect(page.locator('main')).to_contain_text('No payment was taken')
    page.get_by_role('link', name='VIEW ORDER HISTORY').click()
    expect(page.locator('.order-row')).to_have_count(1)
    browser.close()
print('Desktop, mobile, search, bag, registration and demo checkout passed.')
