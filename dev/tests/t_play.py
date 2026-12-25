"""«Играть»: гость без аккаунта (10 вопросов на устройстве) и вошедший игрок (партия из 10, рейтинг по прежней шкале).
Запуск: python dev/tests/t_play.py"""
import sys
from harness import Run

G = "[...__db.values()].filter(r=>r.col==='games').pop().data"
ARC = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],
 t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));
 b[t.findIndex(o=>(o===x.a)===ok)].click()}"""

def guest(r):
    pg = r.page()
    pg.wait_for_function("document.body.classList.contains('guest')&&document.body.dataset.scr==='s-home'", timeout=20000)
    r.ok(pg.locator(".playbig:visible").count() == 1, "у гостя одна большая кнопка «Играть»")
    pg.click("#guestPlay")
    r.ok("1 из 10" in pg.inner_text(".arc-hud") and 18 <= int(pg.inner_text("#arcT")) <= 20, "гость играет сразу: 10 вопросов по 20 секунд")
    for i in range(10):
        pg.wait_for_function(f"document.querySelector('.arc-hud').textContent.trim().startsWith('{i+1} из')&&!document.querySelector('#arcBody .right')", timeout=5000)
        pg.evaluate(ARC, i not in (2, 5))
    pg.wait_for_selector(".arc-big", timeout=5000)
    r.ok(pg.inner_text(".arc-big") == "8 из 10", "итог 8 из 10")
    r.ok(pg.locator("#arcBody .card p b").count() == 2, "показаны верные ответы на 2 ошибки")
    r.ok(pg.evaluate("![...__db.keys()].length"), "в базу ничего не записано")
    pg.click("#arcBody [data-guest=up]")
    r.ok(pg.evaluate("document.body.dataset.scr") == "s-auth", "из итогов можно перейти к регистрации")
    r.ok(not pg.errors, f"гость: нет ошибок консоли ({pg.errors[:3]})")

def play(pg, good):
    """Партия вошедшего: good верных из 10."""
    for i in range(10):
        pg.wait_for_function(f"game&&game.status==='q'&&(game.qi|0)==={i}&&!!me()&&me().aq!=={i}&&document.querySelectorAll('#opts .opt').length===4", timeout=25000)
        for _ in range(8):  # клик до готовности экрана игра не принимает
            pg.evaluate("""ok=>{const a=bq(game,game.qi).a,b=[...document.querySelectorAll('#opts .opt')].find(o=>o.innerText.includes(a)===ok);b&&b.click()}""", i < good)
            try: pg.wait_for_function(f"game.status!=='q'||(game.qi|0)>{i}||me().aq==={i}", timeout=1500); break
            except Exception: pass
    pg.wait_for_function("document.body.dataset.scr==='s-end'", timeout=20000)

def member(r):
    pg = r.page(login=True)
    pg.wait_for_function("document.body.dataset.scr==='s-home'&&!!ME", timeout=20000)
    r.ok(pg.locator("#guestPlay").is_hidden() and pg.locator(".playbig:visible").count() == 1, "у вошедшего обычная кнопка «Играть»")
    pg.click(".playbig:visible")
    pg.wait_for_function("game&&game.status==='q'", timeout=20000)
    g = pg.evaluate(f"({{n:{G}.n,l:{G}.qs.length,t:{G}.time}})")
    r.ok(g == {"n": 10, "l": 10, "t": 20}, f"партия: 10 вопросов по 20 секунд ({g})")
    pg.wait_for_selector("#opts .opt", timeout=10000)
    q = pg.text_content("#qno"); n = pg.locator("#steps i").count()
    r.ok(q.startswith("Вопрос 1 из 10") and n == 10, f"на экране «Вопрос 1 из 10», 10 делений ({q!r}, {n})")
    play(pg, 7)
    pg.wait_for_timeout(1000)  # итог сначала виден сразу, затем счётчики пробегают от нуля
    pg.wait_for_function("!document.querySelector('#endBody [data-cu]')", timeout=10000)
    t = pg.inner_text("#endBody")
    r.ok("7 из 10" in t and "+21" in t, f"итог: 7 из 10, рейтинг +21 ({' '.join(t.split())[:90]})")
    pts = pg.evaluate("me().pts")
    r.ok(7 * 75 <= pts <= 7 * 150, f"очки по прежней шкале: 7 верных = {pts}")
    pg.wait_for_function("[...__db.keys()].some(k=>k.startsWith('stats/solo/players/'))", timeout=10000)
    s = pg.evaluate("[...__db.values()].find(r=>r.path.startsWith('stats/solo/players/')).data")
    r.ok(s["r"] == 1021 and s["best"] == pts, f"рейтинг и рекорд записаны ({s['r']}, {s['best']})")
    r.ok(not pg.errors, f"вошедший: нет ошибок консоли ({pg.errors[:3]})")

def rules(r):
    pg = r.page(login=True, age="k2")
    pg.wait_for_function("document.body.dataset.scr==='s-home'&&!!ME", timeout=20000)
    mk = "async a=>{curTopic=a[0];if(a[1])ME.age='';const c=await makeGame(a[2],[],a[3]);const d=__db.get('games/'+c).data;return [d.qs.length,d.time,d.n||0]}"
    r.ok(pg.evaluate(mk, [-1, False, "solo", None]) == [10, 20, 10], "старый детский профиль играет как все: 20 секунд")
    r.ok(pg.evaluate(mk, [38, True, "solo", None]) == [10, 45, 10], "ребусы: 45 секунд на вопрос")
    v = [pg.evaluate(mk, [-1, True, m, None])[0::2] for m in ("evening", "pvp", "blitz", "duel")]
    r.ok(v == [[15, 0]] * 4, f"в остальных режимах по-прежнему 15 вопросов ({v})")
    r.ok(pg.evaluate("async()=>{const q=pickQs(-1,QP_PLAN),c=await makeGame('solo',[],{qs:q,ch:'x'}),d=__db.get('games/'+c).data;return [d.qs.length,d.time,d.n||0,tn(d)]}") == [15, 45, 0, 15], "ответ на вызов: 15 вопросов по 45 секунд, как раньше")
    d = pg.evaluate("[0,5,7,10].map(k=>Math.round((k15(k,10)-7)*6)).concat([0,7,15].map(k=>Math.round((k15(k,15)-7)*6)))")
    r.ok(d == [-42, 3, 21, 48, -42, 0, 48], f"границы рейтинга прежние: от −42 до +48 ({d})")
    lv = pg.evaluate("pickQs(-1,QP_PLAN,10).map(i=>BANK[i]?BANK[i].d:'?').join('')")
    r.ok(lv[0] == "e" and lv[-1] == "h", f"от лёгких к сложным ({lv})")
    r.ok(not pg.errors, f"правила: нет ошибок консоли ({pg.errors[:3]})")

parts = {"guest": guest, "member": member, "rules": rules}
with Run("t_play") as r:
    for n in sys.argv[1:] or parts: parts[n](r)
