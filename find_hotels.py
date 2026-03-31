"""
Busca hotel_keys en Xotelo para agregar hoteles a tu config.

Uso:
    python find_hotels.py "W Santiago"
    python find_hotels.py "Ritz Carlton Santiago"
    python find_hotels.py --location "Santiago Chile"
"""

import sys
import json
import httpx


XOTELO_BASE = "https://data.xotelo.com/api"


def search_hotel(query: str):
    """Busca un hotel por nombre."""
    resp = httpx.get(
        f"{XOTELO_BASE}/search",
        params={"query": query, "location_type": "accommodation"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    if data.get("error"):
        print(f"Error: {data['error']}")
        return

    results = data.get("result", {}).get("list", [])
    if not results:
        print("No se encontraron resultados.")
        return

    print(f"\n{'='*60}")
    print(f"Resultados para: {query}")
    print(f"{'='*60}\n")

    for h in results[:10]:
        print(f"  Nombre:   {h.get('name', 'N/A')}")
        print(f"  Key:      {h.get('hotel_key', 'N/A')}")
        print(f"  Lugar:    {h.get('short_place_name', 'N/A')}")
        print(f"  URL:      {h.get('url', 'N/A')}")
        print()


def list_location(location_key: str, limit: int = 30):
    """Lista hoteles por location key."""
    resp = httpx.get(
        f"{XOTELO_BASE}/list",
        params={
            "location_key": location_key,
            "limit": limit,
            "sort": "best_value",
        },
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    results = data.get("result", {}).get("list", [])
    total = data.get("result", {}).get("total_count", 0)

    print(f"\nTotal hoteles en location: {total}")
    print(f"Mostrando: {len(results)}\n")

    for h in results:
        stars = h.get("review_summary", {}).get("rating", "?")
        price_range = h.get("price_ranges", {})
        price_min = price_range.get("minimum", "?")
        price_max = price_range.get("maximum", "?")

        print(f"  ⭐{stars} {h['name']}")
        print(f"     Key: {h['key']}  |  ${price_min}-${price_max}/noche")
        print()


def search_location(query: str):
    """Busca location keys (ciudades/regiones)."""
    resp = httpx.get(
        f"{XOTELO_BASE}/search",
        params={"query": query, "location_type": "geo"},
        timeout=15,
    )
    resp.raise_for_status()
    data = resp.json()

    results = data.get("result", {}).get("list", [])
    if not results:
        print("No se encontraron ubicaciones.")
        return

    print(f"\nUbicaciones encontradas:")
    for loc in results[:5]:
        print(f"  {loc.get('name', 'N/A')}")
        print(f"  Location key: {loc.get('location_key', 'N/A')}")
        print(f"  Place: {loc.get('place_name', 'N/A')}")
        print()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso:")
        print('  python find_hotels.py "W Santiago"')
        print('  python find_hotels.py --location "Santiago Chile"')
        print('  python find_hotels.py --list g294305')
        sys.exit(1)

    if sys.argv[1] == "--location":
        search_location(" ".join(sys.argv[2:]))
    elif sys.argv[1] == "--list":
        list_location(sys.argv[2], limit=int(sys.argv[3]) if len(sys.argv) > 3 else 30)
    else:
        search_hotel(" ".join(sys.argv[1:]))
