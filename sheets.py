# ============================================================
#  sheets.py — синхронизация с Google Sheets
# ============================================================
import gspread
from google.oauth2.service_account import Credentials
from datetime import datetime
from config import GOOGLE_CREDENTIALS_FILE, SPREADSHEET_ID
from storage import get_state

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

_client = None


def _get_client():
    global _client
    if _client is None:
        creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
        _client = gspread.authorize(creds)
    return _client


def _get_sheet(tab_name: str):
    try:
        gc = _get_client()
        sh = gc.open_by_key(SPREADSHEET_ID)
        return sh.worksheet(tab_name)
    except Exception as e:
        print(f"[Sheets] Ошибка доступа к вкладке '{tab_name}': {e}")
        return None


# ── ТАБЛО ────────────────────────────────────────────────────

def update_tablo():
    """Обновляет вкладку ТАБЛО активными рейсами."""
    ws = _get_sheet("ТАБЛО")
    if not ws:
        return

    state = get_state()
    trips = state.get("active_trips", [])

    # Заголовки
    ws.clear()
    ws.update("A1", [[f"Обновлено: {datetime.now().strftime('%d.%m %H:%M')}"]])

    # Самолёты
    planes = [t for t in trips if t["transport_type"] == "самолёт"]
    trains_ships = [t for t in trips if t["transport_type"] != "самолёт"]

    rows = [["✈️ САМОЛЁТЫ", "", "", "", "", "", ""]]
    rows.append(["№ТС", "Товар", "Кол-во", "Хаб отправки", "Хаб прибытия", "Время прибытия", ""])
    for t in planes:
        rows.append([
            t["transport_id"], t["goods"], t["goods_amount"],
            t["hub_from"], t["hub_to"], t["arrival_time"], ""
        ])

    rows.append(["", "", "", "", "", "", ""])
    rows.append(["🚢 ПОЕЗДА И КОРАБЛИ", "", "", "", "", "", ""])
    rows.append(["№ТС", "Товар", "Кол-во", "Хаб отправки", "Хаб прибытия", "Время прибытия", ""])
    for t in trains_ships:
        rows.append([
            t["transport_id"], t["goods"], t["goods_amount"],
            t["hub_from"], t["hub_to"], t["arrival_time"], ""
        ])

    ws.update(f"A3", rows)


# ── НАКЛАДНЫЕ ────────────────────────────────────────────────

def append_waybill(waybill: dict):
    """Добавляет строку в историю накладных."""
    ws = _get_sheet("Накладные")
    if not ws:
        return

    # Инициализация заголовков при первом запуске
    if ws.row_count < 2 or not ws.cell(1, 1).value:
        ws.update("A1", [["ID", "Время", "Отправитель", "ТС", "Тип", "Товар",
                           "Кол-во", "Откуда", "Куда", "Топливо", "Прибытие", "Статус"]])

    row = [
        waybill.get("id"), waybill.get("created_at"), waybill.get("sender_name"),
        waybill.get("transport_id"), waybill.get("transport_type"),
        waybill.get("goods"), waybill.get("goods_amount"),
        waybill.get("hub_from"), waybill.get("hub_to"),
        waybill.get("fuel_amount"), waybill.get("arrival_time"),
        waybill.get("status"),
    ]
    ws.append_row(row)


# ── ОБСЛУЖИВАНИЕ ─────────────────────────────────────────────

def update_maintenance(cycle: int, transport_id: str, player_name: str):
    ws = _get_sheet("Обслуживание")
    if not ws:
        return
    ws.append_row([cycle, transport_id, player_name,
                   datetime.now().strftime("%d.%m %H:%M"), "✅"])


# ── СТАТИСТИКА ──────────────────────────────────────────────

def update_statistics():
    ws = _get_sheet("Статистика")
    if not ws:
        return

    state = get_state()
    waybills = [w for w in state.get("waybills", []) if w.get("status") == "доставлен"]

    # Подсчёт по странам
    export = {}
    import_ = {}
    goods_stat = {}

    for w in waybills:
        hub_from = w.get("hub_from", "")
        hub_to   = w.get("hub_to", "")
        goods    = w.get("goods", "")
        amount   = int(w.get("goods_amount", 0))

        export[hub_from] = export.get(hub_from, 0) + amount
        import_[hub_to]  = import_.get(hub_to, 0)  + amount
        goods_stat[goods] = goods_stat.get(goods, 0) + amount

    ws.clear()
    ws.update("A1", [["📦 СТАТИСТИКА ТОРГОВЛИ", ""]])
    ws.update("A3", [["Хаб", "Экспорт"]] + [[k, v] for k, v in sorted(export.items(), key=lambda x: -x[1])])

    offset = len(export) + 5
    ws.update(f"A{offset}", [["Хаб", "Импорт"]] + [[k, v] for k, v in sorted(import_.items(), key=lambda x: -x[1])])

    offset2 = offset + len(import_) + 3
    ws.update(f"A{offset2}", [["Товар", "Объём"]] + [[k, v] for k, v in sorted(goods_stat.items(), key=lambda x: -x[1])])
