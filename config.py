"""
Configuración del Hotel Deal Finder.

Para obtener hotel_key de cada hotel:
1. Busca el hotel en TripAdvisor
2. La URL tiene formato: /Hotel_Review-g{GEO}-d{HOTEL}-Reviews-...
3. El hotel_key es: g{GEO}-d{HOTEL}
   Ejemplo: tripadvisor.com/Hotel_Review-g294305-d1427162-Reviews-W_Santiago
            → hotel_key = "g294305-d1427162"

O usa el endpoint de búsqueda de Xotelo:
   https://data.xotelo.com/api/search?query=W+Santiago&location_type=accommodation
"""

import os

# ─── Telegram Config ─────────────────────────────────────────────
# Opción 1: Variables de entorno (GitHub Actions secrets)
# Opción 2: Hardcodeados aquí (solo para uso local)
#
# Setup:
# 1. Crea un bot con @BotFather en Telegram → obtén el token
# 2. Envía un mensaje al bot, luego visita:
#    https://api.telegram.org/bot<TOKEN>/getUpdates
#    para obtener tu chat_id
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


# ─── Scan Settings ───────────────────────────────────────────────
SCAN_MONTHS_AHEAD = 6       # Meses hacia adelante a escanear
SCAN_NIGHTS = 2             # Noches por estadía (2 = fin de semana)
REQUEST_DELAY_SECONDS = 2   # Pausa entre requests (respeta rate limits)
USD_THRESHOLD = 120         # Umbral global por defecto (USD/noche)


# ─── Xotelo ──────────────────────────────────────────────────────
XOTELO_BASE_URL = "https://data.xotelo.com/api"


# ─── Database ────────────────────────────────────────────────────
DB_PATH = "hotel_prices.db"


# ─── Hotel List ──────────────────────────────────────────────────
# Cada hotel tiene:
#   name: nombre para mostrar
#   key: hotel_key de TripAdvisor/Xotelo (formato g{geo}-d{hotel})
#   threshold: umbral USD/noche para este hotel (override del global)
#
# NOTA: Los keys de abajo son de ejemplo basados en TripAdvisor Chile.
# Verifica cada key buscando el hotel en TripAdvisor y extrayendo
# los IDs de la URL, o usando el endpoint /search de Xotelo.

HOTELS = [
    # ═══════════════════════════════════════════
    # SANTIAGO - Cadenas Premium
    # ═══════════════════════════════════════════
    {
        "name": "W Santiago",
        "key": "g294305-d1427162",
        "threshold": 150,  # normalmente ~$200-300
    },
    {
        "name": "The Ritz-Carlton Santiago",
        "key": "g294305-d579566",
        "threshold": 200,  # normalmente ~$300-450
    },
    {
        "name": "Mandarin Oriental Santiago",
        "key": "g294305-d25210837",
        "threshold": 250,  # normalmente ~$400+
    },
    {
        "name": "Hotel Santiago, a Hyatt",
        "key": "g294305-d302166",
        "threshold": 130,  # normalmente ~$180-250
    },
    {
        "name": "Sheraton Santiago",
        "key": "g294305-d301848",
        "threshold": 100,  # normalmente ~$140-200
    },

    # ═══════════════════════════════════════════
    # SANTIAGO - Boutique de Lujo
    # ═══════════════════════════════════════════
    {
        "name": "The Singular Santiago",
        "key": "g294305-d7370637",
        "threshold": 160,  # normalmente ~$220-350
    },
    {
        "name": "Hotel Magnolia Santiago",
        "key": "g294305-d10432877",
        "threshold": 120,  # normalmente ~$160-250
    },
    {
        "name": "Solace Hotel Santiago",
        "key": "g294305-d8446529",
        "threshold": 90,   # normalmente ~$120-180
    },
    {
        "name": "Le Reve Boutique Hotel",
        "key": "g294305-d625625",
        "threshold": 100,  # normalmente ~$140-200
    },
    {
        "name": "Noi Vitacura",
        "key": "g294305-d1809797",
        "threshold": 110,  # normalmente ~$150-220
    },
    {
        "name": "Cumbres Lastarria",
        "key": "g294305-d6480093",
        "threshold": 100,  # normalmente ~$130-200
    },
    {
        "name": "The Aubrey Santiago",
        "key": "g294305-d1900981",
        "threshold": 120,  # normalmente ~$160-250
    },
    {
        "name": "Ladera Hotel Santiago",
        "key": "g294305-d15078498",
        "threshold": 100,
    },

    # ═══════════════════════════════════════════
    # VIÑA DEL MAR
    # ═══════════════════════════════════════════
    {
        "name": "Sheraton Miramar Viña del Mar",
        "key": "g303674-d1486729",
        "threshold": 150,  # normalmente ~$200-300
    },
    {
        "name": "Hotel del Mar Viña del Mar",
        "key": "g303674-d579228",
        "threshold": 120,  # normalmente ~$160-250
    },
    {
        "name": "Enjoy Viña del Mar Hotel",
        "key": "g303674-d305193",
        "threshold": 100,  # normalmente ~$130-200
    },
    {
        "name": "Hotel Boutique Acontraluz",
        "key": "g303674-d7108041",
        "threshold": 80,   # normalmente ~$100-160
    },
]
