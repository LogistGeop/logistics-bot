# ============================================================
#  keyboards.py — клавиатуры и кнопки
# ============================================================
from vkbottle import Keyboard, Text, KeyboardButtonColor, Callback


def kb_yes_no() -> str:
    return (
        Keyboard(one_time=True)
        .add(Text("✅ Да"), color=KeyboardButtonColor.POSITIVE)
        .add(Text("❌ Нет"), color=KeyboardButtonColor.NEGATIVE)
        .get_json()
    )


def kb_transport_type() -> str:
    return (
        Keyboard(one_time=True)
        .add(Text("🚢 Корабль"))
        .add(Text("🚂 Поезд"))
        .row()
        .add(Text("✈️ Самолёт"))
        .add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
        .get_json()
    )


def kb_hubs(hubs: list) -> str:
    kb = Keyboard(one_time=True)
    for i, hub in enumerate(hubs):
        kb.add(Text(hub))
        if (i + 1) % 2 == 0:
            kb.row()
    kb.row()
    kb.add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()


def kb_goods(goods_list: list) -> str:
    kb = Keyboard(one_time=True)
    for i, g in enumerate(goods_list):
        kb.add(Text(g))
        if (i + 1) % 2 == 0:
            kb.row()
    kb.row()
    kb.add(Text("❌ Отмена"), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()


def kb_master_waybill(waybill_id: int) -> str:
    """Кнопки для мастера при проверке накладной."""
    return (
        Keyboard(inline=True)
        .add(Callback("✅ Подтвердить",  {"cmd": "wb_approve",  "id": waybill_id}), color=KeyboardButtonColor.POSITIVE)
        .add(Callback("❌ Отклонить",    {"cmd": "wb_reject",   "id": waybill_id}), color=KeyboardButtonColor.NEGATIVE)
        .row()
        .add(Callback("✏️ Скорр. время", {"cmd": "wb_correct",  "id": waybill_id}))
        .get_json()
    )


def kb_master_smuggling(waybill_id: int) -> str:
    """Кнопки для мастера при прибытии контрабанды."""
    return (
        Keyboard(inline=True)
        .add(Callback("✅ Доставить (тихо)",  {"cmd": "sm_deliver", "id": waybill_id}), color=KeyboardButtonColor.POSITIVE)
        .add(Callback("🚨 Раскрыть",          {"cmd": "sm_reveal",  "id": waybill_id}), color=KeyboardButtonColor.NEGATIVE)
        .get_json()
    )


def kb_master_maintenance(transport_id: str) -> str:
    """Кнопки для мастера по обслуживанию неоплаченного транспорта."""
    return (
        Keyboard(inline=True)
        .add(Callback("🔨 Сломать",  {"cmd": "mnt_break",  "ts": transport_id}), color=KeyboardButtonColor.NEGATIVE)
        .add(Callback("⚠️ Предупредить", {"cmd": "mnt_warn", "ts": transport_id}))
        .get_json()
    )


def kb_main_menu(is_master: bool = False) -> str:
    kb = (
        Keyboard(one_time=False)
        .add(Text("📋 Накладная"))
        .add(Text("🕵️ Контрабанда"))
        .row()
        .add(Text("🔧 Обслуживание"))
        .add(Text("📊 Табло"))
        .row()
        .add(Text("🚗 Купить транспорт"))
        .add(Text("ℹ️ Мой транспорт"))
    )
    if is_master:
        kb.row()
        kb.add(Text("👑 Меню мастера"), color=KeyboardButtonColor.PRIMARY)
    return kb.get_json()


def kb_master_menu() -> str:
    return (
        Keyboard(one_time=True)
        .add(Text("👥 Игроки"),          color=KeyboardButtonColor.PRIMARY)
        .add(Text("🏭 Хабы и доки"),     color=KeyboardButtonColor.PRIMARY)
        .row()
        .add(Text("🚦 Новый цикл"),      color=KeyboardButtonColor.POSITIVE)
        .add(Text("📈 Статистика"),      color=KeyboardButtonColor.PRIMARY)
        .row()
        .add(Text("🚫 Эмбарго"),         color=KeyboardButtonColor.PRIMARY)
        .add(Text("➕ Добавить мастера"), color=KeyboardButtonColor.PRIMARY)
        .row()
        .add(Text("🔨 Сломать ТС"),      color=KeyboardButtonColor.NEGATIVE)
        .add(Text("🔧 Починить ТС"),     color=KeyboardButtonColor.POSITIVE)
        .row()
        .add(Text("♻️ Сброс игры"),      color=KeyboardButtonColor.NEGATIVE)
        .add(Text("◀️ Назад"))
        .get_json()
    )
