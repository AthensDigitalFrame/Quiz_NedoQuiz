"""«Выживание» и «Верю — не верю»: жизни, время на вопрос, штраф, рекорды, доступ гостю.
Запуск: python dev/tests/t_modes.py"""
from harness import Run

SURV = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click();return x.d}"""
TF = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,a=document.querySelector('.arc-ans b').textContent,
 x=BANK.find(x=>x.q===q&&[x.a,...x.w].includes(a)),yes=a===x.a;
 document.querySelectorAll('#arcBody .opt')[(yes===ok)?0:1].click();return yes}"""
SEC = "+document.querySelector('#arcT').textContent"

PTS = [0]

def turn(pg, js, ok):
    pg.wait_for_function("document.querySelector('#arcBody .opt')&&!document.querySelector('#arcBody .right')", timeout=5000)
    if ok: PTS[0] += 1 + pg.locator("#arcTh").count()  # вопрос темы недели даёт 2 очка
    v = pg.evaluate(js, ok)
    pg.wait_for_function("!document.querySelector('#arcBody .right')", timeout=5000)
    return v

with Run("t_modes") as r:
    pg = r.page()
    pg.wait_for_function("document.body.classList.contains('guest')&&document.body.dataset.scr==='s-home'", timeout=20000)
    # Выживание
    pg.click("#homeSurv")
    r.ok(pg.evaluate("document.body.dataset.scr") == "s-arc" and pg.inner_text("#arcL").count("❤") == 3, "гость начинает «Выживание» с тремя жизнями")
    lv = [turn(pg, SURV, True) for _ in range(4)]
    r.ok(lv[:3] == ["e"] * 3 and lv[3] == "m", f"сложность растёт ({lv})")
    r.ok(pg.evaluate(SEC) >= 19, "на каждый вопрос снова 20 секунд")
    turn(pg, SURV, False)
    r.ok(pg.inner_text("#arcL").count("❤") == 2 and pg.evaluate(SEC) >= 19, "ошибка забирает жизнь, а не время")
    pg.wait_for_function("document.querySelector('#arcL').textContent.split('❤').length-1===1", timeout=26000)
    r.ok(True, "время вышло без ответа — минус жизнь")
    pg.wait_for_function("!document.querySelector('#arcBody .right')", timeout=5000)
    turn(pg, SURV, False)
    sv = PTS[0]; PTS[0] = 0
    r.ok(pg.inner_text(".arc-big") == str(sv), "жизни кончились: итог равен счёту")
    pg.click("#arcBody [data-arc=back]")
    r.ok(f"рекорд: {sv}" in pg.inner_text("#homeSurv") and "рекорд" not in pg.inner_text("#homeBlitz"), "рекорд только у своего режима")
    # Верю — не верю
    pg.click("#homeTf")
    r.ok(pg.locator("#arcBody .opt").count() == 2, "«Верю — не верю»: две кнопки")
    ys = [turn(pg, TF, True) for _ in range(12)]
    r.ok(pg.inner_text("#arcS") == str(PTS[0]), "12 верных ответов засчитаны")
    r.ok(len(set(ys)) == 2, f"бывают и верные, и неверные утверждения ({ys.count(True)} из 12 верных)")
    a = pg.evaluate(SEC); turn(pg, TF, False); b = pg.evaluate(SEC)
    r.ok(5 <= a - b <= 7, f"ошибка забирает 5 секунд ({a} → {b})")
    for _ in range(14):
        if pg.locator(".arc-big").count(): break
        turn(pg, TF, False)
    r.ok(pg.inner_text(".arc-big") == str(PTS[0]), "время вышло: итог равен счёту")
    r.ok(pg.evaluate("JSON.stringify(JSON.parse(localStorage.quiz_arc).rec)") == '{"surv":%d,"tf":%d}' % (sv, PTS[0]), "рекорды сохранены раздельно")
    r.ok(pg.evaluate("__confirms") == 0, "системные окна не вызывались")
    r.ok(not pg.errors, f"нет ошибок консоли ({pg.errors[:3]})")
    r.ok(not pg.external, f"нет внешних запросов ({pg.external[:3]})")
