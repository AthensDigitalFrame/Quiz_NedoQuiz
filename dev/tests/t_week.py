"""Тема недели (×2 в быстрых режимах, кроме «Играть») и награды за серию дней.
Запуск: python dev/tests/t_week.py [theme|streak|member]"""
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

L = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18, 19, 20, 21, 23, 33, 34, 35]

def ready(pg): pg.wait_for_function("document.querySelector('#arcBody .opt')&&!document.querySelector('#arcBody .right')", timeout=5000)

def theme(r):
    pg = home(r)
    pg.clock.set_fixed_time("2027-03-08T00:00:00Z")
    names = pg.evaluate("Array.from({length:26},(_,i)=>shuffled(%s,rng(hstr('theme')))[(weekId()+i)%%25])" % L)
    r.ok(len(set(names[:25])) == 25 and names[25] == names[0], "25 недель подряд темы не повторяются")
    shown = {}
    for d in ("2027-03-08", "2027-03-14", "2027-03-15"):  # понедельник, воскресенье, следующий понедельник
        pg.clock.set_fixed_time(d + "T12:00:00Z"); pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        shown[d] = pg.inner_text("#homeThm")
    a, b, c = shown.values()
    r.ok(a == b != c and pg.evaluate("i=>TOPICS[i]", names[0]) in a, f"тема меняется в понедельник ({a[:40]} / {c[:40]})")
    few = pg.evaluate(f"{L}"+".filter(c=>!TOPICS[c]||!inTopic({c},-1)||BANK.filter(x=>x.c===c&&!x.i&&x.q.length<=150).length<80)")
    r.ok(few == [], f"в каждой теме недели хватает вопросов ({few})")
    # выживание с подставленным выбором: Math.random=0 всегда берёт тему недели
    pg.evaluate("window.__r=Math.random;Math.random=()=>0")
    pg.click("#homeSurv"); ready(pg)
    r.ok(pg.locator("#arcTh").count() == 1, "вопрос темы недели помечен")
    pg.evaluate(CLICK, True); r.ok(pg.inner_text("#arcS") == "2", "верный ответ по теме — 2 очка")
    pg.wait_for_function("!document.querySelector('#arcBody .right')"); pg.evaluate("Math.random=()=>.99")
    ready(pg)
    for _ in range(3):
        pg.evaluate(CLICK, False)
        pg.wait_for_function("document.querySelector('.arc-big')||!document.querySelector('#arcBody .right')", timeout=5000)
    s = pg.evaluate(S)
    r.ok(pg.inner_text(".arc-big") == "2" and "+1" in pg.inner_text("#arcThN") and pg.inner_text(".arc-stats b >> nth=0") == "1", "итог: 2 очка, верных 1, прибавка показана")
    r.ok(s["rec"]["surv"] == 2 and s["tasks"][1]["p"] == 1, "рекорд по очкам, задания дня по верным ответам")
    # «Играть»: темы недели нет
    pg.evaluate("Math.random=()=>0"); pg.click("#arcBody [data-arc=back]"); pg.click("#guestPlay"); ready(pg)
    r.ok(pg.locator("#arcTh").count() == 0, "в «Играть» пометки нет")
    pg.evaluate(CLICK, True); r.ok(pg.inner_text("#arcS") == "1", "в «Играть» верный ответ — 1 очко")
    r.ok(not pg.errors, f"тема: нет ошибок консоли ({pg.errors[:3]})")

def streak(r):
    pg = home(r)
    r.ok("чтобы начать серию" in pg.inner_text("#streak") and "🥉 на 3-й" in pg.inner_text("#streak"), "гость видит серию и первую награду")
    day = lambda d: (pg.clock.set_fixed_time(d + "T12:00:00Z"), pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))"))
    play = lambda: pg.evaluate("arcDayGame('',1,1,0)")
    day("2027-03-10"); r.ok(play()["sk"] == [] and "1 день" in pg.inner_text("#streak"), "первый день засчитан")
    play(); r.ok(pg.evaluate(S + ".sk.n") == 1, "вторая игра за день серию не растит")
    day("2027-03-11"); r.ok("Сыграйте сегодня" in pg.inner_text("#streak"), "на второй день просит сыграть"); play()
    day("2027-03-12"); r.ok(play()["sk"] == [3] and "3 дня" in pg.inner_text("#streak") and "награды: 🥉" in pg.inner_text("#streak") and "🥈 на 7-й" in pg.inner_text("#streak"), "третий день: награда, дальше седьмой")
    day("2027-03-14"); r.ok("чтобы начать серию" in pg.inner_text("#streak") and "🥉" in pg.inner_text("#streak"), "пропуск дня: серия сброшена, награда осталась")
    for d in (14, 15, 16): day(f"2027-03-{d}"); last = play()
    s = pg.evaluate(S)["sk"]
    r.ok(last["sk"] == [] and s["n"] == 3 and s["b"] == 3, "одна награда дважды не даётся")
    # награда на экране итогов
    pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps({"v": 1, "sk": {"n": 6, "b": 6, "l": "2027-03-16", "g": {"3": 1}, "x": 5}}))
    day("2027-03-17"); pg.reload(); pg.wait_for_function(READY, timeout=20000)
    pg.click("#homeSurv")
    for _ in range(3):
        ready(pg); pg.evaluate(CLICK, False)
        pg.wait_for_function("document.querySelector('.arc-big')||!document.querySelector('#arcBody .right')", timeout=5000)
    s = pg.evaluate(S)["sk"]
    r.ok("7 дней подряд" in pg.inner_text("#arcSkN") and "🥈" in pg.inner_text("#arcSkN") and s["g"] == {"3": 1, "7": 1} and s["x"] == 5, "седьмой день: награда в итогах раунда, незнакомые поля целы")
    r.ok(not pg.errors, f"серия: нет ошибок консоли ({pg.errors[:3]})")

def member(r):
    pg = r.page(login=True)
    pg.wait_for_function(READY, timeout=20000)
    pg.wait_for_function("!!ACH&&document.querySelector('#streak').textContent.includes('начать серию')", timeout=10000)
    r.ok(True, "вошедший видит серию на главной (раньше не рисовалась)")
    pg.evaluate("ACH.streak=6;ACH.lastDay=prevDay(dayKey());drawDays()")
    r.ok("6 дней" in pg.inner_text("#streak") and "Сыграйте сегодня" in pg.inner_text("#streak"), "серия обычных партий учитывается")
    e = pg.evaluate("()=>{const f=window.arcSk;delete window.arcSk;try{drawHome();return ''}catch(e){return String(e)}finally{window.arcSk=f}}")
    r.ok(e == "", f"главная рисуется, пока модуль быстрых режимов ещё не загружен {e}")
    got = pg.evaluate("arcDayGame('',1,1,0).sk")
    r.ok(got == [3, 7] and "7 дней" in pg.inner_text("#streak"), f"быстрый режим продолжает ту же серию ({got})")
    r.ok(not pg.errors, f"вошедший: нет ошибок консоли ({pg.errors[:3]})")

parts = {"theme": theme, "streak": streak, "member": member}
with Run("t_week") as r:
    for n in sys.argv[1:] or parts: parts[n](r)
