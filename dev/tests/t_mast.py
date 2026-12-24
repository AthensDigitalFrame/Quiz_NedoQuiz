"""Мастерство тем (S.mast) и карточка «Ваши знания»: уровни, что засчитывается, испорченные данные.
Запуск: python dev/tests/t_mast.py"""
import json
from harness import Run

READY = "document.body.dataset.scr==='s-home'&&(!!ME||document.body.classList.contains('guest'))"
S = "JSON.parse(localStorage.getItem('quiz_arc'))"
SUM = "()=>Object.values(" + S + ".mast||{}).reduce((a,v)=>[a[0]+v.n,a[1]+v.ok],[0,0])"
ROW = "c=>{const e=[...document.querySelectorAll('#arcMast .arc-task')].find(e=>e.querySelector('.tb').textContent.startsWith(TOPICS[c]));return e&&[e.querySelector('.tn').textContent,e.querySelector('.tp i').style.width,e.querySelector('.tb').textContent.includes('%')]}"
CLICK = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click();return x.c}"""

def home(r, save=None, **k):
    pg = r.page(**k)
    pg.wait_for_function(READY, timeout=20000)
    if save:
        pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps(save))
        pg.reload(); pg.wait_for_function(READY, timeout=20000)
    return pg

with Run("t_mast") as r:
    a = home(r)
    r.ok(not a.is_visible("#homeMast"), "без ответов кнопки нет")
    a.click("#guestPlay")
    c1 = a.evaluate(CLICK, True)
    a.wait_for_function("document.querySelector('.arc-hud').textContent.trim().startsWith('2 из')", timeout=5000)
    a.evaluate(CLICK, False)
    r.ok(a.evaluate(SUM) == [2, 1] and a.evaluate("c=>" + S + ".mast[c].ok", c1) == 1, "«Играть» гостя: оба ответа учтены, верный один")
    a.click("#s-arc .top [data-arc=back]"); a.click("#ayYes"); a.wait_for_function(READY)
    a.click("[data-arc='m:tf']"); a.click("#arcBody .opt >> nth=0"); a.wait_for_timeout(100)
    r.ok(a.evaluate(SUM)[0] == 3, "«Верю — не верю» засчитывается")
    a.click("#s-arc .top [data-arc=back]"); a.click("#ayYes"); a.wait_for_function(READY)
    a.click("#homeMast")
    r.ok("после 8 ответов" in a.inner_text("#arcKnow") and a.evaluate(ROW, c1)[0].startswith("ур. 0 · "), "мало ответов: подсказка вместо выводов")

    b = home(r, {"v": 1, "stars": 5, "kp": {"t": {"2": [20, 4], "3": [40, 36], "5": [10, 6]}},
                 "mast": {"2": {"n": 60, "ok": 45}, "3": {"n": 200, "ok": 150}, "5": {"n": 12, "ok": 9}, "8": {"n": 10, "ok": 10}, "9": "bad", "28": {"n": 99, "ok": 99}}})
    r.ok(b.inner_text("#homeMastS") == "уровней: 8 из 135", f"счёт уровней на главной ({b.inner_text('#homeMastS')})")
    b.click("#homeMast")
    got = {c: b.evaluate(ROW, c) for c in (2, 3, 5, 8, 9)}
    r.ok(got == {2: ["ур. 2 · 45/60", "50%", True], 3: ["ур. 5 · максимум", "100%", True], 5: ["ур. 0 · 9/10", "90%", True], 8: ["ур. 1 · 10/30", "0%", False], 9: ["ур. 0 · 0/10", "0%", False]}, f"уровни и полоски ({got})")
    r.ok(b.evaluate(ROW, 28) is None and b.locator("#arcMast .arc-task").count() == 27, "детских и особых тем в списке нет")
    t = b.inner_text("#arcKnow"); n = b.evaluate("[2,3,5].map(c=>TOPICS[c])")
    r.ok(n[1] in t.split("Стоит")[0] and n[0] in t.split("Стоит")[1] and n[2] not in t, "сильная и слабая темы названы, средняя нет")
    r.ok(b.evaluate("document.documentElement.scrollWidth<=innerWidth"), "экран не шире телефона")
    b.click("#arcKnow [data-arc='m:weak']"); b.wait_for_selector("#arcBody .opt"); b.evaluate(CLICK, True)
    s = b.evaluate(S)
    r.ok(b.evaluate(SUM) == [381, 313] and s["kp"]["t"]["2"] == [21, 5] and s["stars"] == 5, "тренировка уровни не повышает, другие поля целы")

    m = home(r, {"v": 1, "kp": {"t": {"2": [20, 12]}}}, login=True)
    r.ok(m.inner_text("#homeMastS") == "уровней: 1 из 135", "прежние ответы учтены при первом входе")
    m.click(".playbig:visible")
    m.wait_for_function("game&&game.status==='q'&&!!me()&&document.querySelectorAll('#opts .opt').length===4", timeout=25000)
    for _ in range(8):  # клик до готовности экрана игра не принимает
        m.evaluate("()=>{const a=bq(game,0).a,b=[...document.querySelectorAll('#opts .opt')].find(o=>o.innerText.includes(a));b&&b.click()}")
        try: m.wait_for_function("game.status!=='q'||me().aq===0", timeout=1500); break
        except Exception: pass
    m.wait_for_function("(game.qi|0)===1&&game.status==='q'", timeout=25000)
    r.ok(m.evaluate(SUM) == [21, 13], f"обычная партия: ответ засчитан один раз ({m.evaluate(SUM)})")

    err = a.errors + b.errors + m.errors
    r.ok(not err, f"нет ошибок консоли ({err[:3]})")
