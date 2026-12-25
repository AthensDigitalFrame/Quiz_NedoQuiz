"""Детские темы 27–29 и детский режим убраны; старый детский профиль играет как обычный.
Запуск: python dev/tests/t_nokids.py"""
from harness import Run

with Run("t_nokids") as r:
    pg = r.page(login=True, age="k2")
    pg.wait_for_function("document.body.dataset.scr==='s-home'&&!!ME", timeout=20000)
    v = pg.evaluate("[...document.querySelectorAll('#topicSel option')].map(o=>o.value)")
    r.ok(not {"27", "28", "29"} & set(v), "в списке тем детских нет")
    r.ok(v[0] == "-1" and {"0", "23", "30", "31", "32"} <= set(v), f"остальные темы на месте ({len(v)})")
    r.ok(pg.evaluate("[27,28,29].every(c=>topicCount(c)===0&&BANK.some(x=>x.c===c))"), "в игру вопросы не попадают, но в банке остались")
    r.ok(pg.evaluate("Array.from({length:30},()=>pickQs(-1,QP_PLAN)).flat().every(i=>!HID.has(BANK[i].c))"), "в миксе детских вопросов нет")
    pg.evaluate("nav('profile')")
    pg.wait_for_selector("#nickIn", state="visible", timeout=5000)
    r.ok(pg.locator("#ageIn").count() == 0 and pg.locator("#photoBox").is_visible(), "в профиле нет выбора возраста, фото доступно")
    pg.fill("#nickIn", "Проверка"); pg.click("#profSave")
    pg.wait_for_function("document.body.dataset.scr==='s-home'&&ME.nick==='Проверка'", timeout=10000)
    r.ok(pg.evaluate("!ME.age"), "профиль сохраняется, возраст больше не пишется")
    pg.evaluate("nav('rank')"); pg.wait_for_timeout(1000)
    r.ok("игроки" not in pg.inner_text("#rankSub"), "рейтинг общий")
    r.ok(not pg.errors, f"нет ошибок консоли ({pg.errors[:3]})")
