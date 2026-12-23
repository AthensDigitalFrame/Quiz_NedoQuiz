"""История ответов по темам (kp.t в quiz_arc): гость, вошедший, починка испорченных данных.
Запуск: python dev/tests/t_topics.py"""
import json
from harness import Run

KP = "(JSON.parse(localStorage.getItem('quiz_arc')||'{}').kp||{t:{}})"
SUM = "()=>Object.values(" + KP + ".t).reduce((a,v)=>[a[0]+v[0],a[1]+v[1]],[0,0])"
CLICK = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click();return x.c}"""
READY = "document.body.dataset.scr==='s-home'&&(!!ME||document.body.classList.contains('guest'))"

def home(r, save=None, **k):
    pg = r.page(**k)
    pg.wait_for_function(READY, timeout=20000)
    if save:
        pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps(save))
        pg.reload(); pg.wait_for_function(READY, timeout=20000)
    return pg

with Run("t_topics") as r:
    a = home(r, {"v": 1, "rec": {"blitz": 7}, "stars": 5, "kp": {"e": "101", "t": {"3": "bad", "5": [4, 2]}}})
    a.click("#guestPlay")
    c1 = a.evaluate(CLICK, True)
    a.wait_for_function("document.querySelector('.arc-hud').textContent.trim().startsWith('2 из')", timeout=5000)
    c2 = a.evaluate(CLICK, False)
    want = {"5": [4, 2]}
    for c, ok in ((c1, 1), (c2, 0)):
        v = want.setdefault(str(c), [0, 0]); v[0] += 1; v[1] += ok
    s = a.evaluate("JSON.parse(localStorage.getItem('quiz_arc'))")
    r.ok(s["kp"]["t"] == want, f"гость: верный и неверный ответ записаны в свои темы, испорченная тема убрана ({s['kp']['t']})")
    r.ok(s["rec"]["blitz"] == 7 and s["stars"] == 5 and s["kp"]["e"] == "101", "рекорды и незнакомые поля сохранены")

    b = home(r)
    b.click("[data-arc='m:tf']"); b.click("#arcBody .opt >> nth=0"); b.wait_for_timeout(100)
    r.ok(b.evaluate(SUM) == [0, 0], "«Верю — не верю» в историю не идёт")

    m = home(r, login=True)
    m.click(".playbig:visible")
    m.wait_for_function("game&&game.status==='q'&&!!me()&&document.querySelectorAll('#opts .opt').length===4", timeout=25000)
    for _ in range(8):  # клик до готовности экрана игра не принимает
        m.evaluate("()=>{const a=bq(game,0).a,b=[...document.querySelectorAll('#opts .opt')].find(o=>o.innerText.includes(a));b&&b.click()}")
        try: m.wait_for_function("game.status!=='q'||me().aq===0", timeout=1500); break
        except Exception: pass
    m.wait_for_function("(game.qi|0)===1&&game.status==='q'", timeout=25000)
    r.ok(m.evaluate(SUM) == [1, 1], "вошедший: ответ записан один раз")

    err = a.errors + b.errors + m.errors
    r.ok(not err, f"нет ошибок консоли ({err[:3]})")
