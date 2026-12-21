"""Day-close preview across midnight, Africa/Tripoli: actual React app, controlled clock.

Uses the unchanged app-financial-read bundle (synthetic reads and mutations; no
backend or provider). It proves the screen's guard, not close_day or its SQL.

Usage: node tests/app-financial-read/build.mjs OUT
       python tests/day-close-midnight/browser.py OUT
"""
import asyncio
from datetime import datetime, timedelta
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from playwright.async_api import async_playwright, expect

TRIPOLI = ZoneInfo("Africa/Tripoli")
BEFORE = datetime(2026, 12, 21, 23, 59, 40, tzinfo=TRIPOLI)
OLD, NEW = "2026-12-21", "2026-12-22"
CLOSE, REVIEW = "تثبيت إقفال اليوم", "راجعت أرقام اليوم الجديد"
URL = "https://day-close-fixture.invalid/"


async def main():
    out = Path(sys.argv[1])
    results, requests, errors = [], [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--disable-background-networking"])

        async def open_preview(device_zone="Africa/Tripoli"):
            context = await browser.new_context(service_workers="block", timezone_id=device_zone)

            async def reject_http(route):
                if route.request.is_navigation_request() and route.request.url == URL:
                    await route.fulfill(status=200, content_type="text/html",
                                        body='<html lang="ar"><meta charset="utf-8"><div id="root"></div></html>')
                    return
                requests.append(route.request.url)
                await route.abort("blockedbyclient")

            await context.route("**/*", reject_http)
            page = await context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.clock.install(time=BEFORE - timedelta(minutes=1))
            await page.goto(URL)
            await page.clock.pause_at(BEFORE)
            await page.add_script_tag(path=str(out / "bundle.js"))
            await page.evaluate("window.fixture.reset({screen:'day_close',timezone:'Africa/Tripoli'})")
            await shows(page, OLD, "30")
            return page

        async def shows(page, day, cash):
            await expect(page.locator("time")).to_have_attribute("datetime", day)
            await expect(page.get_by_text("صافي الكاش اليوم", exact=True).locator("..")).to_contain_text(cash)

        async def sent(page):
            return await page.evaluate("window.fixture.effects().filter(x => x[0] === 'useCloseDay').length")

        def button(page, name):
            return page.get_by_role("button", name=name, exact=True)

        def day_alert(page):  # the fixture also renders unrelated recovery alerts
            return page.get_by_role("alert").filter(has_text="تغيّر يوم المحل")

        async def refused(page):
            assert await sent(page) == 0
            await expect(day_alert(page)).to_be_visible()
            await expect(page.get_by_text("تم حفظ إقفال اليوم", exact=True)).to_have_count(0)
            await expect(button(page, CLOSE)).to_have_count(0)
            await shows(page, NEW, "0")

        async def review_then_close(page):
            await button(page, REVIEW).click()
            assert await sent(page) == 0
            await expect(day_alert(page)).to_have_count(0)
            await button(page, CLOSE).click()
            await expect(page.get_by_text("تم حفظ إقفال اليوم", exact=True)).to_be_visible()
            assert await sent(page) == 1

        async def before_midnight():
            page = await open_preview()
            await expect(day_alert(page)).to_have_count(0)
            await button(page, CLOSE).click()
            await expect(page.get_by_text("تم حفظ إقفال اليوم", exact=True)).to_be_visible()
            assert await sent(page) == 1

        async def stale_press(device_zone="Africa/Tripoli"):
            page = await open_preview(device_zone)
            await page.clock.run_for(23_000)  # 00:00:03, before the 30 s refresh
            await shows(page, OLD, "30")
            await button(page, CLOSE).click()
            await refused(page)
            await expect(page.get_by_text("لم يُرسل الإقفال", exact=False)).to_be_visible()
            assert await page.evaluate("window.fixture.effects().some(x => x[0] === 'refetch')")
            await review_then_close(page)

        async def other_device_zone():
            await stale_press("America/Los_Angeles")

        async def double_press():
            page = await open_preview()
            await page.clock.run_for(23_000)
            await button(page, CLOSE).dblclick()
            assert await sent(page) == 0
            await expect(page.get_by_text("تم حفظ إقفال اليوم", exact=True)).to_have_count(0)

        async def timer_refresh():
            page = await open_preview()
            await page.clock.run_for(31_000)
            await refused(page)
            await review_then_close(page)

        async def focus_refresh():
            page = await open_preview()
            await page.clock.run_for(23_000)
            await page.evaluate("window.dispatchEvent(new Event('focus'))")
            await refused(page)
            await review_then_close(page)

        async def incomplete_reads():
            page = await open_preview()
            for spec in ("{reads:{payments:'cached-error'}}", "{reads:{payments:'ready',dayCloses:'cached-error'}}"):
                await page.evaluate(f"window.fixture.update({spec})")
                await expect(button(page, CLOSE)).to_be_disabled()
                assert await page.evaluate("window.fixture.context().closeDayAsync({}).then(()=>false,()=>true)")
                assert await sent(page) == 0

        for name, run in [
            ("before midnight closes the shown day", before_midnight),
            ("stale press after midnight sends nothing, warns, then closes after review", stale_press),
            ("store timezone decides, not the device timezone", other_device_zone),
            ("double press on a stale preview sends nothing", double_press),
            ("timer rollover requires a new review", timer_refresh),
            ("focus rollover requires a new review", focus_refresh),
            ("incomplete financial or close history reads still refuse", incomplete_reads),
        ]:
            try:
                await run()
                results.append({"name": name, "passed": True})
            except Exception as error:
                results.append({"name": name, "passed": False, "error": str(error)[:600]})
        results.append({"name": "no browser errors or network requests", "passed": not errors and not requests,
                        "errors": errors, "requests": requests})
        await browser.close()
    report = {"results": results, "passed": sum(r["passed"] for r in results), "total": len(results),
              "scope": "Real React/Chromium UI, controlled clock, synthetic reads/mutations; no server or SQL"}
    (out / "day-close-midnight.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["passed"] != report["total"]:
        raise SystemExit(1)


asyncio.run(main())
