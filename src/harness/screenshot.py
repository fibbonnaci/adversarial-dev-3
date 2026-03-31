from playwright.async_api import async_playwright


async def capture_screenshot(
    url: str, output_path: str, width: int = 1280, height: int = 900
) -> str:
    """Navigate to url in headless Chromium and save a full-page screenshot."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": width, "height": height})
        await page.goto(url, wait_until="networkidle")
        await page.wait_for_timeout(1000)  # let JS animations settle
        await page.screenshot(path=output_path, full_page=True)
        await browser.close()
    return output_path
