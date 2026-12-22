"""Day-close preview across midnight, Africa/Tripoli: actual React app, controlled clock.

Uses the unchanged app-financial-read bundle (synthetic reads and mutations; no
backend or provider). It proves the screen's guard, not close_day or its SQL.
The bundle file is not changed; this run only makes its synthetic close and check awaitable
and adds the few position rules that keep the close button fixed on a phone.

Usage: node tests/app-financial-read/build.mjs OUT
       python tests/day-close-midnight/browser.py OUT
"""
import asyncio
from datetime import datetime, timedelta
import json
import re
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from playwright.async_api import async_playwright, expect

TRIPOLI = ZoneInfo("Africa/Tripoli")
BEFORE = datetime(2026, 12, 21, 23, 59, 40, tzinfo=TRIPOLI)
OLD, NEW = "2026-12-21", "2026-12-22"
CLOSE, REVIEW = "تثبيت إقفال اليوم", "راجعت أرقام اليوم الجديد"
URL = "https://day-close-fixture.invalid/"
BLOCKED = "راجع اليوم الجديد أعلى الصفحة أولًا"
SAVED, UNSURE = "تم حفظ إقفال اليوم", "لم يتأكد حفظ الإقفال"
SETTLE, APPROVE = "احسم محاولة الإقفال السابقة أعلى الصفحة", "راجعت أرقام هذا اليوم، اسمح بتكرار التثبيت"
PHONES = [(390, 844), (320, 568)]
CSS = """.fixed{position:fixed}.bottom-0{bottom:0}.bottom-28{bottom:7rem}.inset-x-0{left:0;right:0}
.z-30{z-index:30}.z-50{z-index:50}.w-full{width:100%}.py-3{padding:12px 0}.pb-32{padding-bottom:8rem}
.pointer-events-none{pointer-events:none}.hidden{display:none}"""


