# ============================================================
#  validators.py — проверка данных накладной
# ============================================================
from data import TRACKED_HUBS, TRANSPORT_STATS
import storage


def check_capacity(transport_type: str, goods_amount: int) -> str | None:
    """Возвращает текст ошибки или None если всё ок."""
    max_cap = TRANSPORT_STATS[transport_type]["capacity"]
    if goods_amount > max_cap:
        return (
            f"⚠️ Превышена грузоподъёмность!\n"
            f"{transport_type.capitalize()} везёт максимум {max_cap} ед., "
            f"ты указал {goods_amount} ед."
        )
    return None


def check_fuel_country(hub_from: str, fuel_country: str) -> str | None:
    """Топливо должно быть из той же страны, что и хаб отправки."""
    # Упрощённая проверка: топливо должно совпадать с регионом хаба
    # Мастер может скорректировать вручную при подтверждении
    if fuel_country.lower() not in hub_from.lower():
        # Не блокируем — только предупреждаем мастера
        return (
            f"⚠️ Внимание: топливо из «{fuel_country}», "
            f"хаб отправки «{hub_from}». "
            f"Мастер проверит соответствие."
        )
    return None


def check_dock_available(hub_to: str) -> str | None:
    """Проверяет наличие свободного дока в хабе прибытия (только для кораблей)."""
    if hub_to not in TRACKED_HUBS:
        return None  # Не отслеживаемый хаб — пропускаем
    total_docks = TRACKED_HUBS[hub_to]
    occupied = storage.get_docks_occupied(hub_to)
    if occupied >= total_docks:
        return (
            f"⚠️ В хабе «{hub_to}» нет свободных доков!\n"
            f"Доков всего: {total_docks}, занято: {occupied}.\n"
            f"Дождись освобождения или выбери другой хаб прибытия."
        )
    return None


def check_embargo(hub_from: str, hub_to: str, goods: str) -> str | None:
    """Проверяет наличие эмбарго между хабами для данного товара."""
    embargoes = storage.get_embargoes()
    for emb in embargoes:
        from_match = emb["from"].lower() in hub_from.lower() or hub_from.lower() in emb["from"].lower()
        to_match   = emb["to"].lower()   in hub_to.lower()   or hub_to.lower()   in emb["to"].lower()
        if from_match and to_match:
            exceptions = [e.lower() for e in emb.get("except", [])]
            if goods.lower() not in exceptions:
                return (
                    f"🚫 Эмбарго! Торговля между «{hub_from}» и «{hub_to}» "
                    f"запрещена для товара «{goods}».\n"
                    f"Используй /контрабанда для нелегальной перевозки."
                )
    return None


def check_transport_available(transport_id: str, hub_from: str) -> str | None:
    """Проверяет что транспорт свободен, исправен и находится в нужном хабе."""
    t = storage.get_transport_by_id(transport_id)
    if not t:
        return f"❌ Транспорт «{transport_id}» не найден в системе."
    if t["status"] == "в рейсе":
        return f"❌ Транспорт «{transport_id}» сейчас в рейсе. Дождись прибытия."
    if t["status"] == "сломан":
        return f"❌ Транспорт «{transport_id}» сломан. Нужен ремонт (мастер)."
    if t["hub"].lower() != hub_from.lower():
        return (
            f"❌ Транспорт «{transport_id}» сейчас находится в «{t['hub']}», "
            f"а не в «{hub_from}»."
        )
    return None


def full_waybill_check(
    transport_id: str,
    transport_type: str,
    hub_from: str,
    hub_to: str,
    goods: str,
    goods_amount: int,
    fuel_country: str,
) -> list[str]:
    """Запускает все проверки и возвращает список предупреждений/ошибок."""
    errors = []

    e = check_transport_available(transport_id, hub_from)
    if e:
        errors.append(e)

    e = check_capacity(transport_type, goods_amount)
    if e:
        errors.append(e)

    e = check_embargo(hub_from, hub_to, goods)
    if e:
        errors.append(e)

    if transport_type == "корабль":
        e = check_dock_available(hub_to)
        if e:
            errors.append(e)

    e = check_fuel_country(hub_from, fuel_country)
    if e:
        errors.append(e)  # Это предупреждение, не блокирует

    return errors
