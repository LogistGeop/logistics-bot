# ============================================================
#  config.py — настройки бота
# ============================================================
import os

# ── ВКонтакте ──────────────────────────────────────────────
VK_TOKEN = os.getenv("VK_TOKEN", "vk1.a.hnGouzC2FNIkgpchzqs8Dt547fSFBkQXtIJOJI6Gx3ytPvYmvyGNoeqk4QgrHiE2dRSnW2qgZcBBvK_b8ZniiZd7K3L7PQOhh5uYH32s8B9BTnQGWnzGIzs3diXWxSC-FRnV4jLdRx01amFdWA_8kgOiMHxLg-fxMRbib6auKaLret-mKLu6vEcPkjcZjAtyBsGjJ_0B-C7MUTAloJusAA")

# ID мастеров (VK user_id). Первый мастер вписывается вручную.
# Остальных можно добавить командой /добавить_мастера
MASTER_IDS = [
    133712455,  # ← замените на свой VK ID
]

# ── Google Sheets ───────────────────────────────────────────
# Путь к JSON-ключу сервисного аккаунта Google
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")

# ID таблицы Google Sheets (из URL: /spreadsheets/d/ВОТ_ЭТО/edit)
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "1T45x9uxtC6YEoDo-2clHmjVemj3n6oVwjka06o-PdWo")

# ── Хранилище состояния игры ────────────────────────────────
# Бот хранит игровое состояние в JSON-файле для быстрого доступа
STATE_FILE = "game_state.json"

# ── Настройки игры ──────────────────────────────────────────
# Через сколько минут после команды /новый_цикл
# считается, что цикл начался (для отсчёта штрафов)
CYCLE_WARNING_AFTER_MINUTES = 30   # предупреждение
CYCLE_BREAK_AFTER_CYCLES   = 2    # сломать после N неоплаченных циклов
