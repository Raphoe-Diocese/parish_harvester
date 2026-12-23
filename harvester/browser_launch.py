"""The harvest's browser. It says who it is (harvester.config.OUR_NAME), as every other request of the harvest does.

Until 23/12/2026 it called itself Chrome, hid the signs of a robot, and asked a website that refused it again in a visible window.
That evening the opening pages of 550 parish websites were asked for under each name. Under our own name 503 opened, as "Chrome" 457:
49 parishes turned "Chrome" away and let us in (Cabra, Foxrock, Cloyne, Newmarket, Wexford, Ossory ...), three did the opposite, and no
page showed less. The visible window had brought in nothing in the last two harvests.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from harvester import human_check
from harvester.config import OUR_NAME

if TYPE_CHECKING:
    from playwright.async_api import Browser, BrowserContext, Playwright

# Given at the start, the name holds for every window, picture and download that the browser asks for.
_LAUNCH_ARGS = ("--no-sandbox", "--disable-dev-shm-usage", f"--user-agent={OUR_NAME}")


async def launch_harvester_browser(playwright: Playwright) -> Browser:
    return await playwright.chromium.launch(args=list(_LAUNCH_ARGS))


async def new_harvester_context(browser: Browser) -> BrowserContext:
    return human_check.watch(await browser.new_context(viewport={"width": 1366, "height": 900}, locale="en-GB", timezone_id="Europe/Dublin"))
