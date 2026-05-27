# ============================================================
#  storage.py — хранилище игрового состояния (JSON-файл)
# ============================================================
import json
import copy
from pathlib import Path
from config import STATE_FILE
from data import INITIAL_TRANSPORT

# ── Структура состояния по умолчанию ───────────────────────
DEFAULT_STATE = {
    "players": {},          # vk_user_id (str) → {name, country, hub, confirmed, cycle_missed}
    "masters": [],          # список vk_user_id мастеров (int)
    "transport": [],        # список всех ТС
    "waybills": [],         # история накладных
    "smuggling": [],        # скрытые данные контрабанды
    "active_trips": [],     # активные рейсы (ожидают прибытия)
    "docks_occupied": {},   # hub → занято доков (int)
    "cycle": 0,             # текущий цикл
    "maintenance_paid": {}, # "cycle:transport_id" → bool
    "embargoes": [          # активные эмбарго
        {"from": "Европа", "to": "Россия", "except": ["Углеводороды", "Фарма"]},
        {"from": "Япония", "to": "Россия", "except": []},
        {"from": "США",    "to": "Иран",   "except": []},
        {"from": "Европа", "to": "Иран",   "except": []},
        {"from": "Россия", "to": "США",    "except": []},
    ],
}


def _load() -> dict:
    path = Path(STATE_FILE)
    if path.exists():
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    # Первый запуск — инициализируем транспорт
    state = copy.deepcopy(DEFAULT_STATE)
    state["transport"] = copy.deepcopy(INITIAL_TRANSPORT)
    _save(state)
    return state


def _save(state: dict) -> None:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


# ── Публичное API ───────────────────────────────────────────

def get_state() -> dict:
    return _load()


def save_state(state: dict) -> None:
    _save(state)


# ── Игроки ──────────────────────────────────────────────────

def get_player(user_id: int) -> dict | None:
    state = _load()
    return state["players"].get(str(user_id))


def add_player(user_id: int, name: str, country: str, hub: str) -> None:
    state = _load()
    state["players"][str(user_id)] = {
        "name": name,
        "country": country,
        "hub": hub,
        "confirmed": False,
        "cycles_missed": 0,
    }
    _save(state)


def confirm_player(user_id: int) -> None:
    state = _load()
    if str(user_id) in state["players"]:
        state["players"][str(user_id)]["confirmed"] = True
    _save(state)


def is_master(user_id: int) -> bool:
    from config import MASTER_IDS
    state = _load()
    return user_id in MASTER_IDS or user_id in state.get("masters", [])


def add_master(user_id: int) -> None:
    state = _load()
    if user_id not in state["masters"]:
        state["masters"].append(user_id)
    _save(state)


# ── Транспорт ────────────────────────────────────────────────

def get_transport_by_hub(hub: str, only_free: bool = False) -> list:
    state = _load()
    result = [t for t in state["transport"] if t["hub"] == hub]
    if only_free:
        result = [t for t in result if t["status"] == "свободен"]
    return result


def get_transport_by_id(transport_id: str) -> dict | None:
    state = _load()
    for t in state["transport"]:
        if t["id"] == transport_id:
            return t
    return None


def set_transport_status(transport_id: str, status: str, hub: str | None = None) -> None:
    """status: 'свободен' | 'в рейсе' | 'сломан'"""
    state = _load()
    for t in state["transport"]:
        if t["id"] == transport_id:
            t["status"] = status
            if hub:
                t["hub"] = hub
            break
    _save(state)


def add_transport(transport: dict) -> None:
    state = _load()
    state["transport"].append(transport)
    _save(state)


def next_transport_number(country_code: str, transport_type: str) -> int:
    """Возвращает следующий номер для нового транспорта страны."""
    type_letter = {"корабль": "К", "поезд": "П", "самолёт": "С"}[transport_type]
    prefix = f"{country_code}-{type_letter}-"
    state = _load()
    numbers = []
    for t in state["transport"]:
        if t["id"].startswith(prefix):
            try:
                numbers.append(int(t["id"].replace(prefix, "")))
            except ValueError:
                pass
    return max(numbers, default=0) + 1


# ── Доки ────────────────────────────────────────────────────

def get_docks_occupied(hub: str) -> int:
    state = _load()
    return state["docks_occupied"].get(hub, 0)


def change_docks(hub: str, delta: int) -> None:
    state = _load()
    current = state["docks_occupied"].get(hub, 0)
    state["docks_occupied"][hub] = max(0, current + delta)
    _save(state)


# ── Накладные и рейсы ────────────────────────────────────────

def add_waybill(waybill: dict) -> int:
    """Добавляет накладную и возвращает её ID."""
    state = _load()
    waybill_id = len(state["waybills"]) + 1
    waybill["id"] = waybill_id
    waybill["status"] = "ожидает_подтверждения"
    state["waybills"].append(waybill)
    _save(state)
    return waybill_id


def get_waybill(waybill_id: int) -> dict | None:
    state = _load()
    for w in state["waybills"]:
        if w["id"] == waybill_id:
            return w
    return None


def update_waybill_status(waybill_id: int, status: str) -> None:
    state = _load()
    for w in state["waybills"]:
        if w["id"] == waybill_id:
            w["status"] = status
            break
    _save(state)


def add_active_trip(trip: dict) -> None:
    state = _load()
    state["active_trips"].append(trip)
    _save(state)


def get_active_trips() -> list:
    state = _load()
    return state["active_trips"]


def remove_active_trip(waybill_id: int) -> None:
    state = _load()
    state["active_trips"] = [t for t in state["active_trips"] if t["waybill_id"] != waybill_id]
    _save(state)


# ── Контрабанда ──────────────────────────────────────────────

def add_smuggling(data: dict) -> None:
    state = _load()
    state["smuggling"].append(data)
    _save(state)


def get_smuggling_by_waybill(waybill_id: int) -> dict | None:
    state = _load()
    for s in state["smuggling"]:
        if s["waybill_id"] == waybill_id:
            return s
    return None


# ── Обслуживание ─────────────────────────────────────────────

def mark_maintenance_paid(cycle: int, transport_id: str) -> None:
    state = _load()
    state["maintenance_paid"][f"{cycle}:{transport_id}"] = True
    _save(state)


def is_maintenance_paid(cycle: int, transport_id: str) -> bool:
    state = _load()
    return state["maintenance_paid"].get(f"{cycle}:{transport_id}", False)


def get_current_cycle() -> int:
    return _load()["cycle"]


def increment_cycle() -> int:
    state = _load()
    state["cycle"] += 1
    _save(state)
    return state["cycle"]


# ── Эмбарго ─────────────────────────────────────────────────

def get_embargoes() -> list:
    return _load()["embargoes"]
