"""
Hotel Deal Finder - Santiago & Viña del Mar
Escanea precios de hoteles de lujo via Xotelo API,
detecta ofertas bajo umbral USD, y notifica via Telegram.
"""

import json
import sqlite3
import time
import logging
from datetime import datetime, timedelta
from pathlib import Path
from dataclasses import dataclass

import httpx

from config import (
    HOTELS,
    TELEGRAM_BOT_TOKEN,
    TELEGRAM_CHAT_ID,
    SCAN_MONTHS_AHEAD,
    SCAN_NIGHTS,
    USD_THRESHOLD,
    XOTELO_BASE_URL,
    DB_PATH,
    REQUEST_DELAY_SECONDS,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)


# ─── Data Models ────────────────────────────────────────────────

@dataclass
class HotelRate:
    hotel_name: str
    hotel_key: str
    checkin: str
    checkout: str
    ota_name: str
    ota_code: str
    rate_usd: float
    scanned_at: str


@dataclass
class Deal:
    hotel_name: str
    checkin: str
    checkout: str
    best_ota: str
    best_rate: float
    threshold: float
    all_rates: list


# ─── Database ───────────────────────────────────────────────────

def init_db(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_name TEXT NOT NULL,
            hotel_key TEXT NOT NULL,
            checkin TEXT NOT NULL,
            checkout TEXT NOT NULL,
            ota_name TEXT NOT NULL,
            ota_code TEXT NOT NULL,
            rate_usd REAL NOT NULL,
            scanned_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS deals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hotel_name TEXT NOT NULL,
            checkin TEXT NOT NULL,
            checkout TEXT NOT NULL,
            best_ota TEXT NOT NULL,
            best_rate REAL NOT NULL,
            threshold REAL NOT NULL,
            notified_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_rates_hotel_date
        ON rates (hotel_key, checkin, scanned_at)
    """)
    conn.commit()
    return conn


def save_rates(conn: sqlite3.Connection, rates: list[HotelRate]):
    conn.executemany(
        """INSERT INTO rates
           (hotel_name, hotel_key, checkin, checkout, ota_name, ota_code, rate_usd, scanned_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        [(r.hotel_name, r.hotel_key, r.checkin, r.checkout,
          r.ota_name, r.ota_code, r.rate_usd, r.scanned_at) for r in rates],
    )
    conn.commit()


def was_deal_notified(conn: sqlite3.Connection, hotel_name: str, checkin: str) -> bool:
    """Evita notificar la misma oferta dos veces en el mismo día."""
    today = datetime.now().strftime("%Y-%m-%d")
    row = conn.execute(
        """SELECT 1 FROM deals
           WHERE hotel_name = ? AND checkin = ? AND notified_at LIKE ?
           LIMIT 1""",
        (hotel_name, checkin, f"{today}%"),
    ).fetchone()
    return row is not None


def save_deal(conn: sqlite3.Connection, deal: Deal):
    conn.execute(
        """INSERT INTO deals
           (hotel_name, checkin, checkout, best_ota, best_rate, threshold, notified_at)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (deal.hotel_name, deal.checkin, deal.checkout,
         deal.best_ota, deal.best_rate, deal.threshold,
         datetime.now().isoformat()),
    )
    conn.commit()


# ─── Xotelo API ─────────────────────────────────────────────────

def fetch_rates(
    client: httpx.Client,
    hotel_key: str,
    checkin: str,
    checkout: str,
    currency: str = "USD",
) -> list[dict] | None:
    """Consulta Xotelo API para un hotel y fechas específicas."""
    try:
        resp = client.get(
            f"{XOTELO_BASE_URL}/rates",
            params={
                "hotel_key": hotel_key,
                "chk_in": checkin,
                "chk_out": checkout,
                "currency": currency,
            },
            timeout=30,
        )
        resp.raise_for_status()
        data = resp.json()

        if data.get("error"):
            log.warning(f"Xotelo error for {hotel_key}: {data['error']}")
            return None

        return data.get("result", {}).get("rates", [])

    except httpx.HTTPError as e:
        log.error(f"HTTP error fetching {hotel_key}: {e}")
        return None
    except Exception as e:
        log.error(f"Unexpected error fetching {hotel_key}: {e}")
        return None


# ─── Telegram ────────────────────────────────────────────────────

def send_telegram(message: str):
    """Envía mensaje via Telegram Bot API."""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        log.warning("Telegram no configurado, imprimiendo en consola:")
        print(f"\n{'='*50}\n{message}\n{'='*50}\n")
        return

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        resp = httpx.post(
            url,
            json={
                "chat_id": TELEGRAM_CHAT_ID,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=10,
        )
        resp.raise_for_status()
        log.info("Telegram notification sent")
    except Exception as e:
        log.error(f"Telegram send failed: {e}")


def format_deal_message(deal: Deal) -> str:
    """Formatea un deal para Telegram."""
    rates_text = "\n".join(
        f"  • {r['name']}: ${r['rate']:.0f}"
        for r in sorted(deal.all_rates, key=lambda x: x["rate"])[:5]
    )
    savings_pct = ((deal.threshold - deal.best_rate) / deal.threshold) * 100

    return (
        f"🏨 <b>OFERTA: {deal.hotel_name}</b>\n\n"
        f"📅 {deal.checkin} → {deal.checkout}\n"
        f"💰 <b>${deal.best_rate:.0f} USD/noche</b> en {deal.best_ota}\n"
        f"🎯 Umbral: ${deal.threshold:.0f} ({savings_pct:.0f}% menos)\n\n"
        f"Comparación:\n{rates_text}"
    )


# ─── Core Scanner ────────────────────────────────────────────────

def generate_date_pairs(months_ahead: int, nights: int) -> list[tuple[str, str]]:
    """Genera pares checkin/checkout para los próximos N meses.
    Escanea cada viernes y sábado (fines de semana) + 1 día entre semana.
    """
    today = datetime.now().date()
    end_date = today + timedelta(days=months_ahead * 30)
    pairs = []

    current = today + timedelta(days=7)  # empezar desde la próxima semana
    while current <= end_date:
        # Viernes (4) y Miércoles (2) de cada semana
        for target_weekday in [2, 4]:
            days_ahead = (target_weekday - current.weekday()) % 7
            checkin = current + timedelta(days=days_ahead)
            if checkin <= end_date:
                checkout = checkin + timedelta(days=nights)
                pairs.append((checkin.strftime("%Y-%m-%d"), checkout.strftime("%Y-%m-%d")))

        current += timedelta(weeks=2)  # cada 2 semanas para no saturar API

    return pairs


def scan_hotel(
    client: httpx.Client,
    conn: sqlite3.Connection,
    hotel_name: str,
    hotel_key: str,
    threshold: float,
    date_pairs: list[tuple[str, str]],
) -> list[Deal]:
    """Escanea un hotel para todas las fechas y retorna deals encontrados."""
    deals = []
    now = datetime.now().isoformat()

    for checkin, checkout in date_pairs:
        rates = fetch_rates(client, hotel_key, checkin, checkout)
        time.sleep(REQUEST_DELAY_SECONDS)  # rate limiting

        if not rates:
            continue

        # Guardar todas las tarifas
        hotel_rates = [
            HotelRate(
                hotel_name=hotel_name,
                hotel_key=hotel_key,
                checkin=checkin,
                checkout=checkout,
                ota_name=r["name"],
                ota_code=r["code"],
                rate_usd=r["rate"],
                scanned_at=now,
            )
            for r in rates
            if r.get("rate") and r["rate"] > 0
        ]
        if hotel_rates:
            save_rates(conn, hotel_rates)

        # Encontrar mejor precio
        valid_rates = [r for r in rates if r.get("rate") and r["rate"] > 0]
        if not valid_rates:
            continue

        best = min(valid_rates, key=lambda x: x["rate"])

        if best["rate"] <= threshold:
            if not was_deal_notified(conn, hotel_name, checkin):
                deal = Deal(
                    hotel_name=hotel_name,
                    checkin=checkin,
                    checkout=checkout,
                    best_ota=best["name"],
                    best_rate=best["rate"],
                    threshold=threshold,
                    all_rates=valid_rates,
                )
                deals.append(deal)
                save_deal(conn, deal)
                log.info(
                    f"🔥 DEAL: {hotel_name} @ ${best['rate']:.0f} "
                    f"({checkin}) via {best['name']}"
                )

    return deals


def run():
    """Ejecuta el escaneo completo."""
    log.info("=" * 60)
    log.info("Hotel Deal Finder - Iniciando escaneo")
    log.info("=" * 60)

    conn = init_db()
    date_pairs = generate_date_pairs(SCAN_MONTHS_AHEAD, SCAN_NIGHTS)
    log.info(f"Fechas a escanear: {len(date_pairs)} combinaciones")
    log.info(f"Hoteles a escanear: {len(HOTELS)}")
    log.info(f"Total requests estimados: {len(date_pairs) * len(HOTELS)}")

    all_deals = []

    with httpx.Client() as client:
        for hotel in HOTELS:
            name = hotel["name"]
            key = hotel["key"]
            threshold = hotel.get("threshold", USD_THRESHOLD)

            log.info(f"\nEscaneando: {name} (umbral: ${threshold})")
            deals = scan_hotel(client, conn, name, key, threshold, date_pairs)
            all_deals.extend(deals)
            log.info(f"  → {len(deals)} ofertas encontradas")

    # Notificar
    if all_deals:
        log.info(f"\n🎯 Total ofertas: {len(all_deals)}")
        for deal in all_deals:
            msg = format_deal_message(deal)
            send_telegram(msg)
            time.sleep(1)  # no spamear Telegram
    else:
        log.info("\nSin ofertas bajo umbral hoy.")

    # Resumen diario
    summary = (
        f"📊 <b>Resumen diario</b>\n\n"
        f"Hoteles escaneados: {len(HOTELS)}\n"
        f"Fechas revisadas: {len(date_pairs)}\n"
        f"Ofertas encontradas: {len(all_deals)}"
    )
    send_telegram(summary)

    conn.close()
    log.info("Escaneo completado.")


if __name__ == "__main__":
    run()
