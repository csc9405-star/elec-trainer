#!/usr/bin/env python3
"""전기기사 실기 트레이너 PWA 검증 (390x844 모바일).
Usage: python3 tests/test_app.py [base_url]
서버를 직접 띄울 때는 인자 없이 실행 (127.0.0.1:8792).
"""
import json
import pathlib
import sys
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"
SHOTS.mkdir(exist_ok=True)
TMP = ROOT / "tests" / "_tmp"
TMP.mkdir(exist_ok=True)

W, H = 390, 844
failures = []


def check(cond, label, detail=""):
    if cond:
        print(f"  ok   {label}")
    else:
        print(f"  FAIL {label} {detail}")
        failures.append(label + ((" | " + detail) if detail else ""))


def overflow(page):
    return page.evaluate("""() => {
        const d = document.documentElement;
        const bad = [...document.querySelectorAll('header *, main *')].filter(el => {
            const r = el.getBoundingClientRect();
            if (!r.width || !r.height) return false;
            if (el.closest('nav')) return false;
            return (r.right > innerWidth + 0.6 || r.left < -0.6) && getComputedStyle(el).position !== 'fixed';
        }).slice(0, 4).map(el => el.tagName + '.' + (el.className || '').toString().slice(0, 30));
        return {doc: d.scrollWidth, inner: innerWidth, body: document.body.scrollWidth, bad};
    }""")


class QuietHandler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=str(ROOT), **k)

    def log_message(self, *a):
        pass


