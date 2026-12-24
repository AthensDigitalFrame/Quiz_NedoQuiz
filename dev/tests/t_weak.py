"""«Слабые темы»: какие темы считаются слабыми, состав тренировки, что она меняет.
Запуск: python dev/tests/t_weak.py"""
import json
from collections import Counter
from harness import Run

READY = "document.body.dataset.scr==='s-home'&&(!!ME||document.body.classList.contains('guest'))"
S = "JSON.parse(localStorage.getItem('quiz_arc'))"
Q = """()=>{const q=document.querySelector('#arcBody .arc-q').textContent,t=[...document.querySelectorAll('#arcBody .opt .pt')].map(b=>b.textContent);
 return BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)))}"""
# 2, 3, 5, 8 слабые (5 — самая сильная из них), 4 ровно 60 %, 6 мало ответов, 22 удалена, 25 и 28 особые, 99 нет
KP = {"2": [10, 1], "3": [10, 2], "8": [8, 3], "5": [100, 50], "4": [10, 6], "6": [7, 0], "22": [20, 0], "25": [20, 0], "28": [20, 0], "99": [20, 0]}

def home(r, save, **k):
    pg = r.page(**k)
    pg.wait_for_function(READY, timeout=20000)
    if save:
        pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps(save))
        pg.reload(); pg.wait_for_function(READY, timeout=20000)
    return pg

def play(pg, good):
    seen = []
    for i in range(10):
        pg.wait_for_function("n=>{const h=document.querySelector('.arc-hud');return h&&h.textContent.trim().startsWith(n+' из 10')}", arg=i + 1, timeout=5000)
        x = pg.evaluate(Q); seen.append(x)
        pg.evaluate("([a,ok])=>[...document.querySelectorAll('#arcBody .opt')].find(b=>(b.querySelector('.pt').textContent===a)===ok).click()", [x["a"], good(i)])
    pg.wait_for_selector(".arc-big", timeout=5000)
    return seen

with Run("t_weak") as r:
    a = home(r, None)
    r.ok(not a.is_visible("#homeWeak"), "без истории кнопки нет")

    b = home(r, {"v": 1, "kp": {"t": KP}, "rec": {"blitz": 7}})
    names = b.evaluate("[2,3,8].map(c=>TOPICS[c]).join(', ')")
    r.ok(b.is_visible("#homeWeak") and b.inner_text("#homeWeakS") == names, f"три самые слабые темы по порядку ({b.inner_text('#homeWeakS')})")
    r.ok(b.evaluate("document.documentElement.scrollWidth<=innerWidth"), "главная не шире экрана")
    s0 = b.evaluate(S)
    b.click("#homeWeak")
    r.ok(b.locator("#arcT").count() == 0, "без таймера")
    qs = play(b, lambda i: i != 4)
    cnt = Counter(x["c"] for x in qs)
    r.ok(sorted(cnt) == [2, 3, 8] and max(cnt.values()) - min(cnt.values()) <= 1, f"вопросы поровну из слабых тем ({dict(cnt)})")
    r.ok(len({x["q"] for x in qs}) == 10, "вопросы не повторяются")
    s = b.evaluate(S)
    r.ok(sum(v[0] for v in s["kp"]["t"].values()) - sum(v[0] for v in s0["kp"]["t"].values()) == 10
         and sum(v[1] for v in s["kp"]["t"].values()) - sum(v[1] for v in s0["kp"]["t"].values()) == 9, "ответы идут в историю тем")
    r.ok(s["rec"] == {"blitz": 7} and s["tot"] == s["runs"] == s["sk"]["n"] == 0 and all(t["p"] == 0 for t in s["tasks"]), "рекорды, задания и серия не изменились")
    r.ok(len(s["mis"]) == 1 and len(s["seen"]) == 10, "ошибка попала в «Мои ошибки», вопросы отмечены виденными")
    r.ok(all(b.evaluate("c=>TOPICS[c]", c) in b.inner_text("#arcWeakN") for c in cnt) and "Мои ошибки" in b.inner_text("#arcWeakN"), "итоги показывают процент по темам")
    b.click("#arcBody [data-arc='m:weak']")
    qs2 = play(b, lambda i: True)
    r.ok(not {x["q"] for x in qs} & {x["q"] for x in qs2}, "второй раунд — новые вопросы")

    c = home(r, {"v": 1, "kp": {"t": {"2": [10, 5]}}})
    c.click("#homeWeak"); play(c, lambda i: True)
    r.ok("75%" in c.inner_text("#arcWeakN") and "Слабых тем сейчас нет" in c.inner_text("#arcWeakN") and c.locator("#arcBody [data-arc='m:weak']").count() == 0, "подтянутая тема уходит из слабых")
    c.click("#arcBody [data-arc=back]")
    r.ok(not c.is_visible("#homeWeak"), "кнопка исчезла")

    m = home(r, {"v": 1, "kp": {"t": {"2": [10, 5]}}}, login=True)
    m.click("#homeWeak"); m.wait_for_selector("#arcBody .opt")
    r.ok(m.evaluate(Q)["c"] == 2, "вошедший игрок тоже может тренироваться")

    err = a.errors + b.errors + c.errors + m.errors
    r.ok(not err, f"нет ошибок консоли ({err[:3]})")
