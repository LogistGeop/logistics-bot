# ============================================================
#  all_handlers.py — ВСЕ обработчики в одном файле
# ============================================================
from vkbottle.bot import BotLabeler, Message
from vkbottle import Keyboard, Text, KeyboardButtonColor
from datetime import datetime
from data import ALL_HUBS, GOODS_TYPES, TRANSPORT_STATS, TRANSPORT_BUY_COST, HUB_COUNTRY_CODE, TRACKED_HUBS
import storage
import sheets
from config import MASTER_IDS

labeler = BotLabeler()

# Единое хранилище сессий для всех диалогов
_S = {}  # {user_id: {"type": ..., "step": ..., "data": {...}}}

# Загружаем кастомные хабы при старте
try:
    import json as _json
    _st = _json.loads(open("game_state.json").read())
    for _h, _d in _st.get("custom_hubs", {}).items():
        TRACKED_HUBS[_h] = _d
        if _h not in ALL_HUBS:
            ALL_HUBS.append(_h)
    # Загружаем коды кастомных хабов
    for _h, _c in _st.get("hub_codes", {}).items():
        HUB_COUNTRY_CODE[_h] = _c
    if _st.get("custom_hubs"):
        print(f"[hubs] Загружено: {list(_st['custom_hubs'].keys())}")
except Exception as _e:
    print(f"[hubs] Ошибка загрузки: {_e}")

HUBS_TEXT = "\n".join([f"• {h}" for h in ALL_HUBS])


# ── Клавиатуры ───────────────────────────────────────────────

def kb_cancel():
    return Keyboard(one_time=True).add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE).get_json()

def kb_main(is_master=False):
    kb = (Keyboard(one_time=False)
          .add(Text("📋 Накладная")).add(Text("🕵️ Контрабанда")).row()
          .add(Text("🔧 Обслуживание")).add(Text("📊 Табло")).row()
          .add(Text("🚗 Купить транспорт")).add(Text("ℹ️ Мой транспорт")))
    if is_master:
        kb.row().add(Text("👑 Меню мастера"), color=KeyboardButtonColor.PRIMARY)
    return kb.get_json()

def kb_master():
    return (Keyboard(one_time=True)
            .add(Text("👥 Игроки"), color=KeyboardButtonColor.PRIMARY)
            .add(Text("🏭 Хабы и доки"), color=KeyboardButtonColor.PRIMARY).row()
            .add(Text("🚦 Новый цикл"), color=KeyboardButtonColor.POSITIVE)
            .add(Text("📈 Статистика"), color=KeyboardButtonColor.PRIMARY).row()
            .add(Text("➕ Добавить ТС"), color=KeyboardButtonColor.POSITIVE)
            .add(Text("🏗️ Управление хабами"), color=KeyboardButtonColor.PRIMARY).row()
            .add(Text("🚫 Эмбарго"), color=KeyboardButtonColor.PRIMARY)
            .add(Text("➕ Добавить мастера"), color=KeyboardButtonColor.PRIMARY).row()
            .add(Text("🔨 Сломать ТС"), color=KeyboardButtonColor.NEGATIVE)
            .add(Text("🔧 Починить ТС"), color=KeyboardButtonColor.POSITIVE).row()
            .add(Text("♻️ Сброс игры"), color=KeyboardButtonColor.NEGATIVE)
            .add(Text("◀️ Назад"))
            .get_json())

def kb_transport_type():
    return (Keyboard(one_time=True)
            .add(Text("🚢 Корабль")).add(Text("🚂 Поезд")).row()
            .add(Text("✈️ Самолёт")).row()
            .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
            .get_json())

def kb_goods():
    kb = Keyboard(one_time=True)
    for i, g in enumerate(GOODS_TYPES):
        kb.add(Text(g))
        if (i + 1) % 2 == 0 and i + 1 < len(GOODS_TYPES):
            kb.row()
    kb.row().add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()

def kb_ready():
    return (Keyboard(one_time=True)
            .add(Text("✅ Готово, паспорт показал"), color=KeyboardButtonColor.POSITIVE).row()
            .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
            .get_json())

def parse_transport_type(text):
    clean = text.lower().replace("🚢 ", "").replace("🚂 ", "").replace("✈️ ", "")
    return {"корабль": "корабль", "поезд": "поезд", "самолёт": "самолёт"}.get(clean)


# ── /старт ───────────────────────────────────────────────────

@labeler.message(text=["/старт", "начать", "start", "/start"])
async def cmd_start(message: Message):
    if storage.is_master(message.from_id):
        await message.answer("👑 Привет, мастер!", keyboard=kb_main(True))
        return
    player = storage.get_player(message.from_id)
    if player and player.get("confirmed"):
        await message.answer(f"👋 Привет, {player['name']}!\nХаб: {player['hub']}", keyboard=kb_main(False))
        return
    _S[message.from_id] = {"type": "reg", "step": "name", "data": {}}
    await message.answer("👋 Добро пожаловать!\n\nШаг 1/4 — Как тебя зовут? (Имя и фамилия)")


# ── Накладная ────────────────────────────────────────────────

