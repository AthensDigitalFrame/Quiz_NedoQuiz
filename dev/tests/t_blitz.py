"""«Блиц на время»: гость без регистрации, счёт, штраф, пауза на окне выхода, рекорд, повтор.
Запуск: python dev/tests/t_blitz.py"""
from harness import Run

CLICK = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click();return x.c}"""
SEC = "+document.querySelector('#arcT').textContent"

PTS = [0]

def turn(pg, ok):
    pg.wait_for_function("document.querySelectorAll('#arcBody .opt').length===4&&!document.querySelector('#arcBody .right')", timeout=5000)
    if ok: PTS[0] += 1 + pg.locator("#arcTh").count()  # вопрос темы недели даёт 2 очка
    c = pg.evaluate(CLICK, ok)
    pg.wait_for_function("!document.querySelector('#arcBody .right')", timeout=5000)
    return c

with Run("t_blitz") as r:
    pg = r.page()
    pg.wait_for_function("document.body.classList.contains('guest')&&document.body.dataset.scr==='s-home'", timeout=20000)
    r.ok(pg.locator("#polBtn,#s-polina,#s-film").count() == 0 and "Полин" not in pg.inner_text("#s-home"), "комнаты «для Полины» нет")
    pg.click("#homeBlitz")
    r.ok(pg.evaluate("document.body.dataset.scr") == "s-arc", "гость начинает раунд без регистрации")
    cs = [turn(pg, True) for _ in range(3)]
    r.ok(pg.inner_text("#arcS") == str(PTS[0]) and "×3" in pg.inner_text("#arcCmb"), "3 верных: счёт верный, серия ×3")
    r.ok(all(c < 37 and c not in (22, 25, 26, 27, 28, 29, 30, 31, 32) for c in cs), f"темы допустимые ({cs})")
    a = pg.evaluate(SEC); turn(pg, False); b = pg.evaluate(SEC)
    r.ok(5 <= a - b <= 7, f"ошибка забирает 5 секунд ({a} → {b})")
    r.ok(pg.inner_text("#arcS") == str(PTS[0]) and pg.inner_text("#arcCmb") == "", "ошибка сбрасывает серию, счёт сохраняется")
    pg.click("#s-arc .top [data-arc=back]"); pg.wait_for_selector(".dlgbg")
    a = pg.evaluate(SEC); pg.wait_for_timeout(2200); b = pg.evaluate(SEC)
    r.ok(a == b, "окно выхода останавливает время")
    pg.click("#ayNo"); pg.wait_for_timeout(1300)
    r.ok(pg.evaluate(SEC) < a, "«Играть дальше» продолжает раунд")
    for _ in range(14):
        if pg.locator(".arc-big").count(): break
        try: turn(pg, False)
        except Exception: pg.wait_for_timeout(300)
    r.ok(pg.inner_text(".arc-big") == str(PTS[0]), "время вышло: итог равен счёту")
    r.ok(pg.evaluate("JSON.parse(localStorage.quiz_arc).rec.blitz") == PTS[0], "рекорд сохранён")
    pg.click("#arcBody [data-arc='m:blitz']")
    r.ok(pg.evaluate(SEC) >= 59 and f"рекорд: {PTS[0]}" in pg.inner_text("#arcBody"), "«Ещё раз» начинает новый раунд, рекорд виден")
    pg.click("#s-arc .top [data-arc=back]"); pg.click("#ayYes")
    pg.wait_for_function("document.body.dataset.scr==='s-home'")
    r.ok(f"рекорд: {PTS[0]}" in pg.inner_text("#homeBlitz"), "выход ведёт на главную, рекорд на кнопке")
    pg.click("#s-home .mode[data-m=evening] .btn >> nth=0")
    r.ok(pg.evaluate("document.body.dataset.scr") == "s-auth", "режимы для компании гостю предлагают регистрацию")
    pool = pg.evaluate("BANK.filter(x=>x.c>36&&inTopic(x,-1)).length")
    r.ok(pool == 0, "темы 37+ не входят в общий микс")
    r.ok(pg.evaluate("__confirms") == 0, "системные окна не вызывались")
    r.ok(not pg.errors, f"нет ошибок консоли ({pg.errors[:3]})")
    r.ok(not pg.external, f"нет внешних запросов ({pg.external[:3]})")
