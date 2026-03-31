# Hotel Deal Finder 🏨

Buscador automático de ofertas en hoteles de lujo en Santiago y Viña del Mar.
Escanea precios via Xotelo API (gratis), detecta ofertas bajo un umbral USD fijo,
y envía alertas por Telegram.

## Setup rápido

```bash
# 1. Instalar dependencias
pip install -r requirements.txt

# 2. Configurar Telegram (opcional pero recomendado)
#    - Habla con @BotFather en Telegram → crea un bot → copia el token
#    - Envía cualquier mensaje a tu bot
#    - Visita: https://api.telegram.org/bot<TU_TOKEN>/getUpdates
#    - Copia el chat_id del resultado
#    - Edita config.py con tu token y chat_id

# 3. Verificar hotel keys
python find_hotels.py "W Santiago"
python find_hotels.py --list g294305  # listar hoteles en Santiago

# 4. Ajustar umbrales en config.py
#    Cada hotel tiene su threshold en USD/noche

# 5. Ejecutar
python deal_finder.py
```

## Cómo funciona

1. **Escanea** ~17 hoteles de lujo para fechas a 6 meses vista
2. **Consulta** precios en Booking, Expedia, Agoda, Hotels.com via Xotelo
3. **Compara** contra tu umbral USD personalizado por hotel
4. **Alerta** via Telegram cuando el precio está bajo el umbral
5. **Guarda** histórico en SQLite para análisis futuro

## Deploy en GitHub Actions (gratis)

```bash
# 1. Crear repo privado en GitHub
gh repo create hotel-deal-finder --private
cd hotel-deal-finder
git init && git add -A && git commit -m "initial"
git remote add origin https://github.com/TU_USER/hotel-deal-finder.git
git push -u origin main

# 2. Agregar secrets de Telegram
#    Ir a: Settings → Secrets and variables → Actions → New repository secret
#    Agregar:
#      TELEGRAM_BOT_TOKEN = tu_token
#      TELEGRAM_CHAT_ID   = tu_chat_id

# 3. Listo! Corre automáticamente 2x/día (8am y 8pm Chile)
#    También puedes correrlo manualmente: Actions → Hotel Deal Scanner → Run workflow
```

El workflow guarda el histórico de precios (SQLite) haciendo commit automático al repo.
2,000 minutos gratis/mes en repos privados — tu scanner usa ~300 min/mes.

## Alternativa: cron local

```bash
# Si prefieres correrlo en tu máquina
0 8 * * * cd /ruta/al/proyecto && python deal_finder.py >> scanner.log 2>&1
```

## Archivos

| Archivo | Descripción |
|---------|-------------|
| `deal_finder.py` | Script principal - escaneo y alertas |
| `config.py` | Lista de hoteles, umbrales, credenciales |
| `find_hotels.py` | Helper para buscar hotel_keys |
| `hotel_prices.db` | Base de datos SQLite (se crea automáticamente) |

## Agregar hoteles

```bash
# Buscar por nombre
python find_hotels.py "Four Seasons Santiago"

# Buscar ubicaciones
python find_hotels.py --location "Valparaiso Chile"

# Listar hoteles de una ciudad
python find_hotels.py --list g303674  # Viña del Mar
```

Luego agrega el hotel a `config.py` con su key y threshold.

## Notas

- Xotelo es gratuito y no requiere API key
- Los precios son por noche en USD
- El delay entre requests (2s) respeta rate limits de Xotelo
- Los hotel_keys se obtienen de las URLs de TripAdvisor
- El script escanea miércoles y viernes cada 2 semanas para los próximos 6 meses
