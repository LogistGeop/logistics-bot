# ============================================================
#  scheduler.py — проверка прибытия рейсов каждую минуту
# ============================================================
import asyncio
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from vkbottle.bot import Bot
import storage
import sheets
from config import MASTER_IDS


def _parse_time(time_str: str):
    """Парсит время вида 'ЧЧ:ММ' в datetime сегодняшнего дня."""
    try:
        now = datetime.now()
        t = datetime.strptime(time_str.strip(), "%H:%M")
        return now.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
    except Exception:
        return None


async def check_arrivals(bot: Bot):
    """Проверяет активные рейсы и уведомляет при прибытии."""
    trips = storage.get_active_trips()
    now = datetime.now()
    arrived = [t for t in trips if (arr := _parse_time(t.get("arrival_time",""))) and now >= arr]

    for trip in arrived:
        waybill_id     = trip["waybill_id"]
        transport_id   = trip["transport_id"]
        transport_type = trip["transport_type"]
        hub_from       = trip["hub_from"]
        hub_to         = trip["hub_to"]
        goods          = trip["goods"]
        goods_amount   = trip["goods_amount"]
        sender_id      = trip["sender_id"]
        sender_name    = trip["sender_name"]

        # ── Транспорт возвращается в хаб ОТПРАВКИ ────────────
        # Логика: транспорт принадлежит стране отправителя,
        # поэтому после доставки возвращается домой
        return_hub = hub_from
        storage.set_transport_status(transport_id, "свободен", hub=return_hub)

        # Освобождаем dok в хабе прибытия (корабль выгрузился и уехал)
        if transport_type == "корабль":
            storage.change_docks(hub_to, -1)

        # Обновляем статус накладной
        storage.update_waybill_status(waybill_id, "доставлен")
        storage.remove_active_trip(waybill_id)

        # Обновляем табло
        try:
            sheets.update_tablo()
        except Exception as e:
            print(f"[scheduler] Ошибка табло: {e}")

        # Уведомляем отправителя
        try:
            await bot.api.messages.send(
                user_id=sender_id,
                message=(
                    f"📦 Груз прибыл!\n\n"
                    f"Накладная #{waybill_id}\n"
                    f"🚗 Транспорт: {transport_id}\n"
                    f"📦 {goods} — {goods_amount} ед.\n"
                    f"🏭 Доставлено в: {hub_to}\n\n"
                    f"🔄 Транспорт возвращается в «{return_hub}»"
                ),
                random_id=0,
            )
        except Exception as e:
            print(f"[scheduler] Ошибка уведомления отправителя: {e}")

        # Уведомляем мастеров
        state = storage.get_state()
        all_masters = list(set(MASTER_IDS + state.get("masters", [])))
        for master_id in all_masters:
            try:
                await bot.api.messages.send(
                    user_id=master_id,
                    message=(
                        f"✅ Рейс #{waybill_id} доставлен!\n"
                        f"🚗 {transport_id} | {goods} {goods_amount} ед.\n"
                        f"📍 {hub_from} → {hub_to}\n"
                        f"🔄 ТС вернулся в «{return_hub}»\n"
                        f"👤 {sender_name}"
                    ),
                    random_id=0,
                )
            except Exception as e:
                print(f"[scheduler] Ошибка уведомления мастера: {e}")

        print(f"[scheduler] Рейс #{waybill_id} доставлен в {hub_to}, ТС вернулся в {return_hub}")


def setup_scheduler(bot: Bot) -> AsyncIOScheduler:
    scheduler = AsyncIOScheduler(timezone="Europe/Moscow")
    scheduler.add_job(
        check_arrivals,
        trigger="interval",
        minutes=1,
        args=[bot],
        id="check_arrivals",
    )
    scheduler.start()
    print("[scheduler] Запущен. Проверка прибытий каждую минуту.")
    return scheduler
