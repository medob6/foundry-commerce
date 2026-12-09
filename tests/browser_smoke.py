"""Run against a fresh, seeded local demo deployment (never a live store)."""
import os
from uuid import uuid4
from playwright.sync_api import sync_playwright, expect

BASE = os.getenv("FOUNDRY_TEST_URL", "http://127.0.0.1:8000")
with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    for viewport in ({"width": 1440, "height": 900}, {"width": 390, "height": 844}):
        context = browser.new_context(viewport=viewport)
        page = context.new_page()
        page.goto(BASE, wait_until="load")
        expect(page.locator(".product")).to_have_count(6)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), "Horizontal page overflow"
        context.close()

    page = browser.new_page(viewport={"width": 1440, "height": 900})
    page.goto(BASE, wait_until="load")
    expect(page.locator(".product")).to_have_count(6)
    page.locator("#filters").get_by_label("Search").fill("keyboard")
    page.get_by_role("button", name="Apply").click()
    expect(page.locator(".product")).to_have_count(1)
    page.get_by_role("button", name="Order now").click()
    expect(page.locator("#auth-dialog")).to_be_visible()
    page.get_by_role("button", name="Create an account instead").click()
    page.get_by_label("Username").fill("smoke_" + uuid4().hex[:10])
    page.get_by_label("Email").fill("smoke@example.invalid")
    page.get_by_label("Password").fill("DemoTest-Strong!935")
    page.locator("#auth-submit").click()
    expect(page.locator("#purchase-dialog")).to_be_visible()
    page.get_by_label("Quantity").fill("2")
    expect(page.locator("#purchase-total")).to_contain_text("$238.00")
    page.get_by_role("button", name="Place demo order").click()
    expect(page.locator("#purchase-dialog")).not_to_be_visible()
    expect(page.locator(".product")).to_contain_text("16 available")
    page.get_by_role("button", name="My orders").click()
    expect(page.locator("#order-list")).to_contain_text("Mechanical keyboard")
    expect(page.locator("#order-list")).to_contain_text("Quantity 2")
    browser.close()
print("Desktop, mobile, catalog search, registration, quantity selection and order history passed.")