async def main():
    out = Path(sys.argv[1])
    bundle, hooks = re.subn(
        r'(__readEffects\.push\(\["useCloseDay", input\]\);\s*)return \{\};',
        r"\1return window.__closeReply ? window.__closeReply() : {};",
        (out / "bundle.js").read_text(encoding="utf-8"))
    assert hooks == 1, "synthetic close hook not found exactly once"
    bundle, hooks = re.subn(
        r'(__readEffects\.push\(\["useCheckDayClose", input\]\);\s*)return \{\};',
        r"\1return window.__checkReply ? window.__checkReply(input) : {};", bundle)
    assert hooks == 1, "synthetic check hook not found exactly once"
    results, requests, errors = [], [], []
    async with async_playwright() as pw:
        browser = await pw.chromium.launch(args=["--disable-background-networking"])

        async def open_preview(device_zone="Africa/Tripoli", phone=PHONES[0]):
            context = await browser.new_context(
                service_workers="block", timezone_id=device_zone, is_mobile=True, has_touch=True,
                viewport={"width": phone[0], "height": phone[1]})

            async def reject_http(route):
                if route.request.is_navigation_request() and route.request.url == URL:
                    await route.fulfill(status=200, content_type="text/html",
                                        body='<html lang="ar"><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                                             f'<style>{CSS}</style><div id="root"></div></html>')
                    return
                requests.append(route.request.url)
                await route.abort("blockedbyclient")

            await context.route("**/*", reject_http)
            context.set_default_timeout(5_000)
            page = await context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            await page.clock.install(time=BEFORE - timedelta(minutes=1))
            await page.goto(URL)
            await page.clock.pause_at(BEFORE)
            await page.add_script_tag(content=bundle)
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

        def attempt(page, status):
            return page.locator(f'section[data-day="{OLD}"][data-status="{status}"]')

        async def unresolved(page, count):
            """A close with no proven result blocks closing until the person settles it."""
            await expect(button(page, SETTLE)).to_be_disabled()
            await button(page, SETTLE).evaluate("element => element.click()")
            assert await page.evaluate(
                "day => window.fixture.context().closeDayAsync({expectedDate: day}).then(()=>false,()=>true)", OLD)
            assert await sent(page) == count, "an unresolved close was sent again"

        async def refused(page):
            assert await sent(page) == 0
            await expect(day_alert(page)).to_be_visible()
            await expect(page.get_by_text(SAVED, exact=True)).to_have_count(0)
            await expect(button(page, CLOSE)).to_have_count(0)
            await expect(button(page, BLOCKED)).to_be_disabled()
            await button(page, BLOCKED).evaluate("element => element.click()")
            assert await sent(page) == 0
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

        def cached_error(read):
            async def run():
                page = await open_preview()
                await page.evaluate("read => window.fixture.update({reads: {[read]: 'cached-error'}})", read)
                await expect(button(page, CLOSE)).to_be_disabled()
                assert await page.evaluate("window.fixture.context().closeDayAsync({}).then(()=>false,()=>true)")
                assert await sent(page) == 0
                await page.evaluate("read => window.fixture.update({reads: {[read]: 'ready'}})", read)
                await expect(button(page, CLOSE)).to_be_enabled()
            return run

        async def centre(locator):
            await locator.scroll_into_view_if_needed()
            box = await locator.bounding_box()
            return box, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2

        def review_double_tap(phone):
            async def run():
                page = await open_preview(phone=phone)
                await page.clock.run_for(31_000)
                await shows(page, NEW, "0")
                await page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                await expect(button(page, BLOCKED)).to_be_in_viewport()  # says why, even scrolled away
                review_box, x, y = await centre(button(page, REVIEW))
                close_box = await page.get_by_role("button").filter(
                    has_text=re.compile(f"^({BLOCKED}|{REVIEW})$")).last.bounding_box()
                for _ in range(3):
                    await page.touchscreen.tap(x, y)
                assert await sent(page) == 0, "a repeated tap on review sent a close"
                await page.mouse.dblclick(x, y)
                assert await sent(page) == 0, "a double click on review sent a close"
                assert review_box["y"] + review_box["height"] <= close_box["y"], "review overlaps close"
                await expect(day_alert(page)).to_have_count(0)
                _, x, y = await centre(button(page, CLOSE))
                await page.touchscreen.tap(x, y)
                await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
                assert await sent(page) == 1
            return run

        async def stale_double_tap():
            page = await open_preview()
            await page.clock.run_for(23_000)
            _, x, y = await centre(button(page, CLOSE))
            for _ in range(3):
                await page.touchscreen.tap(x, y)
            assert await sent(page) == 0
            await expect(day_alert(page)).to_be_visible()

        async def hold_reply(page):
            await page.evaluate("""() => { window.__closeReply = () =>
                new Promise((ok, no) => { window.__settle = {ok, no}; }); }""")

        async def locked(page, count):
            busy = page.get_by_role("button", name="جارٍ الحفظ والتحقق…", exact=True)
            await expect(busy).to_be_disabled()
            await busy.evaluate("element => element.click()")
            assert await page.evaluate("window.fixture.context().closeDayAsync({}).then(()=>false,()=>true)")
            assert await sent(page) == count

        async def healthy_double_press():
            page = await open_preview()
            await hold_reply(page)
            await button(page, CLOSE).evaluate("element => { element.click(); element.click(); }")
            assert await sent(page) == 1, "two presses in one tick sent more than one close"
            await locked(page, 1)
            await expect(page.get_by_text(SAVED, exact=True)).to_have_count(0)
            await page.clock.run_for(5_000)
            await page.evaluate("window.fixture.go('home')")
            await page.evaluate("window.fixture.go('day_close')")
            await locked(page, 1)
            await page.evaluate("window.__settle.ok({})")
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            assert await sent(page) == 1

        async def healthy_double_tap():
            page = await open_preview()
            await hold_reply(page)
            _, x, y = await centre(button(page, CLOSE))
            for _ in range(3):
                await page.touchscreen.tap(x, y)
            await locked(page, 1)

        async def failure_then_recovery():
            page = await open_preview()
            await hold_reply(page)
            await page.evaluate("""() => { window.__readQueries.dayCloses.refetch = () =>
                new Promise(ok => { window.__checked = ok; }); }""")
            await button(page, CLOSE).click()
            await page.evaluate("window.__settle.no(new Error('synthetic lost reply'))")
            await expect(page.get_by_text(UNSURE, exact=True)).to_be_in_viewport()
            await expect(page.get_by_text(SAVED, exact=True)).to_have_count(0)
            await locked(page, 1)  # no early release while the saved closes are being re-read
            await page.clock.run_for(2_000)
            await locked(page, 1)
            await page.evaluate("window.__checked({})")
            await unresolved(page, 1)  # the check gave no usable answer
            await expect(attempt(page, "unknown")).to_be_visible()
            await page.evaluate("window.dispatchEvent(new Event('focus'))")
            await page.clock.run_for(10_000)
            assert await sent(page) == 1, "a failed close was sent again without a press"
            await page.evaluate("day => { window.__checkReply = () => ({state: 'open', serverDay: day}); }", OLD)
            await button(page, "تحقّق من السجل مرة أخرى").click()
            await expect(attempt(page, "open")).to_be_visible()
            await unresolved(page, 1)  # an empty read alone does not allow another send
            await button(page, APPROVE).click()
            await expect(button(page, CLOSE)).to_be_enabled()
            await page.evaluate("window.__closeReply = null")
            await button(page, CLOSE).click()
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            assert await sent(page) == 2

        async def fast_failure_double_tap():
            page = await open_preview()
            await page.evaluate("() => { window.__closeReply = () => Promise.reject(new Error('synthetic')); }")
            _, x, y = await centre(button(page, CLOSE))
            await page.touchscreen.tap(x, y)
            await expect(page.get_by_text(UNSURE, exact=True)).to_be_in_viewport()
            await page.touchscreen.tap(x, y)  # the saved closes are already re-read here
            await locked(page, 1)
            await page.clock.run_for(1_100)
            await unresolved(page, 1)

        async def fast_success_double_tap():
            page = await open_preview()
            _, x, y = await centre(button(page, CLOSE))
            for _ in range(3):
                await page.touchscreen.tap(x, y)
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            assert await sent(page) == 1

        async def failure_but_stored():
            page = await open_preview()
            await hold_reply(page)
            await page.evaluate("""day => { const q = window.__readQueries; q.dayCloses.refetch = async () => {
                q.dayCloses = {...q.dayCloses, data: [{id: 'synthetic', closedFor: day,
                  realizedMarginBeforeExpenses: 30, realizedNetProfit: 20}]}; }; }""", OLD)
            await button(page, CLOSE).click()
            await page.evaluate("window.__settle.no(new Error('synthetic lost reply'))")
            await expect(page.get_by_text("تم إقفال اليوم مسبقًا", exact=False)).to_be_visible()
            await expect(button(page, CLOSE)).to_have_count(0)
            await expect(page.get_by_text(SAVED, exact=True)).to_have_count(0)
            await expect(attempt(page, "unknown")).to_be_visible()
            assert await sent(page) == 1

        async def sends_reviewed_day():
            page = await open_preview()
            await button(page, CLOSE).click()
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            assert await page.evaluate("window.fixture.effects().find(x => x[0] === 'useCloseDay')[1].expectedDate") == OLD
            page = await open_preview()
            await page.clock.run_for(31_000)
            await button(page, REVIEW).click()
            await button(page, CLOSE).click()
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            assert await page.evaluate("window.fixture.effects().find(x => x[0] === 'useCloseDay')[1].expectedDate") == NEW

        async def late_reply_elsewhere():
            page = await open_preview()
            await hold_reply(page)
            await button(page, CLOSE).click()
            await page.evaluate("window.fixture.go('home')")
            await page.evaluate("window.fixture.go('expenses')")
            await page.evaluate("window.__settle.ok({})")
            await expect(page.get_by_text(SAVED, exact=True)).to_be_visible()
            await expect(page.get_by_role("heading", name="المصروفات").first).to_be_attached()

        for name, run in [
            ("the day sent is the reviewed day, before and after a new review", sends_reviewed_day),
            ("a reply that arrives on another screen does not move the person", late_reply_elsewhere),
            ("before midnight closes the shown day", before_midnight),
            ("stale press after midnight sends nothing, warns, then closes after review", stale_press),
            ("store timezone decides, not the device timezone", other_device_zone),
            ("double press on a stale preview sends nothing", double_press),
            ("timer rollover requires a new review", timer_refresh),
            ("focus rollover requires a new review", focus_refresh),
            ("cached-error payments read refuses", cached_error("payments")),
            ("cached-error expenses read refuses", cached_error("expenses")),
            ("cached-error day closes read refuses", cached_error("dayCloses")),
            ("repeated tap on review never closes, phone 390x844", review_double_tap(PHONES[0])),
            ("repeated tap on review never closes, phone 320x568", review_double_tap(PHONES[1])),
            ("repeated tap on a stale close sends nothing", stale_double_tap),
            ("two presses in one tick with a pending reply send one close", healthy_double_press),
            ("repeated tap with a pending reply sends one close", healthy_double_tap),
            ("failed close is not success, not resent, and recovers by a new press", failure_then_recovery),
            ("repeated tap on a fast failure sends one close", fast_failure_double_tap),
            ("repeated tap on a fast success sends one close", fast_success_double_tap),
            ("failed close that was stored shows as closed and is not resent", failure_but_stored),
        ]:
            try:
                await asyncio.wait_for(run(), 20)
                results.append({"name": name, "passed": True})
            except Exception as error:
                results.append({"name": name, "passed": False, "error": (str(error) or type(error).__name__)[:600]})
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
