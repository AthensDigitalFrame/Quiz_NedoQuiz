"""«Мои ошибки» (интервальный повтор) и «Избранное»: гость, вошедший, испорченные данные.
Запуск: python dev/tests/t_train.py [guest|sched|member]"""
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

def ready(pg): pg.wait_for_function("document.querySelector('#arcBody .opt')&&!document.querySelector('#arcBody .right')", timeout=5000)
def turn(pg, ok):
    ready(pg); pg.evaluate(CLICK, ok)
    pg.wait_for_function("document.querySelector('.arc-big')||!document.querySelector('#arcBody .right')", timeout=5000)

def guest(r):
    pg = home(r, {"v": 1, "fav": "bad", "mis": [1], "stars": 5})
    r.ok(not pg.is_visible("#homeTrain"), "пока пусто, кнопок на главной нет, испорченные данные не мешают")
    pg.click("#guestPlay"); ready(pg)
    pg.click(".arc-fav"); r.ok(pg.inner_text(".arc-fav") == "★", "вопрос отмечен звёздочкой")
    for i in range(10): turn(pg, i not in (2, 5))
    s = pg.evaluate(S); base = {k: s[k] for k in ("rec", "tot", "runs", "tasks", "sk", "kp")}
    r.ok(len(s["mis"]) == 2 and all(v == {"s": 0, "d": DAY} for v in s["mis"].values()) and len(s["fav"]) == 1 and s["stars"] == 5, "две ошибки в очереди на сегодня, один вопрос в избранном")
    r.ok(pg.locator("#arcBody .card .arc-fav").count() == 2, "звёздочки есть у вопросов в итогах")
    pg.click("#arcBody [data-arc=back]")
    r.ok("к повтору: 2" in pg.inner_text("#homeMis") and "вопросов: 1" in pg.inner_text("#homeFav"), "кнопки на главной со счётом")
    pg.click("#homeMis"); ready(pg)
    r.ok(pg.locator("#arcT").count() == 0 and "1 из 2" in pg.inner_text(".arc-hud"), "тренировка без таймера")
    pg.clock.set_fixed_time(DAY + "T12:00:00Z")
    turn(pg, True); turn(pg, False)
    s = pg.evaluate(S)
    r.ok(sorted((v["s"], v["d"]) for v in s["mis"].values()) == [(0, "2027-03-11"), (1, "2027-03-13")], f"верный вернётся через 3 дня, неверный завтра ({s['mis']})")
    r.ok({k: s[k] for k in base} == base, "рекорды, задания, серия и история тем не изменились")
    r.ok("всё повторено" in pg.inner_text("#arcMisN") and pg.locator("[data-arc='m:mis']:visible").count() == 0, "на сегодня очередь пуста")
    pg.click("#arcBody [data-arc=back]")
    r.ok(pg.is_disabled("#homeMis"), "кнопка неактивна до следующего повтора")
    pg.click("#homeFav"); turn(pg, False)
    r.ok(len(pg.evaluate(S)["mis"]) == 3, "ошибка в избранном попадает в «Мои ошибки»")
    pg.click("#arcBody .card .arc-fav"); pg.click("#arcBody [data-arc=back]")
    r.ok(not pg.is_visible("#homeFav") and pg.is_visible("#homeMis"), "снятая звёздочка убирает вопрос из избранного")
    r.ok(not pg.errors and pg.evaluate("__confirms") == 0, f"гость: нет ошибок консоли ({pg.errors[:3]})")

def sched(r):
    pg = home(r)
    ks = pg.evaluate("[BANK.find(x=>x.i),BANK[0]].map(x=>hstr(x.q)+':'+(x.i||''))")
    pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps({"v": 1, "mis": {ks[0]: {"s": 0, "d": DAY}, "999:нет": {"s": 0, "d": DAY}}}))
    pg.reload(); pg.wait_for_function(READY, timeout=20000)
    r.ok("к повтору: 1" in pg.inner_text("#homeMis"), "вопрос, которого нет в банке, не считается")
    pg.click("#homeMis"); ready(pg)
    pg.wait_for_function("(i=>i&&i.complete&&i.naturalWidth>0)(document.querySelector('#arcBody .qimg'))", timeout=5000)
    r.ok(True, "картинка вопроса загружена")
    pg.click("#s-arc .top [data-arc=back]"); pg.click("#ayYes"); pg.wait_for_function(READY)
    got = pg.evaluate("""()=>{const x=BANK[0],k=hstr(x.q)+':',o=[],R=()=>JSON.parse(localStorage.getItem('quiz_arc')).mis[k];
      misNote(x,false);for(let i=0;i<5;i++){misNote(x,true,true);const e=R();o.push(e?e.d:null)}return o}""")
    r.ok(got == ["2027-03-13", "2027-03-17", "2027-03-24", "2027-04-09", None], f"повторы через 3, 7, 14, 30 дней, потом усвоен ({got})")
    n = pg.evaluate("()=>{BANK.slice(0,320).forEach(x=>misNote(x,false));BANK.slice(0,210).forEach(x=>favHas(hstr(x.q)+':'+(x.i||''))||favTog(hstr(x.q)+':'+(x.i||'')));const s=JSON.parse(localStorage.getItem('quiz_arc'));return[Object.keys(s.mis).length,s.fav.length]}")
    r.ok(n == [300, 200], f"очередь и избранное ограничены ({n})")
    pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"); pg.click("#homeMis"); ready(pg)
    r.ok("1 из 10" in pg.inner_text(".arc-hud"), "за раз не больше 10 вопросов")
    r.ok(not pg.errors, f"сроки: нет ошибок консоли ({pg.errors[:3]})")

def member(r):
    pg = r.page(login=True)
    pg.wait_for_function(READY, timeout=20000)
    pg.click(".playbig:visible")
    pg.wait_for_function("game&&game.status==='q'&&!!me()&&document.querySelectorAll('#opts .opt').length===4", timeout=25000)
    for _ in range(8):  # клик до готовности экрана игра не принимает
        pg.evaluate("()=>{const a=bq(game,0).a,b=[...document.querySelectorAll('#opts .opt')].find(o=>!o.innerText.includes(a));b&&b.click()}")
        try: pg.wait_for_function("game.status!=='q'||me().aq===0", timeout=1500); break
        except Exception: pass
    pg.wait_for_function("(game.qi|0)===1&&game.status==='q'", timeout=25000)
    r.ok(pg.evaluate("Object.keys(" + S + ".mis)[0]===hstr(bq(game,0).q)+':'+(bq(game,0).i||'')"), "ошибка в обычной партии попала в очередь")
    h = pg.evaluate("()=>{const d=document.createElement('div');d.innerHTML=revItem(0,REC[code][0]);const b=d.querySelector('[data-act=fav]');const v=[b.textContent];favTog(b.dataset.k);d.innerHTML=revItem(0,REC[code][0]);v.push(d.querySelector('[data-act=fav]').textContent);return v}")
    r.ok(h == ["☆", "★"], "в разборе партии есть звёздочка")
    r.ok(not pg.errors, f"вошедший: нет ошибок консоли ({pg.errors[:3]})")

parts = {"guest": guest, "sched": sched, "member": member}
with Run("t_train") as r:
    for n in sys.argv[1:] or parts: parts[n](r)
