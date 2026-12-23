"""Общая обвязка автотестов: локальный сервер, Chrome через Playwright, подмена базы.
Ни один запрос не уходит наружу: *.supabase.co и всё не-localhost обрывается и записывается.
Chrome: переменная CHROME или стандартный путь. Настоящая база и телефон не проверяются."""
import functools, http.server, json, os, pathlib, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
T = ROOT / "dev" / "tests"
CHROME = os.environ.get("CHROME") or next((p for p in [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"] if os.path.exists(p)), None)

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def end_headers(self): self.send_header("Cache-Control", "no-store"); super().end_headers()

def serve():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(ROOT)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}"

class Run:
    """with Run("имя") as r: pg = r.page(); r.ok(условие, "что проверяем")"""
    def __init__(self, name): self.name, self.fails, self.n = name, 0, 0
    def __enter__(self):
        self.base = serve(); self.pw = sync_playwright().start()
        self.br = self.pw.chromium.launch(executable_path=CHROME, headless=os.environ.get("HEADED") != "1")
        return self
    def __exit__(self, et, e, tb):
        self.br.close(); self.pw.stop()
        if et:
            import traceback; self.last_err = str(e)
            fr = [f for f in traceback.extract_tb(tb) if f.filename.endswith(".py") and "site-packages" not in f.filename]
            where = f" (строка {fr[-1].lineno}: {fr[-1].line})" if fr else ""
            print(f"FAIL {self.name}: исключение{where} {str(e)[:300]}"); self.fails += 1; self.n += 1
        print(f"== {self.name}: {self.n - self.fails} OK, {self.fails} FAIL")
        sys.exit(1 if self.fails else 0)
    def ok(self, cond, what):
        self.n += 1
        if not cond: self.fails += 1
        print(("OK   " if cond else "FAIL ") + what)
    def page(self, db="fake", query="", viewport=(412, 732), login=False, age=""):
        """db: "fake" (база в памяти) или "down" (supabase-js не грузится); login: вошедший игрок с профилем «Тест»."""
        ctx = self.br.new_context(viewport={"width": viewport[0], "height": viewport[1]}, service_workers="block")
        pg = ctx.new_page()
        pg.errors, pg.external = [], []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        # «Failed to load resource» — следствие наших же обрывов запросов, не ошибка игры
        pg.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and pg.errors.append(m.text))
        def route(rt):
            u = rt.request.url
            if "/@supabase/supabase-js@" in u:
                return rt.fulfill(path=str(T / "fake_supabase.js"), content_type="application/javascript") if db == "fake" else rt.abort()
            if not u.startswith(self.base):
                # API Supabase разрешён игре (обрываем, чтобы не писать в рабочую базу); антивирус встраивает свои скрипты
                if not any(h in u for h in (".supabase.co/", "kaspersky-labs.com", "//fonts.")): pg.external.append(u)
                return rt.abort()
            return rt.continue_()
        pg.route("**/*", route)
        # окно подтверждения браузера не должно появляться: считаем вызовы
        pg.add_init_script("window.__confirms=0;window.confirm=()=>{window.__confirms++;return true};window.alert=()=>{window.__confirms++}")
        if login:
            uid = "00000000-0000-4000-8000-000000000001"
            seed = [{"path": f"profiles/{uid}", "col": "profiles", "id": uid, "data": {"nick": "Тест", "age": age, "at": 1}}]
            pg.add_init_script(f"window.__login=true;try{{localStorage.setItem('quiz_onb','1')}}catch(e){{}};window.__seed={json.dumps(seed)}")
        pg.goto(self.base + "/index.html" + query)
        return pg
