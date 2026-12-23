"""The browser says who it is, in every window that it opens (harvester/browser_launch.py has the figures)."""
import asyncio

from harvester import browser_launch
from harvester.config import OUR_NAME


class _Chromium:
    async def launch(self, **options):
        self.options = options
        return self

    async def new_context(self, **options):
        self.window = options
        return self

    def on(self, what, tell):
        self.watched = what


def test_every_window_carries_our_own_name_and_hides_nothing():
    chromium = _Chromium()

    async def go():
        browser = await browser_launch.launch_harvester_browser(type("Playwright", (), {"chromium": chromium}))
        await browser_launch.new_harvester_context(browser)
    asyncio.run(go())
    assert f"--user-agent={OUR_NAME}" in chromium.options["args"] and not any("AutomationControlled" in arg for arg in chromium.options["args"])
    assert "user_agent" not in chromium.window and chromium.watched == "request"  # it closes at a "prove that you are human" page
