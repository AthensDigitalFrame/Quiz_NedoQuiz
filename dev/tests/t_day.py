"""«Слово дня» и задания дня: ввод, подсветка, победа и поражение, серия, новый день, счёт заданий.
Запуск: python dev/tests/t_day.py [word|tasks|member]"""
import json, sys
from harness import Run

DAY = "2027-03-10"
READY = "document.body.dataset.scr==='s-home'&&(!!ME||document.body.classList.contains('guest'))"
S = "JSON.parse(localStorage.getItem('quiz_arc'))"
CLICK = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click()}"""

def home(r, save=None, day=DAY, **k):
    pg = r.page(**k)
    pg.wait_for_function(READY, timeout=20000)
    pg.clock.set_fixed_time(day + "T12:00:00Z")
    if save is not None: pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps(save))
    pg.reload(); pg.wait_for_function(READY, timeout=20000)
    return pg

def answer(pg):
    """Слово дня и список слов: считаем по той же формуле, модуль слово наружу не отдаёт."""
    src = pg.evaluate("[...document.scripts].map(s=>s.textContent).find(t=>t.includes('const WDW='))")
    words = src.split('const WDW="')[1].split('"')[0]
    return pg.evaluate("w=>shuffled(w.split(' '),rng(hstr('wd')))[Math.floor(Date.now()/864e5)%w.split(' ').length]", words), words.split()

def typ(pg, w):
    for c in w: pg.click(f"[data-arc='k:{c}']")
    pg.click("[data-arc='k:ent']")

def word(r):
    pg = home(r)
    pg.click("#homeWd")
    pg.wait_for_function("document.activeElement===document.body")  # Chrome снимает фокус со скрытой кнопки не сразу, иначе Enter нажмёт её
    w, words = answer(pg)
    r.ok(len(words) == len(set(words)) and all(len(x) == 5 for x in words), f"в списке {len(words)} разных слов по 5 букв")
    for c in "ара": pg.evaluate("k=>{document.body.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true}))}", c)  # кириллицу Playwright не нажимает
    pg.keyboard.press("Enter")
    r.ok(pg.inner_text("#wdErr") == "Нужно 5 букв" and pg.locator(".wd-c.w0,.wd-c.w1,.wd-c.w2").count() == 0, "короткое слово не принимается")
    for _ in range(3): pg.keyboard.press("Backspace")
    bad = [x for x in words if not set(x) & set(w)][:6]
    shuf = w[1:] + w[0]
    typ(pg, shuf)
    r.ok(pg.locator(".wd-c.w0").count() == 0 and pg.locator(".wd-c.w1").count() >= 2, f"буквы не на месте подсвечены жёлтым ({shuf} / {w})")
    typ(pg, bad[0])
    r.ok(pg.locator(".wd-c.w0").count() == 5, "чужие буквы серые")
    pg.click("#s-arc .top [data-arc=back]")
    r.ok(pg.inner_text("#homeWdS") == "Попыток осталось: 4", "на главной видно остаток попыток")
    pg.reload(); pg.wait_for_function(READY, timeout=20000)
    pg.click("#homeWd")
    r.ok(pg.locator(".wd-c.w0").count() == 5, "после перезагрузки попытки на месте")
    typ(pg, w)
    r.ok("Попыток: 3 из 6" in pg.inner_text("#wdEnd") and pg.locator(".wd-kb").count() == 0, "победа с третьей попытки")
    # следующий день: новое слово, серия продолжается
    pg.clock.set_fixed_time("2027-03-11T12:00:00Z")
    pg.click("#arcBody [data-arc=back]"); pg.click("#homeWd")
    w2, _ = answer(pg)
    r.ok(w2 != w and pg.locator(".wd-kb").count() == 1, "на следующий день новое слово")
    typ(pg, w2)
    r.ok("Серия: 2 дн." in pg.inner_text("#wdEnd"), "серия 2 дня")
    # поражение
    pg.clock.set_fixed_time("2027-03-12T12:00:00Z")
    pg.click("#arcBody [data-arc=back]"); pg.click("#homeWd")
    w3, _ = answer(pg)
    for x in [x for x in words if x != w3][:6]: typ(pg, x)
    s = pg.evaluate(S)
    r.ok(w3.upper() in pg.inner_text("#wdEnd") and s["wd"]["st"] == 0 and s["wdS"]["best"] == 2 and s["wdS"]["w"] == 2, "шесть промахов: слово показано, серия сброшена, лучшая сохранена")
    # ещё слова в тот же день
    seen = [w3]
    for i in range(3):
        pg.click("[data-arc=wdx]")
        x = pg.evaluate(S + ".wdx.w"); seen.append(x)
        r.ok(pg.locator(".wd-kb").count() == 1 and pg.locator(".wd-c.w0,.wd-c.w1,.wd-c.w2").count() == 0, f"ещё слово {i + 1}: пустое поле")
        if i == 1:  # уход на главную посреди слова
            typ(pg, next(v for v in words if v != x))
            pg.click("#s-arc .top [data-arc=back]")
            r.ok("осталось: 5" in pg.inner_text("#homeWdS"), "на главной виден остаток попыток дополнительного слова")
            pg.reload(); pg.wait_for_function(READY, timeout=20000); pg.click("#homeWd")
            r.ok(pg.evaluate(S + ".wdx.w") == x and pg.locator(".wd-c.w0,.wd-c.w1,.wd-c.w2").count() == 5, "дополнительное слово продолжается после перезагрузки")
        if i == 2:
            for v in [v for v in words if v != x][:6]: typ(pg, v)
            r.ok(x.upper() in pg.inner_text("#wdEnd"), "проигранное дополнительное слово показано")
        else:
            typ(pg, x)
            r.ok("Угадали" in pg.inner_text("#wdEnd"), "дополнительное слово угадано")
    s = pg.evaluate(S)
    r.ok(len(set(seen)) == 4 and s["wdS"]["w"] == 4 and s["wdS"]["best"] == 2 and s["wd"]["st"] == 0, "слова разные, отгаданные посчитаны, серия дней не тронута")
    pg.clock.set_fixed_time("2027-03-13T12:00:00Z")
    pg.click("[data-arc=wdx]")
    w4, _ = answer(pg)
    r.ok("Слово дня" in pg.inner_text("#arcTitle"), "после полуночи «Ещё слово» открывает новое слово дня")
    typ(pg, w4)
    r.ok(pg.evaluate(S + ".wd.win"), "новое слово дня принимается")
    r.ok(not pg.errors, f"слово: нет ошибок консоли ({pg.errors[:3]})")

def tasks(r):
    pg = home(r, {"v": 1, "stars": 5, "day": DAY, "tasks": [{"k": "runs", "n": "a", "g": 2, "p": 1}, {"k": "ok", "n": "b", "g": 15, "p": 8}, {"k": "combo", "n": "c", "g": 6, "p": 0}]})
    r.ok("0 из 3" in pg.inner_text("#homeTasksN"), "гость видит задания дня")
    pg.click("#guestPlay")
    for i in range(10):
        pg.wait_for_function(f"document.querySelector('.arc-hud').textContent.trim().startsWith('{i+1} из')&&!document.querySelector('#arcBody .right')", timeout=5000)
        pg.evaluate(CLICK, i != 8)
        if i == 0: pg.clock.set_fixed_time(DAY + "T12:00:01Z")
    pg.wait_for_selector(".arc-big", timeout=5000)
    s = pg.evaluate(S)
    r.ok([t["p"] for t in s["tasks"]] == [2, 17, 8] and s["td"] == 1 and pg.locator("#arcDayAll").count() == 1, f"игра закрыла все три задания ({[t['p'] for t in s['tasks']]})")
    r.ok(s["stars"] == 5 and s["rec"]["cls"] == 9, "рекорд записан, незнакомые поля целы")
    pg.click("#arcBody [data-arc=back]"); pg.click("#homeTasks summary")
    r.ok("выполнены" in pg.inner_text("#homeTasksN") and "15/15" in pg.inner_text("#homeTasksB"), "на главной задания отмечены")
    pg.evaluate("()=>{arcDayGame('',5,5,0)}")
    r.ok(pg.evaluate(S + ".td") == 1, "за один день день засчитан один раз")
    pg.clock.set_fixed_time("2027-03-11T12:00:00Z")
    pg.evaluate("()=>{document.dispatchEvent(new Event('visibilitychange'))}")
    r.ok("0 из 3" in pg.inner_text("#homeTasksN"), "на следующий день задания новые")
    ks = pg.evaluate("Array.from({length:60},(_,i)=>hstr(new Date(Date.UTC(2027,0,1+i)).toISOString().slice(0,10))%4)")
    r.ok(len(set(ks)) == 4, "третье задание меняется, встречаются все четыре")
    r.ok(not pg.errors, f"задания: нет ошибок консоли ({pg.errors[:3]})")

def member(r):
    pg = r.page(login=True)
    pg.wait_for_function(READY, timeout=20000)
    pg.click(".playbig:visible")
    for i in range(10):
        pg.wait_for_function(f"game&&game.status==='q'&&(game.qi|0)==={i}&&!!me()&&me().aq!=={i}&&document.querySelectorAll('#opts .opt').length===4", timeout=25000)
        for _ in range(8):  # клик до готовности экрана игра не принимает
            pg.evaluate("ok=>{const a=bq(game,game.qi).a,b=[...document.querySelectorAll('#opts .opt')].find(o=>o.innerText.includes(a)===ok);b&&b.click()}", i < 7)
            try: pg.wait_for_function(f"game.status!=='q'||(game.qi|0)>{i}||me().aq==={i}", timeout=1500); break
            except Exception: pass
    pg.wait_for_function("document.body.dataset.scr==='s-end'", timeout=20000)
    pg.wait_for_function(S + ".tasks[0].p===1", timeout=10000)
    t = pg.evaluate(S + ".tasks")
    r.ok(t[1]["p"] == 7 and (t[2]["k"] != "combo" or t[2]["p"] == 7), f"обычная партия вошедшего идёт в задания ({[x['p'] for x in t]})")
    r.ok(not pg.errors, f"вошедший: нет ошибок консоли ({pg.errors[:3]})")

parts = {"word": word, "tasks": tasks, "member": member}
with Run("t_day") as r:
    for n in sys.argv[1:] or parts: parts[n](r)