@labeler.message(text=["📋 Накладная", "/накладная"])
async def cmd_waybill(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся: /старт")
        return
    _S[message.from_id] = {"type": "waybill", "step": "hub_from", "data": {}}
    await message.answer(f"📋 Накладная\n\nШаг 1/9 — Хаб отправки:\n\n{HUBS_TEXT}", keyboard=kb_cancel())


# ── Контрабанда ──────────────────────────────────────────────

@labeler.message(text=["🕵️ Контрабанда", "/контрабанда"])
async def cmd_smuggling(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся: /старт")
        return
    _S[message.from_id] = {"type": "smuggling", "step": "hub_from", "data": {}}
    await message.answer(f"🕵️ Контрабанда\n\nШаг 1/10 — Хаб отправки:\n\n{HUBS_TEXT}", keyboard=kb_cancel())


# ── Обслуживание ─────────────────────────────────────────────

@labeler.message(text=["🔧 Обслуживание", "/обслуживание"])
async def cmd_maintenance(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся.")
        return
    cycle = storage.get_current_cycle()
    transports = storage.get_transport_by_hub(p["hub"])
    if not transports:
        await message.answer(f"В хабе «{p['hub']}» нет транспорта.")
        return
    lines, total = [], 0
    for t in transports:
        cost = TRANSPORT_STATS[t["type"]]["maintenance"]
        paid = storage.is_maintenance_paid(cycle, t["id"])
        lines.append(f"{'✅' if paid else '💰'} {t['id']} ({t['type']}) — {cost} монет{'  🔨' if t['status']=='сломан' else ''}")
        if not paid:
            total += cost
    await message.answer(f"🔧 Обслуживание — Цикл {cycle}\n\n" + "\n".join(lines) + f"\n\n💰 К оплате: {total} монет\n\nПринеси монеты мастеру и напиши /оплатил")


@labeler.message(text=["/оплатил", "оплатил"])
async def cmd_paid(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся.")
        return
    cycle = storage.get_current_cycle()
    transports = storage.get_transport_by_hub(p["hub"])
    unpaid = [t for t in transports if not storage.is_maintenance_paid(cycle, t["id"])]
    if not unpaid:
        await message.answer("✅ Ты уже оплатил всё в этом цикле!")
        return
    ts_list = ", ".join([t["id"] for t in unpaid])
    await message.answer(f"Заявка отправлена мастеру.\nТранспорт: {ts_list}")
    state = storage.get_state()
    for master_id in list(set(MASTER_IDS + state.get("masters", []))):
        try:
            await message.ctx_api.messages.send(user_id=master_id, random_id=0,
                message=f"💰 {p['name']} (id{message.from_id}) оплатил:\nЦикл {cycle} | {p['hub']}\nТС: {ts_list}\n\n/подтвердить_оплату_{message.from_id}")
        except Exception as e:
            print(f"[maint] {e}")


@labeler.message(text="/подтвердить_оплату_<uid:int>")
async def master_confirm_payment(message: Message, uid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    p = storage.get_player(uid)
    if not p:
        await message.answer("Игрок не найден.")
        return
    cycle = storage.get_current_cycle()
    transports = storage.get_transport_by_hub(p["hub"])
    unpaid = [t for t in transports if not storage.is_maintenance_paid(cycle, t["id"])]
    for t in unpaid:
        storage.mark_maintenance_paid(cycle, t["id"])
        try: sheets.update_maintenance(cycle, t["id"], p["name"])
        except: pass
    ts_list = ", ".join([t["id"] for t in unpaid]) if unpaid else "нет"
    await message.answer(f"✅ Оплата {p['name']} подтверждена!\nТС: {ts_list}")
    try:
        await message.ctx_api.messages.send(user_id=uid, random_id=0, message=f"✅ Оплата за цикл {cycle} подтверждена!")
    except: pass


# ── Мой транспорт ────────────────────────────────────────────

@labeler.message(text=["ℹ️ Мой транспорт", "/мой_транспорт"])
async def cmd_my_transport(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся.")
        return
    transports = storage.get_transport_by_hub(p["hub"])
    if not transports:
        await message.answer(f"В хабе «{p['hub']}» нет транспорта.")
        return
    cycle = storage.get_current_cycle()
    lines = []
    for t in transports:
        paid = "✅" if storage.is_maintenance_paid(cycle, t["id"]) else "❌"
        icons = {"свободен": "🟢", "в рейсе": "🔵", "сломан": "🔴"}
        lines.append(f"{TRANSPORT_STATS[t['type']]['emoji']} {t['id']} | {icons.get(t['status'],'⚪')} {t['status']} | оплата: {paid}")
    await message.answer(f"🚗 Транспорт в «{p['hub']}»:\n\n" + "\n".join(lines))


# ── Купить транспорт ─────────────────────────────────────────

@labeler.message(text=["🚗 Купить транспорт", "/купить_транспорт"])
async def cmd_buy_transport(message: Message):
    p = storage.get_player(message.from_id)
    if not p or not p.get("confirmed"):
        await message.answer("⛔ Сначала зарегистрируйся.")
        return
    costs = "\n".join([f"  {t}: {c}" for t, c in TRANSPORT_BUY_COST.items()])
    _S[message.from_id] = {"type": "buy", "step": "buy_type", "data": {}}
    await message.answer(f"🚗 Покупка транспорта\n\nСтоимость:\n{costs}\n\nВыбери тип:", keyboard=kb_transport_type())


# ── Табло ────────────────────────────────────────────────────

@labeler.message(text=["📊 Табло", "/табло"])
async def cmd_tablo(message: Message):
    trips = storage.get_active_trips()
    is_m = storage.is_master(message.from_id)
    if not trips:
        await message.answer("📊 Рейсов нет. Табло пустое.", keyboard=kb_main(is_m))
        return
    planes = [t for t in trips if t["transport_type"] == "самолёт"]
    others = [t for t in trips if t["transport_type"] != "самолёт"]
    def fmt(t): return f"  {t['transport_id']} | {t['goods']} {t['goods_amount']} ед.\n  {t['hub_from']} → {t['hub_to']} | ⏰ {t['arrival_time']}"
    text = "📊 ТАБЛО\n\n✈️ САМОЛЁТЫ:\n" + ("\n\n".join(map(fmt, planes)) if planes else "  — нет")
    text += "\n\n🚢 ПОЕЗДА И КОРАБЛИ:\n" + ("\n\n".join(map(fmt, others)) if others else "  — нет")
    await message.answer(text, keyboard=kb_main(is_m))


# ── Меню мастера ─────────────────────────────────────────────

@labeler.message(text=["👑 Меню мастера", "/мастер"])
async def cmd_master_menu(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только для мастеров.")
        return
    await message.answer("👑 Меню мастера:", keyboard=kb_master())


@labeler.message(text=["◀️ Назад", "/меню", "меню", "назад"])
async def cmd_back(message: Message):
    if storage.is_master(message.from_id):
        await message.answer("👑 Меню мастера:", keyboard=kb_master())
    else:
        await message.answer("Главное меню:", keyboard=kb_main(False))


@labeler.message(text=["👥 Игроки", "/игроки"])
async def cmd_players(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    players = storage.get_state().get("players", {})
    if not players:
        await message.answer("Игроков нет.", keyboard=kb_master())
        return
    lines = [f"{'✅' if p.get('confirmed') else '⏳'} {p['name']} | {p['country']} | {p['hub']} | id{uid}" for uid, p in players.items()]
    await message.answer("👥 Игроки:\n\n" + "\n".join(lines), keyboard=kb_master())


@labeler.message(text=["🏭 Хабы и доки", "/хабы"])
async def cmd_hubs(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    lines = []
    for hub, total in TRACKED_HUBS.items():
        occ = storage.get_docks_occupied(hub)
        free = total - occ
        lines.append(f"{hub}: {'🟩'*free}{'🟥'*occ} ({free}/{total} свободно)")
    await message.answer("🏭 Хабы и доки:\n\n" + "\n".join(lines), keyboard=kb_master())


@labeler.message(text=["➕ Добавить ТС", "/добавить_тс_меню"])
async def cmd_add_ts_menu(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    _S[message.from_id] = {"type": "master", "step": "add_ts_type", "data": {}}
    await message.answer(
        "➕ Добавление транспорта\n\nВыбери тип:",
        keyboard=kb_transport_type()
    )


@labeler.message(text=["🏗️ Управление хабами", "/управление_хабами"])
async def cmd_manage_hubs(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    _S[message.from_id] = {"type": "master", "step": "hub_action", "data": {}}
    await message.answer(
        "🏗️ Управление хабами\n\n"
        "Выбери действие:",
        keyboard=(Keyboard(one_time=True)
                  .add(Text("➕ Добавить хаб"), color=KeyboardButtonColor.POSITIVE)
                  .add(Text("✏️ Изменить доки"), color=KeyboardButtonColor.PRIMARY).row()
                  .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
                  .get_json())
    )


@labeler.message(text="/добавить_хаб <hub_name> <docks:int>")
async def cmd_add_hub(message: Message, hub_name: str, docks: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    state = storage.get_state()
    if "custom_hubs" not in state:
        state["custom_hubs"] = {}
    state["custom_hubs"][hub_name] = docks
    # Добавляем в TRACKED_HUBS динамически
    TRACKED_HUBS[hub_name] = docks
    if hub_name not in ALL_HUBS:
        ALL_HUBS.append(hub_name)
    storage.save_state(state)
    await message.answer(
        f"✅ Хаб «{hub_name}» добавлен!\n"
        f"Доков: {docks}\n\n"
        f"Теперь можно добавить транспорт: /добавить_тс_мастер {hub_name} корабль",
        keyboard=kb_master()
    )


@labeler.message(text="/изменить_доки <hub_name> <docks:int>")
async def cmd_change_docks(message: Message, hub_name: str, docks: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    if hub_name not in TRACKED_HUBS:
        await message.answer(f"Хаб «{hub_name}» не найден в отслеживаемых хабах.")
        return
    TRACKED_HUBS[hub_name] = docks
    state = storage.get_state()
    if "custom_hubs" not in state:
        state["custom_hubs"] = {}
    state["custom_hubs"][hub_name] = docks
    storage.save_state(state)
    await message.answer(f"✅ Хаб «{hub_name}»: доков изменено на {docks}.", keyboard=kb_master())


@labeler.message(text="/добавить_тс_мастер <hub> <t_type>")
async def cmd_master_add_ts(message: Message, hub: str, t_type: str):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    type_map = {"корабль": "корабль", "поезд": "поезд", "самолёт": "самолёт",
                "ship": "корабль", "train": "поезд", "plane": "самолёт"}
    t_type_ru = type_map.get(t_type.lower())
    if not t_type_ru:
        await message.answer("Тип не распознан. Используй: корабль, поезд, самолёт")
        return
    # Определяем код страны
    from data import HUB_COUNTRY_CODE
    code = HUB_COUNTRY_CODE.get(hub, "XX")
    num = storage.next_transport_number(code, t_type_ru)
    letter = {"корабль": "К", "поезд": "П", "самолёт": "С"}[t_type_ru]
    new_id = f"{code}-{letter}-{num}"
    storage.add_transport({
        "id": new_id, "type": t_type_ru,
        "hub": hub, "country": code, "status": "свободен"
    })
    await message.answer(
        f"✅ Транспорт добавлен!\n\n"
        f"ID: {new_id}\nТип: {t_type_ru}\nХаб: {hub}\nСтатус: свободен",
        keyboard=kb_master()
    )


@labeler.message(text=["🚦 Новый цикл", "/новый_цикл"])
async def cmd_new_cycle(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    cycle = storage.increment_cycle()
    state = storage.get_state()
    players = {uid: p for uid, p in state["players"].items() if p.get("confirmed")}
    broken = []
    prev = cycle - 1
    for uid, p in players.items():
        for t in storage.get_transport_by_hub(p["hub"]):
            if t["status"] == "сломан": continue
            if prev > 0:
                missed = sum(1 for c in range(max(1, prev-1), prev+1) if not storage.is_maintenance_paid(c, t["id"]))
                if missed >= 2:
                    storage.set_transport_status(t["id"], "сломан")
                    broken.append((p["name"], t["id"], uid))
    for uid, p in players.items():
        cost = sum(TRANSPORT_STATS[t["type"]]["maintenance"] for t in storage.get_transport_by_hub(p["hub"])
                   if not storage.is_maintenance_paid(cycle, t["id"]) and t["status"] != "сломан")
        try:
            await message.ctx_api.messages.send(user_id=int(uid), random_id=0,
                message=f"🔔 Начался цикл {cycle}!\n💰 Оплати обслуживание: {cost} монет\n/обслуживание")
        except: pass
    result = f"🚦 Цикл {cycle} начался! Игроков: {len(players)}"
    if broken:
        result += "\n⚠️ Сломан транспорт:\n" + "\n".join([f"  🔨 {n}: {ts}" for n, ts, _ in broken])
    await message.answer(result, keyboard=kb_master())


@labeler.message(text=["🔨 Сломать ТС", "/сломать_тс"])
async def cmd_break_ts(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    _S[message.from_id] = {"type": "master", "step": "break_ts"}
    await message.answer("Введи номер ТС для поломки (например: RU-К-1):")


@labeler.message(text=["🔧 Починить ТС", "/починить_тс"])
async def cmd_fix_ts(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    _S[message.from_id] = {"type": "master", "step": "fix_ts"}
    await message.answer("Введи номер ТС для ремонта:")


@labeler.message(text=["➕ Добавить мастера", "/добавить_мастера"])
async def cmd_add_master(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    _S[message.from_id] = {"type": "master", "step": "new_master"}
    await message.answer("Введи VK ID нового мастера (числом):")


@labeler.message(text=["📈 Статистика", "/статистика"])
async def cmd_statistics(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    waybills = storage.get_state().get("waybills", [])
    delivered = [w for w in waybills if w.get("status") == "доставлен"]
    smug = [w for w in waybills if w.get("is_smuggling")]
    export, goods_stat = {}, {}
    for w in delivered:
        h, g, a = w.get("hub_from","?"), w.get("goods","?"), int(w.get("goods_amount",0))
        export[h] = export.get(h,0)+a; goods_stat[g] = goods_stat.get(g,0)+a
    exp_text = "\n".join([f"  {h}: {a} ед." for h,a in sorted(export.items(),key=lambda x:-x[1])[:5]]) or "  — нет"
    gds_text = "\n".join([f"  {g}: {a} ед." for g,a in sorted(goods_stat.items(),key=lambda x:-x[1])[:5]]) or "  — нет"
    await message.answer(f"📈 Статистика\n\nНакладных: {len(waybills)}\n✅ Доставлено: {len(delivered)}\n🕵️ Контрабанда: {len(smug)}\n\nТоп экспорт:\n{exp_text}\n\nТоп товаров:\n{gds_text}", keyboard=kb_master())
    try: sheets.update_statistics()
    except Exception as e: print(f"[stats] {e}")


@labeler.message(text=["🚫 Эмбарго", "/эмбарго"])
async def cmd_embargo(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    embargoes = storage.get_embargoes()
    if not embargoes:
        await message.answer("Эмбарго не установлены.", keyboard=kb_master())
        return
    lines = [f"{i}. {e['from']} ↔ {e['to']}" + (f" (кроме: {', '.join(e['except'])})" if e.get("except") else "") for i,e in enumerate(embargoes,1)]
    await message.answer("🚫 Эмбарго:\n\n" + "\n".join(lines) + "\n\n/снять_эмбарго [номер]", keyboard=kb_master())


@labeler.message(text="/снять_эмбарго <num:int>")
async def cmd_remove_embargo(message: Message, num: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    state = storage.get_state()
    emb = state.get("embargoes", [])
    if num < 1 or num > len(emb):
        await message.answer("Неверный номер.")
        return
    removed = emb.pop(num-1)
    storage.save_state(state)
    await message.answer(f"✅ Эмбарго #{num} снято.", keyboard=kb_master())


@labeler.message(text=["♻️ Сброс игры", "/сброс"])
async def cmd_reset(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    await message.answer("⚠️ Напиши /подтвердить_сброс для подтверждения.")


@labeler.message(text="/подтвердить_сброс")
async def cmd_confirm_reset(message: Message):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    import os
    from config import STATE_FILE
    if os.path.exists(STATE_FILE): os.remove(STATE_FILE)
    storage.get_state()
    await message.answer("♻️ Игра сброшена!", keyboard=kb_master())


# ── Команды мастера для накладных ────────────────────────────

@labeler.message(text="/подтвердить_накладную_<wid:int>")
async def master_approve_waybill(message: Message, wid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    waybill = storage.get_waybill(wid)
    if not waybill:
        await message.answer("Накладная не найдена.")
        return
    if waybill["status"] != "ожидает_подтверждения":
        await message.answer(f"Накладная #{wid} уже обработана.")
        return
    storage.update_waybill_status(wid, "активна")
    storage.set_transport_status(waybill["transport_id"], "в рейсе")
    if waybill["transport_type"] == "корабль":
        storage.change_docks(waybill["hub_to"], +1)
    storage.add_active_trip({
        "waybill_id": wid, "transport_id": waybill["transport_id"],
        "transport_type": waybill["transport_type"], "hub_from": waybill["hub_from"],
        "hub_to": waybill["hub_to"], "goods": waybill["goods"],
        "goods_amount": waybill["goods_amount"], "arrival_time": waybill["arrival_time"],
        "sender_id": waybill["sender_id"], "sender_name": waybill["sender_name"],
    })
    try: sheets.update_tablo()
    except Exception as e: print(f"[waybill] {e}")
    await message.answer(f"✅ Накладная #{wid} подтверждена!")
    try:
        await message.ctx_api.messages.send(user_id=waybill["sender_id"], random_id=0,
            message=f"✅ Накладная #{wid} подтверждена!\n🚀 {waybill['hub_from']} → {waybill['hub_to']}\n⏰ {waybill['arrival_time']}")
    except: pass


@labeler.message(text="/отклонить_накладную_<wid:int>")
async def master_reject_waybill(message: Message, wid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    waybill = storage.get_waybill(wid)
    if not waybill:
        await message.answer("Накладная не найдена.")
        return
    storage.update_waybill_status(wid, "отклонена")
    await message.answer(f"❌ Накладная #{wid} отклонена.")
    try:
        await message.ctx_api.messages.send(user_id=waybill["sender_id"], random_id=0,
            message=f"❌ Накладная #{wid} отклонена. Создай новую: /накладная")
    except: pass


@labeler.message(text="/раскрыть_<wid:int>")
async def master_reveal(message: Message, wid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    s = storage.get_smuggling_by_waybill(wid)
    w = storage.get_waybill(wid)
    if not s or not w:
        await message.answer("Данные не найдены.")
        return
    await message.answer(f"🚨 Контрабанда #{wid} РАСКРЫТА!\nРеальный груз: {s['real_goods']} — {s['real_amount']} ед.")
    try:
        await message.ctx_api.messages.send(user_id=s["sender_id"], random_id=0, message=f"🚨 Контрабанда #{wid} раскрыта!")
    except: pass


@labeler.message(text="/подтвердить_<uid:int>")
async def master_confirm_player(message: Message, uid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    player = storage.get_player(uid)
    if not player:
        await message.answer("Игрок не найден.")
        return
    if player.get("confirmed"):
        await message.answer("Игрок уже подтверждён.")
        return
    storage.confirm_player(uid)
    await message.answer(f"✅ {player['name']} подтверждён!")
    try:
        await message.ctx_api.messages.send(user_id=uid, random_id=0,
            message=f"🎉 Регистрация подтверждена, {player['name']}!\nХаб: {player['hub']}\n\nНапиши /старт",
            keyboard=kb_main(False))
    except Exception as e: print(f"[reg] {e}")


@labeler.message(text="/отклонить_<uid:int>")
async def master_reject_player(message: Message, uid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    player = storage.get_player(uid)
    if not player:
        await message.answer("Игрок не найден.")
        return
    state = storage.get_state()
    state["players"].pop(str(uid), None)
    storage.save_state(state)
    await message.answer(f"❌ {player['name']} отклонён.")
    try:
        await message.ctx_api.messages.send(user_id=uid, random_id=0, message="❌ Заявка отклонена мастером.")
    except: pass


@labeler.message(text="/добавить_тс_<uid:int>_<ts_id>_<hub>")
async def master_add_transport(message: Message, uid: int, ts_id: str, hub: str):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    t_type = "корабль" if "-К-" in ts_id else ("поезд" if "-П-" in ts_id else "самолёт")
    storage.add_transport({"id": ts_id, "type": t_type, "hub": hub, "country": ts_id.split("-")[0], "status": "свободен"})
    await message.answer(f"✅ {ts_id} добавлен в «{hub}»!")
    try:
        await message.ctx_api.messages.send(user_id=uid, random_id=0, message=f"🎉 Куплен {ts_id} ({t_type}), хаб: {hub}")
    except: pass


@labeler.message(text="/отклонить_тс_<uid:int>")
async def master_reject_transport(message: Message, uid: int):
    if not storage.is_master(message.from_id):
        await message.answer("⛔ Только мастер.")
        return
    await message.answer(f"❌ Покупка для id{uid} отклонена.")
    try:
        await message.ctx_api.messages.send(user_id=uid, random_id=0, message="❌ Покупка транспорта отклонена.")
    except: pass


# ── ЕДИНЫЙ обработчик диалогов ───────────────────────────────

@labeler.message()
async def dialog_router(message: Message):
    uid = message.from_id
    if uid not in _S:
        return

    session = _S[uid]
    stype = session.get("type")
    text = (message.text or "").strip()

    if text == "❌ Отмена":
        del _S[uid]
        await message.answer("Отменено.", keyboard=kb_main(storage.is_master(uid)))
        return

    if text.startswith("/"):
        del _S[uid]
        return

    # ── Регистрация ──
    if stype == "reg":
        step = session["step"]
        if step == "name":
            if len(text) < 2:
                await message.answer("Имя слишком короткое.")
                return
            session["data"]["name"] = text
            session["step"] = "country"
            await message.answer(f"Отлично, {text}! 🌍\n\nШаг 2/4 — Страна/регион (например: Россия, Китай, США):")
        elif step == "country":
            session["data"]["country"] = text
            session["step"] = "hub"
            await message.answer(f"Шаг 3/4 — Напиши хаб:\n\n{HUBS_TEXT}")
        elif step == "hub":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer(f"Хаб не найден. Напиши точное название:\n\n{HUBS_TEXT}")
                return
            session["data"]["hub"] = found
            session["step"] = "passport"
            await message.answer(f"Хаб: {found} ✅\n\nШаг 4/4 — Подойди к мастеру и покажи паспорт логиста физически.\nКогда покажешь — нажми кнопку 👇", keyboard=kb_ready())
        elif step == "passport":
            if text != "✅ Готово, паспорт показал":
                await message.answer("Нажми кнопку когда покажешь паспорт 👇", keyboard=kb_ready())
                return
            d = session["data"]
            storage.add_player(uid, d["name"], d["country"], d["hub"])
            del _S[uid]
            await message.answer("✅ Заявка отправлена! Ожидай подтверждения от мастера.")
            state = storage.get_state()
            for mid in list(set(MASTER_IDS + state.get("masters", []))):
                try:
                    await message.ctx_api.messages.send(user_id=mid, random_id=0,
                        message=f"🆕 Новый игрок:\n👤 {d['name']}\n🌍 {d['country']}\n🏭 {d['hub']}\n🆔 id{uid}\n\n/подтвердить_{uid}\n/отклонить_{uid}")
                except Exception as e: print(f"[reg] {e}")

    # ── Накладная ──
    elif stype == "waybill":
        step = session["step"]
        d = session["data"]
        if step == "hub_from":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer("Хаб не найден. Напиши точное название.", keyboard=kb_cancel())
                return
            d["hub_from"] = found
            session["step"] = "transport_type"
            await message.answer(f"Хаб отправки: {found} ✅\n\nШаг 2/9 — Тип транспорта:", keyboard=kb_transport_type())
        elif step == "transport_type":
            t_type = parse_transport_type(text)
            if not t_type:
                await message.answer("Выбери тип:", keyboard=kb_transport_type())
                return
            available = [t for t in storage.get_transport_by_hub(d["hub_from"], only_free=True) if t["type"] == t_type]
            if not available:
                await message.answer(f"Нет свободного «{t_type}» в «{d['hub_from']}».", keyboard=kb_transport_type())
                return
            stats = TRANSPORT_STATS[t_type]
            ts_list = "\n".join([f"• {t['id']} (макс. {stats['capacity']} ед.)" for t in available])
            d["transport_type"] = t_type
            session["step"] = "transport_id"
            await message.answer(f"Тип: {stats['emoji']} {t_type} ✅\n\nДоступно в «{d['hub_from']}»:\n{ts_list}\n\nШаг 3/9 — Введи номер ТС:", keyboard=kb_cancel())
        elif step == "transport_id":
            ts_id = text.upper()
            t = storage.get_transport_by_id(ts_id)
            if not t or t["status"] != "свободен" or t["hub"].lower() != d["hub_from"].lower():
                await message.answer("ТС не найден, не свободен или не в этом хабе.", keyboard=kb_cancel())
                return
            d["transport_id"] = ts_id
            session["step"] = "hub_to"
            await message.answer(f"ТС: {ts_id} ✅\n\nШаг 4/9 — Хаб прибытия:\n\n{HUBS_TEXT}", keyboard=kb_cancel())
        elif step == "hub_to":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer("Хаб не найден.", keyboard=kb_cancel())
                return
            if found == d["hub_from"]:
                await message.answer("Хаб прибытия не может совпадать с хабом отправки!", keyboard=kb_cancel())
                return
            d["hub_to"] = found
            session["step"] = "goods"
            await message.answer(f"Хаб прибытия: {found} ✅\n\nШаг 5/9 — Вид товара:", keyboard=kb_goods())
        elif step == "goods":
            # Инициализируем список товаров если нет
            if "goods_list" not in d:
                d["goods_list"] = []
            d["current_goods"] = text
            session["step"] = "goods_amount"
            cap = TRANSPORT_STATS[d["transport_type"]]["capacity"]
            used = sum(g["amount"] for g in d["goods_list"])
            remain = cap - used
            await message.answer(
                f"Товар: {text} ✅\n\nКоличество (макс. {remain} ед. осталось):",
                keyboard=kb_cancel()
            )

        elif step == "goods_amount":
            try:
                amount = int(text)
                assert amount > 0
            except:
                await message.answer("Введи целое число больше нуля.", keyboard=kb_cancel())
                return
            cap = TRANSPORT_STATS[d["transport_type"]]["capacity"]
            used = sum(g["amount"] for g in d.get("goods_list", []))
            remain = cap - used
            if amount > remain:
                await message.answer(
                    f"⚠️ Осталось {remain} ед. свободного места. Введи другое количество:",
                    keyboard=kb_cancel()
                )
                return

            # Добавляем товар в список
            d["goods_list"].append({"goods": d["current_goods"], "amount": amount})
            used_now = used + amount
            remain_now = cap - used_now

            # Показываем что уже добавлено
            goods_summary = "\n".join([f"  • {g['goods']} — {g['amount']} ед." for g in d["goods_list"]])

            if remain_now > 0:
                # Есть место — предлагаем добавить ещё
                kb_more = (Keyboard(one_time=True)
                    .add(Text("➕ Добавить ещё товар"), color=KeyboardButtonColor.POSITIVE)
                    .row()
                    .add(Text("✅ Перейти к топливу"), color=KeyboardButtonColor.PRIMARY)
                    .row()
                    .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
                    .get_json())
                session["step"] = "more_goods"
                await message.answer(
                    f"Добавлено:\n{goods_summary}\n\n"
                    f"📦 Занято: {used_now}/{cap} ед. (осталось {remain_now} ед.)\n\n"
                    f"Добавить ещё товар или перейти к топливу?",
                    keyboard=kb_more
                )
            else:
                # Транспорт загружен полностью
                session["step"] = "fuel_amount"
                fuel_info = TRANSPORT_STATS[d["transport_type"]]["fuel"]
                await message.answer(
                    f"Добавлено:\n{goods_summary}\n\n"
                    f"📦 Транспорт загружен полностью ({cap}/{cap} ед.) ✅\n\n"
                    f"Количество топлива:\nℹ️ {fuel_info}",
                    keyboard=kb_cancel()
                )

        elif step == "more_goods":
            if text == "➕ Добавить ещё товар":
                session["step"] = "goods"
                await message.answer("Выбери следующий вид товара:", keyboard=kb_goods())
            elif text == "✅ Перейти к топливу":
                session["step"] = "fuel_amount"
                fuel_info = TRANSPORT_STATS[d["transport_type"]]["fuel"]
                goods_summary = "\n".join([f"  • {g['goods']} — {g['amount']} ед." for g in d["goods_list"]])
                await message.answer(
                    f"Товары зафиксированы:\n{goods_summary}\n\n"
                    f"Количество топлива:\nℹ️ {fuel_info}",
                    keyboard=kb_cancel()
                )
            else:
                kb_more = (Keyboard(one_time=True)
                    .add(Text("➕ Добавить ещё товар"), color=KeyboardButtonColor.POSITIVE)
                    .row()
                    .add(Text("✅ Перейти к топливу"), color=KeyboardButtonColor.PRIMARY)
                    .row()
                    .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
                    .get_json())
                await message.answer("Нажми одну из кнопок:", keyboard=kb_more)

        elif step == "fuel_amount":
            try:
                fuel = int(text)
                assert fuel >= 0
            except:
                await message.answer("Введи целое число.", keyboard=kb_cancel())
                return
            d["fuel_amount"] = fuel
            session["step"] = "fuel_country"
            await message.answer(
                f"Топливо: {fuel} ✅\n\nСтрана топлива (должна совпадать с хабом отправки):",
                keyboard=kb_cancel()
            )

        elif step == "fuel_country":
            d["fuel_country"] = text
            session["step"] = "arrival_time"
            speed = TRANSPORT_STATS[d["transport_type"]]["speed"]
            await message.answer(
                f"Страна: {text} ✅\n\nВремя прибытия (ЧЧ:ММ):\nℹ️ Скорость: {speed}",
                keyboard=kb_cancel()
            )

        elif step == "arrival_time":
            player = storage.get_player(uid)

            # Формируем строку товаров
            goods_list = d.get("goods_list", [])
            if goods_list:
                goods_str = ", ".join([f"{g['goods']} {g['amount']} ед." for g in goods_list])
                total_amount = sum(g["amount"] for g in goods_list)
                # Для совместимости с таблицей берём первый товар как основной
                main_goods = goods_list[0]["goods"]
            else:
                goods_str = f"{d.get('goods','?')} {d.get('goods_amount',0)} ед."
                total_amount = d.get("goods_amount", 0)
                main_goods = d.get("goods", "?")

            waybill = {
                "sender_id": uid, "sender_name": player["name"],
                "transport_id": d["transport_id"], "transport_type": d["transport_type"],
                "hub_from": d["hub_from"], "hub_to": d["hub_to"],
                "goods": goods_str,
                "goods_amount": total_amount,
                "goods_list": goods_list,
                "fuel_amount": d["fuel_amount"], "fuel_country": d["fuel_country"],
                "arrival_time": text, "created_at": datetime.now().strftime("%d.%m %H:%M"),
                "is_smuggling": False,
            }
            wid = storage.add_waybill(waybill)
            del _S[uid]

            goods_lines = "\n".join([f"  • {g['goods']} — {g['amount']} ед." for g in goods_list]) if goods_list else f"  • {goods_str}"

            await message.answer(
                f"✅ Накладная #{wid} создана!\n\n"
                f"📦 Товары:\n{goods_lines}\n"
                f"🚀 {d['hub_from']} → {d['hub_to']}\n"
                f"🚗 {d['transport_id']}\n⏰ {text}\n\n"
                f"Ожидай подтверждения мастера. Сдай товар и топливо!",
                keyboard=kb_main(storage.is_master(uid))
            )
            try: sheets.append_waybill({**waybill, "id": wid})
            except Exception as e: print(f"[waybill] Sheets: {e}")
            state = storage.get_state()
            for mid in list(set(MASTER_IDS + state.get("masters", []))):
                try:
                    await message.ctx_api.messages.send(user_id=mid, random_id=0,
                        message=f"📋 Накладная #{wid}\n\n"
                                f"👤 {player['name']} (id{uid})\n"
                                f"🚗 {d['transport_id']} ({d['transport_type']})\n"
                                f"📦 Товары:\n{goods_lines}\n"
                                f"⛽ {d['fuel_amount']} ед. из {d['fuel_country']}\n"
                                f"🚀 {d['hub_from']} → {d['hub_to']}\n⏰ {text}\n\n"
                                f"✅ /подтвердить_накладную_{wid}\n"
                                f"❌ /отклонить_накладную_{wid}")
                except Exception as e: print(f"[waybill] {e}")

    # ── Контрабанда ──
    elif stype == "smuggling":
        step = session["step"]
        d = session["data"]
        if step == "hub_from":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer("Хаб не найден.", keyboard=kb_cancel())
                return
            d["hub_from"] = found
            session["step"] = "transport_type"
            await message.answer(f"Хаб: {found} ✅\n\nШаг 2/10 — Тип транспорта:", keyboard=kb_transport_type())
        elif step == "transport_type":
            t_type = parse_transport_type(text)
            if not t_type:
                await message.answer("Выбери тип:", keyboard=kb_transport_type())
                return
            available = [t for t in storage.get_transport_by_hub(d["hub_from"], only_free=True) if t["type"] == t_type]
            if not available:
                await message.answer(f"Нет свободного «{t_type}».", keyboard=kb_transport_type())
                return
            d["transport_type"] = t_type
            session["step"] = "transport_id"
            ts_list = "\n".join([f"• {t['id']}" for t in available])
            await message.answer(f"Доступно:\n{ts_list}\n\nШаг 3/10 — Введи номер ТС:", keyboard=kb_cancel())
        elif step == "transport_id":
            ts_id = text.upper()
            t = storage.get_transport_by_id(ts_id)
            if not t or t["status"] != "свободен":
                await message.answer("ТС не найден или не свободен.", keyboard=kb_cancel())
                return
            d["transport_id"] = ts_id
            session["step"] = "hub_to"
            await message.answer(f"ТС: {ts_id} ✅\n\nШаг 4/10 — Хаб прибытия:\n\n{HUBS_TEXT}", keyboard=kb_cancel())
        elif step == "hub_to":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer("Хаб не найден.", keyboard=kb_cancel())
                return
            d["hub_to"] = found
            session["step"] = "real_goods"
            await message.answer(f"Хаб: {found} ✅\n\nШаг 5/10 — РЕАЛЬНЫЙ товар (видит только мастер):", keyboard=kb_goods())
        elif step == "real_goods":
            d["real_goods"] = text
            session["step"] = "real_amount"
            cap = TRANSPORT_STATS[d["transport_type"]]["capacity"]
            await message.answer(f"Шаг 6/10 — Количество реального товара (макс. {cap} ед.):", keyboard=kb_cancel())
        elif step == "real_amount":
            try:
                amount = int(text)
                assert amount > 0
            except:
                await message.answer("Введи целое число.", keyboard=kb_cancel())
                return
            d["real_amount"] = amount
            session["step"] = "fake_goods"
            await message.answer(f"Шаг 7/10 — ЛЕГЕНДАРНЫЙ товар (что написано в накладной):", keyboard=kb_goods())
        elif step == "fake_goods":
            d["fake_goods"] = text
            session["step"] = "fake_amount"
            await message.answer(f"Шаг 8/10 — Количество легендарного товара:", keyboard=kb_cancel())
        elif step == "fake_amount":
            try:
                amount = int(text)
                assert amount > 0
            except:
                await message.answer("Введи целое число.", keyboard=kb_cancel())
                return
            d["fake_amount"] = amount
            session["step"] = "arrival_time"
            await message.answer(f"Шаг 9/10 → Шаг 10/10 — Время прибытия (ЧЧ:ММ):", keyboard=kb_cancel())
        elif step == "arrival_time":
            player = storage.get_player(uid)
            waybill = {
                "sender_id": uid, "sender_name": player["name"],
                "transport_id": d["transport_id"], "transport_type": d["transport_type"],
                "hub_from": d["hub_from"], "hub_to": d["hub_to"],
                "goods": d["fake_goods"], "goods_amount": d["fake_amount"],
                "fuel_amount": 0, "fuel_country": "—",
                "arrival_time": text, "created_at": datetime.now().strftime("%d.%m %H:%M"),
                "is_smuggling": True,
            }
            wid = storage.add_waybill(waybill)
            storage.add_smuggling({"waybill_id": wid, "real_goods": d["real_goods"], "real_amount": d["real_amount"], "sender_id": uid})
            del _S[uid]
            await message.answer(
                f"🕵️ Контрабанда #{wid} оформлена!\n📦 Легенда: {d['fake_goods']} — {d['fake_amount']} ед.\n"
                f"🚀 {d['hub_from']} → {d['hub_to']}\n⏰ {text}\n\nЖди подтверждения мастера.",
                keyboard=kb_main(storage.is_master(uid))
            )
            state = storage.get_state()
            for mid in list(set(MASTER_IDS + state.get("masters", []))):
                try:
                    await message.ctx_api.messages.send(user_id=mid, random_id=0,
                        message=f"🕵️ КОНТРАБАНДА #{wid}\n\n👤 {player['name']} (id{uid})\n🚗 {d['transport_id']}\n"
                                f"🚀 {d['hub_from']} → {d['hub_to']}\n⏰ {text}\n\n"
                                f"📦 РЕАЛЬНО: {d['real_goods']} — {d['real_amount']} ед.\n"
                                f"🎭 Легенда: {d['fake_goods']} — {d['fake_amount']} ед.\n\n"
                                f"✅ /подтвердить_накладную_{wid}\n🚨 /раскрыть_{wid}")
                except Exception as e: print(f"[smuggling] {e}")

    # ── Покупка ТС ──
    elif stype == "buy":
        step = session["step"]
        d = session["data"]
        if step == "buy_type":
            t_type = parse_transport_type(text)
            if not t_type:
                await message.answer("Выбери тип:", keyboard=kb_transport_type())
                return
            d["type"] = t_type
            session["step"] = "buy_hub"
            await message.answer(f"Тип: {t_type} ✅\nСтоимость: {TRANSPORT_BUY_COST[t_type]}\n\nВ какой хаб приписать?\n\n{HUBS_TEXT}", keyboard=kb_cancel())
        elif step == "buy_hub":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer("Хаб не найден.", keyboard=kb_cancel())
                return
            t_type = d["type"]
            code = HUB_COUNTRY_CODE.get(found, "XX")
            num = storage.next_transport_number(code, t_type)
            letter = {"корабль": "К", "поезд": "П", "самолёт": "С"}[t_type]
            new_id = f"{code}-{letter}-{num}"
            del _S[uid]
            player = storage.get_player(uid)
            await message.answer(
                f"🚀 Заявка отправлена!\n\nТип: {t_type}\nХаб: {found}\nID: {new_id}\n"
                f"Стоимость: {TRANSPORT_BUY_COST[t_type]}\n\nПринеси мастеру карточку и монеты.",
                keyboard=kb_main(storage.is_master(uid))
            )
            state = storage.get_state()
            for mid in list(set(MASTER_IDS + state.get("masters", []))):
                try:
                    await message.ctx_api.messages.send(user_id=mid, random_id=0,
                        message=f"🚗 Покупка ТС!\n\n👤 {player['name']} (id{uid})\nТип: {t_type} | Хаб: {found}\nID: {new_id}\n"
                                f"Стоимость: {TRANSPORT_BUY_COST[t_type]}\n\n"
                                f"✅ /добавить_тс_{uid}_{new_id}_{found}\n❌ /отклонить_тс_{uid}")
                except Exception as e: print(f"[buy] {e}")

    # ── Ввод мастера ──
    elif stype == "master":
        step = session["step"]
        if step == "break_ts":
            ts_id = text.upper()
            t = storage.get_transport_by_id(ts_id)
            if not t:
                await message.answer(f"ТС «{ts_id}» не найден.")
                return
            storage.set_transport_status(ts_id, "сломан")
            del _S[uid]
            await message.answer(f"🔨 {ts_id} выведен из строя.", keyboard=kb_master())
        elif step == "fix_ts":
            ts_id = text.upper()
            t = storage.get_transport_by_id(ts_id)
            if not t:
                await message.answer(f"ТС «{ts_id}» не найден.")
                return
            storage.set_transport_status(ts_id, "свободен")
            del _S[uid]
            await message.answer(f"✅ {ts_id} отремонтирован.", keyboard=kb_master())
        elif step == "new_master":
            try:
                new_id = int(text)
            except ValueError:
                await message.answer("Введи числовой VK ID.")
                return
            storage.add_master(new_id)
            del _S[uid]
            await message.answer(f"✅ Мастер id{new_id} добавлен!", keyboard=kb_master())

        elif step == "add_ts_type":
            t_type = parse_transport_type(text)
            if not t_type:
                await message.answer("Выбери тип:", keyboard=kb_transport_type())
                return
            session["data"]["ts_type"] = t_type
            session["step"] = "add_ts_hub"
            await message.answer(
                f"Тип: {t_type} ✅\n\nВ какой хаб добавить?\n\n{HUBS_TEXT}",
                keyboard=kb_cancel()
            )

        elif step == "add_ts_hub":
            found = next((h for h in ALL_HUBS if h.lower() == text.lower()), None)
            if not found:
                found = text.strip()
            session["data"]["ts_hub"] = found

            # Если хаб известный — код уже есть, пропускаем вопрос
            from data import HUB_COUNTRY_CODE
            known_code = HUB_COUNTRY_CODE.get(found)
            if known_code:
                session["data"]["ts_code"] = known_code
                session["step"] = "add_ts_confirm"
                t_type = session["data"]["ts_type"]
                num = storage.next_transport_number(known_code, t_type)
                letter = {"корабль": "К", "поезд": "П", "самолёт": "С"}[t_type]
                new_id = f"{known_code}-{letter}-{num}"
                session["data"]["ts_id"] = new_id
                await message.answer(
                    f"Хаб: {found} ✅\nКод: {known_code}\n\nБудущий ID: {new_id}\n\nПодтвердить?",
                    keyboard=(Keyboard(one_time=True)
                        .add(Text("✅ Добавить"), color=KeyboardButtonColor.POSITIVE)
                        .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
                        .get_json())
                )
            else:
                # Кастомный хаб — спрашиваем код
                session["step"] = "add_ts_code"
                await message.answer(
                    f"Хаб: {found} ✅\n\n"
                    f"Введи код региона для нумерации (2-4 буквы):\n"
                    f"Примеры: IN, ME, LA, AF, СНГ, ЮА",
                    keyboard=kb_cancel()
                )

        elif step == "add_ts_code":
            code = text.strip().upper()
            if len(code) < 1 or len(code) > 5:
                await message.answer("Код должен быть от 1 до 5 символов.", keyboard=kb_cancel())
                return
            session["data"]["ts_code"] = code
            session["step"] = "add_ts_confirm"
            t_type = session["data"]["ts_type"]
            found = session["data"]["ts_hub"]
            num = storage.next_transport_number(code, t_type)
            letter = {"корабль": "К", "поезд": "П", "самолёт": "С"}[t_type]
            new_id = f"{code}-{letter}-{num}"
            session["data"]["ts_id"] = new_id
            await message.answer(
                f"Код: {code} ✅\n\nБудущий ID транспорта: {new_id}\nХаб: {found}\n\nПодтвердить?",
                keyboard=(Keyboard(one_time=True)
                    .add(Text("✅ Добавить"), color=KeyboardButtonColor.POSITIVE)
                    .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
                    .get_json())
            )

        elif step == "add_ts_confirm":
            if text == "✅ Добавить":
                t_type = session["data"]["ts_type"]
                found = session["data"]["ts_hub"]
                code = session["data"]["ts_code"]
                new_id = session["data"]["ts_id"]
                storage.add_transport({
                    "id": new_id, "type": t_type,
                    "hub": found, "country": code, "status": "свободен"
                })
                # Сохраняем код для этого хаба на будущее
                state = storage.get_state()
                if "hub_codes" not in state:
                    state["hub_codes"] = {}
                state["hub_codes"][found] = code
                storage.save_state(state)
                del _S[uid]
                await message.answer(
                    f"✅ Транспорт добавлен!\n\nID: {new_id}\nТип: {t_type}\nХаб: {found}",
                    keyboard=kb_master()
                )
            else:
                del _S[uid]
                await message.answer("Отменено.", keyboard=kb_master())

        elif step == "hub_action":
            if text == "➕ Добавить хаб":
                session["step"] = "add_hub_name"
                await message.answer("Введи название нового хаба:")
            elif text == "✏️ Изменить доки":
                session["step"] = "edit_docks_hub"
                hubs_list = "\n".join([f"• {h}" for h in TRACKED_HUBS.keys()])
                await message.answer(f"Введи название хаба:\n\n{hubs_list}")
            else:
                del _S[uid]
                await message.answer("Отменено.", keyboard=kb_master())

        elif step == "add_hub_name":
            session["data"]["hub_name"] = text
            session["step"] = "add_hub_docks"
            await message.answer(f"Хаб: {text} ✅\nСколько доков? (введи число, 0 если без доков):")

        elif step == "add_hub_docks":
            try:
                docks = int(text)
                if docks < 0: raise ValueError
            except ValueError:
                await message.answer("Введи целое число (0 или больше).")
                return
            hub_name = session["data"]["hub_name"]
            TRACKED_HUBS[hub_name] = docks
            if hub_name not in ALL_HUBS:
                ALL_HUBS.append(hub_name)
            state = storage.get_state()
            if "custom_hubs" not in state:
                state["custom_hubs"] = {}
            state["custom_hubs"][hub_name] = docks
            storage.save_state(state)
            del _S[uid]
            await message.answer(
                f"✅ Хаб «{hub_name}» добавлен!\nДоков: {docks}\n\n"
                f"Теперь можно добавить транспорт через «➕ Добавить ТС»",
                keyboard=kb_master()
            )

        elif step == "edit_docks_hub":
            found = next((h for h in TRACKED_HUBS if h.lower() == text.lower()), None)
            if not found:
                await message.answer(f"Хаб «{text}» не найден в отслеживаемых хабах.")
                return
            session["data"]["edit_hub"] = found
            session["step"] = "edit_docks_count"
            current = TRACKED_HUBS[found]
            await message.answer(f"Хаб: {found}\nТекущее кол-во доков: {current}\n\nВведи новое количество:")

        elif step == "edit_docks_count":
            try:
                docks = int(text)
                if docks < 0: raise ValueError
            except ValueError:
                await message.answer("Введи целое число (0 или больше).")
                return
            hub = session["data"]["edit_hub"]
            TRACKED_HUBS[hub] = docks
            state = storage.get_state()
            if "custom_hubs" not in state:
                state["custom_hubs"] = {}
            state["custom_hubs"][hub] = docks
            storage.save_state(state)
            del _S[uid]
            await message.answer(f"✅ Хаб «{hub}»: доков изменено на {docks}.", keyboard=kb_master())
