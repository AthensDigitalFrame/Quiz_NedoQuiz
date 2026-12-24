"""Вызов другу из быстрых режимов: вопросы и счёт в ссылке #v=, без базы.
Запуск: python dev/tests/t_chal.py"""
import json
from harness import Run

READY = "document.body.dataset.scr==='s-home'&&(!!ME||document.body.classList.contains('guest'))"
S = "JSON.parse(localStorage.getItem('quiz_arc')||'{}')"
SHARE = "window.__sh=[];Object.defineProperty(navigator,'share',{configurable:true,value:async d=>{window.__sh.push(d.text)}})"
# вопрос на экране, показанный ответ («Верю — не верю») и клик верно/неверно
Q = "()=>[document.querySelector('#arcBody .arc-q').textContent,(document.querySelector('.arc-ans b')||{}).textContent||'']"
CLICK = """ok=>{const q=document.querySelector('#arcBody .arc-q').textContent,b=[...document.querySelectorAll('#arcBody .opt')],an=document.querySelector('.arc-ans b');
 if(an){const yes=BANK.some(x=>x.q===q&&x.a===an.textContent);b[(yes===ok)?0:1].click();return}
 const t=b.map(x=>x.querySelector('.pt').textContent),x=BANK.find(x=>x.q===q&&[x.a,...x.w].every(o=>t.includes(o)));b[t.findIndex(o=>(o===x.a)===ok)].click()}"""

def play(pg, marks):
    out = []
    for ok in marks:
        pg.wait_for_function("document.querySelector('#arcBody .opt')&&!document.querySelector('#arcBody .right')", timeout=5000)
        out.append(pg.evaluate(Q)); pg.evaluate(CLICK, ok)
        pg.wait_for_function("document.querySelector('.arc-big')||!document.querySelector('#arcBody .right')", timeout=5000)
    return out

def opened(r, link, save=None, **k):
    """друг открывает ссылку; save — его прежние данные"""
    pg = r.page(query=link[link.index("#"):], **k)
    if save:
        pg.evaluate("v=>localStorage.setItem('quiz_arc',v)", json.dumps(save)); pg.reload()  # заодно: вызов переживает перезагрузку
    pg.wait_for_selector("#ayYes", timeout=25000)
    return pg

with Run("t_chal") as r:
    pages = []
    a = r.page(); pages.append(a); a.wait_for_function(READY, timeout=20000); a.evaluate(SHARE)
    a.click("#homeSurv"); qa = play(a, [True, True, False, True, False, False])
    r.ok(a.is_visible("[data-arc=chal]"), "после раунда есть «Вызвать друга»")
    a.click("[data-arc=chal]"); a.wait_for_function("__sh.length===1")
    txt = a.evaluate("__sh[0]"); link = txt.split("\n")[-1]
    r.ok("верных ответов — 3" in txt and "#v=surv.3." in link and len(link) < 200, f"в сообщении счёт и ссылка ({link[-40:]})")

    b = opened(r, link, {"v": 1, "rec": {"surv": 2}}); pages.append(b)
    r.ok("Выживание" in b.inner_text(".dlg") and "верных ответов — 3" in b.inner_text(".dlg") and "#" not in b.url, "гость видит вызов со счётом друга, адрес очищен")
    b.evaluate(SHARE); b.click("#ayYes")
    r.ok(b.inner_text("#arcChH").endswith("3") and b.locator("#arcTh").count() == 0, "в раунде виден счёт друга, темы недели нет")
    qb = play(b, [True, True, True, True, False, False, False])
    r.ok(qb[:6] == qa and len({q[0] for q in qb}) == 7, "те же вопросы в том же порядке, потом новые")
    s = b.evaluate(S)
    r.ok("Победа" in b.inner_text("#arcChN") and s["rec"]["surv"] == 2 and s["runs"] == 1 and s["tasks"][0]["p"] == 1, "победа 4 : 3, рекорд не тронут, задание дня засчитано")
    b.click("[data-arc=chal]"); b.wait_for_function("__sh.length===1")
    t = b.evaluate("__sh[0]"); r.ok("у меня верных — 4, у тебя — 3" in t and "#" not in t, "ответ другу без ссылки на вопросы")
    b.reload(); b.wait_for_function(READY, timeout=20000); b.wait_for_timeout(900)
    r.ok(b.locator(".dlgbg").count() == 0, "принятый вызов повторно не предлагается")

    tf = a; tf.click("#arcBody [data-arc=back]"); tf.click("[data-arc='m:tf']"); qt = play(tf, [True] * 6)
    tf.evaluate("()=>{const n=performance.now.bind(performance);let k=0;performance.now=()=>n()+(k+=2000)}")
    tf.wait_for_selector(".arc-big", timeout=20000); tf.click("[data-arc=chal]"); tf.wait_for_function("__sh.length===2")
    m = opened(r, tf.evaluate("__sh[1]").split("\n")[-1], login=True); pages.append(m)
    m.click("#ayYes"); r.ok(play(m, [True] * 6) == qt, "вошедший: в «Верю — не верю» те же утверждения с теми же ответами")

    c = opened(r, "#v=cls.5.0004"); pages.append(c)
    r.ok("не открылся" in c.inner_text(".dlg"), "неполная ссылка: понятное сообщение"); c.click("#ayNo")
    kid = c.evaluate("(BANK.findIndex(x=>x.c===28)*4).toString(36).padStart(4,'0')")
    for bad in ("surv.3.zzzz", "surv.3." + kid, "constructor.3.0004", "mis.3.0004", "surv.0.0004", "<img src=x>"):
        c.evaluate("h=>{location.hash='v='+h}", bad); c.wait_for_selector("#ayNo", timeout=5000)
        if "не открылся" not in c.inner_text(".dlg"): r.ok(False, "принята плохая ссылка " + bad)
        c.click("#ayNo")
    r.ok(True, "чужой индекс, детская тема, тренировка, нулевой счёт и мусор отклонены")
    c.evaluate("h=>{location.hash=h}", link[link.index("#"):]); c.wait_for_selector("#ayNo", timeout=5000)
    r.ok("Вызов от друга" in c.inner_text(".dlg"), "ссылка срабатывает и в уже открытой игре"); c.click("#ayNo")
    c.wait_for_timeout(700); r.ok(c.locator(".dlgbg").count() == 0 and c.evaluate("document.body.dataset.scr") == "s-home", "отказ оставляет на главной")

    err = sum((p.errors for p in pages), [])
    r.ok(not err and not any(p.evaluate("__confirms") for p in pages), f"нет ошибок консоли и окон браузера ({err[:3]})")