def serve():
    httpd = ThreadingHTTPServer(("127.0.0.1", 8792), QuietHandler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8792/"
    httpd = serve() if len(sys.argv) <= 1 else None

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=2,
                                  is_mobile=True, has_touch=True, locale="ko-KR",
                                  timezone_id="Asia/Seoul", accept_downloads=True)
        page = ctx.new_page()
        errors = []
        bad_requests = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
        page.on("response", lambda r: bad_requests.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        page.goto(base, wait_until="load", timeout=60000)
        page.wait_for_timeout(1200)

        print("\n[1] 헤더 · PWA 메타")
        check(page.title() == "전기기사 실기 트레이너", "title", page.title())
        check(page.locator("#btn-backup").is_visible(), "백업 버튼 표시")
        check(page.locator("#btn-restore").is_visible(), "복원 버튼 표시")
        link = page.locator("header a.hlink")
        check(link.count() == 1 and link.get_attribute("href") == "https://csc9405-star.github.io/elec-study/",
              "elec-study 링크 href", link.get_attribute("href") if link.count() else "missing")
        check("강의·쇼츠" in (link.inner_text() if link.count() else ""), "elec-study 링크 문구")
        boxes = page.evaluate("""() => {
            const r = s => document.querySelector(s).getBoundingClientRect();
            return {brand: r('.brand'), tools: r('.header-tools'), nav: r('nav'), link: r('header a.hlink')};
        }""")
        check(abs(boxes["brand"]["y"] - boxes["tools"]["y"]) < 14 and boxes["tools"]["x"] > boxes["brand"]["x"],
              "1행: 브랜드 왼쪽 · 백업/복원 오른쪽", json.dumps(boxes))
        check(boxes["nav"]["y"] > boxes["brand"]["y"] + 10 and abs(boxes["link"]["y"] - boxes["nav"]["y"]) < 10,
              "2행: 탭 왼쪽 · 강의·쇼츠 링크 오른쪽", json.dumps(boxes))
        check(boxes["link"]["right"] <= W - 8, "링크가 화면 안에 있음", str(boxes["link"]["right"]))
        o = overflow(page)
        check(o["doc"] <= o["inner"] and not o["bad"], "가로 넘침 없음", json.dumps(o, ensure_ascii=False))

        metas = page.evaluate("""() => ({
            manifest: document.querySelector('link[rel=manifest]')?.getAttribute('href'),
            appleCap: document.querySelector('meta[name=apple-mobile-web-app-capable]')?.content,
            appleTitle: document.querySelector('meta[name=apple-mobile-web-app-title]')?.content,
            appleIcon: document.querySelector('link[rel=apple-touch-icon]')?.getAttribute('href'),
            viewport: document.querySelector('meta[name=viewport]')?.content,
        })""")
        check(metas["manifest"] == "manifest.json", "manifest 연결", str(metas))
        check(metas["appleCap"] == "yes" and metas["appleTitle"] == "실기 트레이너", "iOS PWA 메타", str(metas))
        check(metas["appleIcon"] == "apple-touch-icon.png", "apple-touch-icon", str(metas))
        check("viewport-fit=cover" in (metas["viewport"] or ""), "viewport-fit=cover", str(metas))

        mf = page.request.get(base + "manifest.json")
        mj = mf.json()
        check(mf.status == 200 and mj.get("name") == "전기기사 실기 트레이너" and mj.get("short_name") == "실기 트레이너"
              and mj.get("start_url") == "./" and mj.get("display") == "standalone",
              "manifest.json 내용", json.dumps(mj, ensure_ascii=False)[:200])
        for f in ["icon-192.png", "icon-512.png", "apple-touch-icon.png", "sw.js"]:
            r = page.request.get(base + f)
            check(r.status == 200, f"{f} 200", str(r.status))

        print("\n[2] 서비스 워커")
        sw = page.evaluate("""async () => {
            const reg = await navigator.serviceWorker.ready;
            await new Promise(r => setTimeout(r, 500));
            const keys = await caches.keys();
            const c = keys.includes('elec-trainer-v1') ? await caches.open('elec-trainer-v1') : null;
            const cached = c ? (await c.keys()).map(r => new URL(r.url).pathname) : [];
            return {active: reg.active && reg.active.scriptURL, controller: !!navigator.serviceWorker.controller,
                    keys, cached};
        }""")
        check(bool(sw["active"]) and sw["active"].endswith("/sw.js"), "SW 등록·활성", str(sw["active"]))
        check(sw["controller"], "SW가 페이지를 제어")
        check("elec-trainer-v1" in sw["keys"], "캐시 elec-trainer-v1", str(sw["keys"]))
        check(any(p.endswith("/index.html") for p in sw["cached"]) and len(sw["cached"]) <= 12,
              "앱 셸만 프리캐시(전체 파일 아님)", json.dumps(sw["cached"]))

        print("\n[3] 탭 — 이론")
        page.locator('nav a[data-r="theory"]').click()
        page.wait_for_timeout(300)
        check(page.locator("nav a.active").inner_text() == "이론", "이론 탭 활성")
        check(page.locator("#app h1").inner_text() == "이론", "이론 목차 제목")
        n_sec = page.locator("#app details.th-sec").count()
        check(n_sec > 0, "이론 단원 목록", str(n_sec))
        page.locator("#app details.th-sec summary").first.click()
        page.wait_for_timeout(150)
        page.locator("#app details.th-sec a[href^='#theory/']").first.click()
        page.wait_for_timeout(600)
        th_img = page.locator("#app .tpg img")
        loaded = page.evaluate("() => { const i = document.querySelector('#app .tpg img'); return i ? {w: i.naturalWidth, h: i.naturalHeight, src: i.getAttribute('src')} : null; }")
        check(th_img.count() == 1 and loaded and loaded["w"] > 0, "이론 쪽 이미지 로드", json.dumps(loaded))
        page.screenshot(path=str(SHOTS / "01-theory.png"))
        o = overflow(page)
        check(o["doc"] <= o["inner"] and not o["bad"], "이론 화면 가로 넘침 없음", json.dumps(o, ensure_ascii=False))

        print("\n[4] 탭 — 기출 + 도면 이미지")
        page.locator('nav a[data-r="past"]').click()
        page.wait_for_timeout(300)
        check(page.locator("nav a.active").inner_text() == "기출", "기출 탭 활성")
        check(page.locator("#app h1").inner_text() == "기출문제", "기출 홈 제목")
        n_ch = page.locator("#app .ch-row").count()
        check(n_ch >= 5, "기출 단원 목록", str(n_ch))
        page.locator("#app .ch-row").first.click()
        page.wait_for_timeout(400)
        check("송배전선로" in page.locator("#app h1").inner_text(), "1장 목록 제목", page.locator("#app h1").inner_text())
        page.locator("#app a.q-row[href$='/009']").first.click()
        page.wait_for_timeout(700)
        fig = page.evaluate("""() => {
            const imgs = [...document.querySelectorAll('#app figure.fig img')];
            return imgs.map(i => ({src: i.getAttribute('src'), w: i.naturalWidth, h: i.naturalHeight}));
        }""")
        check(len(fig) > 0 and all(f["w"] > 0 for f in fig), "기출 009번 도면(SVG) 이미지 로드", json.dumps(fig))
        page.locator('#app [data-action="past-open"]').click()
        page.wait_for_timeout(400)
        check(page.locator("#app .sol").is_visible(), "해설 보기 열림")
        check(page.locator("#app [data-action='past-grade']").count() == 3, "채점 버튼 3개")
        page.screenshot(path=str(SHOTS / "02-past-figure.png"))
        page.locator('#app [data-action="read-toggle"][data-k="0"]').click()
        page.wait_for_timeout(200)
        page.locator('#app [data-action="past-grade"][data-g="X"]').click()
        page.wait_for_timeout(500)
        st = page.evaluate("() => JSON.parse(localStorage.getItem('ee-practical-v1'))")
        check(bool(st.get("wrong")), "틀림 X → wrong 저장", json.dumps(list(st.get("wrong", {}).keys())))
        check(bool(st.get("read")), "회독 체크 → read 저장", json.dumps(st.get("read")))

        print("\n[5] 탭 — 단답")
        page.locator('nav a[data-r="dd"]').click()
        page.wait_for_timeout(300)
        check(page.locator("nav a.active").inner_text() == "단답", "단답 탭 활성")
        check(page.locator("#app h1").inner_text() == "단답", "단답 홈 제목")
        page.locator("#app .ch-row").first.click()
        page.wait_for_timeout(400)
        check(page.locator("#app .dd-item").count() > 0, "단답 문항 렌더", str(page.locator("#app .dd-item").count()))
        page.locator('#app [data-action="dd-open"]').first.click()
        page.wait_for_timeout(500)
        dd = page.evaluate("() => { const i = document.querySelector('#app .dd-a img'); return i ? {src: i.getAttribute('src'), w: i.naturalWidth} : null; }")
        check(dd and dd["w"] > 0, "단답 답 이미지(ddp/dd0.webp) 로드", json.dumps(dd))
        page.locator('#app [data-action="dd-know"]').first.click()
        page.wait_for_timeout(200)
        st = page.evaluate("() => JSON.parse(localStorage.getItem('ee-practical-v1'))")
        check(bool(st.get("ddk")), "단답 외움 저장", json.dumps(st.get("ddk")))
        page.screenshot(path=str(SHOTS / "03-dd.png"))

        print("\n[6] 탭 — 오답")
        page.locator('nav a[data-r="wrong"]').click()
        page.wait_for_timeout(300)
        check(page.locator("nav a.active").inner_text() == "오답", "오답 탭 활성")
        check(page.locator("#app h1").inner_text() == "오답", "오답 홈 제목")
        check(page.locator("#app .q-row").count() >= 1, "오답 목록에 기출 1건", str(page.locator("#app .q-row").count()))
        page.screenshot(path=str(SHOTS / "04-wrong.png"))

        print("\n[7] 백업 → 기록 변경 → 복원")
        saved = page.evaluate("() => localStorage.getItem('ee-practical-v1')")
        with page.expect_download() as dl_info:
            page.locator("#btn-backup").click()
        dl = dl_info.value
        bpath = TMP / dl.suggested_filename
        dl.save_as(str(bpath))
        bj = json.loads(pathlib.Path(bpath).read_text(encoding="utf-8"))
        check(dl.suggested_filename.endswith(".json") and "백업" in dl.suggested_filename, "백업 파일명", dl.suggested_filename)
        check(json.loads(saved).get("wrong") == bj.get("wrong") and json.loads(saved).get("ddk") == bj.get("ddk"),
              "백업 JSON에 현재 기록 포함", json.dumps({"wrong": list(bj.get("wrong", {})), "ddk": list(bj.get("ddk", {}))}))

        # 기록을 지운 뒤 새로고침
        page.evaluate("() => localStorage.setItem('ee-practical-v1', JSON.stringify({progress:{},custom:[],mocks:[],read:{},wrong:{},ddk:{},ddw:{}}))")
        page.reload(wait_until="load")
        page.wait_for_timeout(700)
        st0 = page.evaluate("() => JSON.parse(localStorage.getItem('ee-practical-v1'))")
        check(not st0.get("wrong") and not st0.get("read"), "초기화 후 빈 기록")

        # 복원 버튼 → 파일 선택 → 확인 모달
        page.set_input_files("#restore-file", str(bpath))
        page.wait_for_timeout(300)
        check(page.locator("#modal").is_visible(), "복원 확인 모달 표시")
        check("백업" in page.locator("#modal-msg").inner_text(), "모달 문구", page.locator("#modal-msg").inner_text())
        page.screenshot(path=str(SHOTS / "05-restore-confirm.png"))
        with page.expect_navigation(wait_until="load"):
            page.locator("#modal-yes").click()
        page.wait_for_timeout(700)
        st1 = page.evaluate("() => JSON.parse(localStorage.getItem('ee-practical-v1'))")
        check(st1.get("wrong") == bj.get("wrong") and st1.get("ddk") == bj.get("ddk") and st1.get("read") == bj.get("read"),
              "복원 후 localStorage 일치", json.dumps(list(st1.get("wrong", {}).keys())))
        check(page.title() == "전기기사 실기 트레이너" and page.locator("#app h1").count() == 1, "복원 후 새로고침 완료")

        # 잘못된 파일
        badpath = TMP / "not-a-backup.json"
        badpath.write_text('{"foo": 1}', encoding="utf-8")
        page.set_input_files("#restore-file", str(badpath))
        page.wait_for_timeout(400)
        toast = page.locator("#toast").inner_text()
        check("올바른 백업 파일이 아닙니다" in toast, "잘못된 JSON 거부", toast)
        check(not page.locator("#modal").is_visible(), "잘못된 파일은 확인 모달 없음")

        print("\n[8] 오프라인 새로고침")
        ctx.set_offline(True)
        page.reload(wait_until="load")
        page.wait_for_timeout(500)
        check(page.title() == "전기기사 실기 트레이너" and page.locator("#app h1").count() == 1, "오프라인에서도 앱 셸 열림")
        ctx.set_offline(False)

        print("\n[9] 콘솔 오류 · 실패 요청")
        check(not errors, "JS 오류 없음", json.dumps(errors[:5], ensure_ascii=False))
        local_bad = [b for b in bad_requests if b.split(" ", 1)[1].startswith(base.rstrip("/"))]
        check(not local_bad, "로컬 파일 4xx/5xx 없음", json.dumps(local_bad[:5], ensure_ascii=False))

        browser.close()

    if httpd:
        httpd.shutdown()
    print("\n" + ("ALL PASSED" if not failures else f"{len(failures)} FAILURES"))
    for f in failures:
        print(" -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
