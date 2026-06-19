import os, asyncio, math, aiohttp
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import CommandStart

BOT_TOKEN = os.getenv("BOT_TOKEN")
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
users = {}

main_kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Я ГОЛОДЕН 🍔", request_location=True)]], resize_keyboard=True)
next_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="Крути барабан дальше 🎰", callback_data="next")]])

def get_filter():
    h = datetime.now().hour
    if 6 <= h < 11: return "cafe|bakery|coffee_shop", "Завтрак"
    if 11 <= h < 16: return "restaurant|fast_food", "Обед"
    return "restaurant|cafe|bar|pub", "Ужин"

def haversine(lat1, lon1, lat2, lon2): # считаем расстояние без geopy
    R = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2
    return int(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)))

async def search_osm(lat, lon):
    amenity, label = get_filter()
    query = f'[out:json];(node["amenity"~"{amenity}"](around:500,{lat},{lon});way["amenity"~"{amenity}"](around:500,{lat},{lon}););out center 30;'
    url = "https://overpass-api.de/api/interpreter"
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get(url, params={"data": query}, timeout=15) as r:
                data = await r.json()
    except: return [], label
    places = []
    for el in data.get("elements", []):
        name = el.get("tags", {}).get("name")
        if not name: continue
        plat, plon = (el['lat'], el['lon']) if el['type']=='node' else (el['center']['lat'], el['center']['lon'])
        places.append({"name": name, "lat": plat, "lon": plon, "dist": haversine(lat, lon, plat, plon)})
    return sorted(places, key=lambda x: x["dist"]), label

@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("Нажми кнопку и отправь гео.", reply_markup=main_kb)

@dp.message(F.location)
async def loc(m: Message):
    places, label = await search_osm(m.location.latitude, m.location.longitude)
    if not places: return await m.answer("В радиусе 500м пусто.")
    users[m.from_user.id] = {"p": places, "i": 0}
    await send(m.chat.id, m.from_user.id)

async def send(chat, uid):
    p = users[uid]["p"][users[uid]["i"]]
    walk = max(1, p["dist"] // 75)
    await bot.send_location(chat, p["lat"], p["lon"])
    await bot.send_message(chat, f"<b>ИДИ СЮДА:</b>\n\n🍽 <b>{p['name']}</b>\n🚶 ~{walk} мин ({p['dist']}м)", parse_mode="HTML", reply_markup=next_kb)

@dp.callback_query(F.data == "next")
async def nxt(c):
    await c.answer(); users[c.from_user.id]["i"] += 1
    await send(c.message.chat.id, c.from_user.id)

async def main(): await dp.start_polling(bot)
if __name__ == "__main__": asyncio.run(main())