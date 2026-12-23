import asyncio,sys
from playwright.async_api import async_playwright
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox']); c=await b.new_context(viewport={'width':390,'height':int(sys.argv[1])},device_scale_factor=1)
        for i,u in enumerate(sys.argv[2:]):
            g=await c.new_page(); await g.goto(u); await g.wait_for_timeout(1200); await g.screenshot(path=f'/tmp/shot{i}.png'); await g.close()
        await b.close()
asyncio.run(main())
