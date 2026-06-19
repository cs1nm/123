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

def haversine(lat1, lon1, lat2, lon2):
    R = 6371000; p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin(math.radians(lat2-lat1)/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(math.radians(lon2-lon1)/2)**2
    return int(R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a)))

async def search_osm(lat, lon):
    amenity = "cafe|restaurant|bar|fast_food|pub"
    query = f'[out:json];(node["amenity"~"{amenity}"](around:500,{lat},{lon}););out 30;'
    try:
        async with aiohttp.ClientSession() as s:
            async with s.get("https://overpass-api.de/api/interpreter", params={"data": query}, timeout=10) as r:
                data = await r.json()
    except: return []
    places = []
    for el in data.get("elements", []):
        name = el.get("tags", {}).get("name")
        if name: places.append({"name": name, "lat": el['lat'], "lon": el['lon'], "dist": haversine(lat, lon, el['lat'], el['lon'])})
    return sorted(places, key=lambda x: x["dist"])

@dp.message(CommandStart())
async def start(m: Message): await m.answer("Жми кнопку", reply_markup=main_kb)

@dp.message(F.location)
async def loc(m: Message):
    places = await search_osm(m.location.latitude, m.location.longitude)
    if not places: return await m.answer("В 500м пусто")
    users[m.from_user.id] = {"p": places, "i": 0}
    p = places[0]; await bot.send_location(m.chat.id, p['lat'], p['lon'])
    await m.answer(f"<b>ИДИ СЮДА:</b>\n\n🍽 <b>{p['name']}</b>\n🚶 {p['dist']}м", parse_mode="HTML", reply_markup=next_kb)

@dp.callback_query(F.data == "next")
async def nxt(c):
    await c.answer(); users[c.from_user.id]["i"] += 1
    p = users[c.from_user.id]["p"][users[c.from_user.id]["i"]]
    await bot.send_location(c.message.chat.id, p['lat'], p['lon'])
    await c.message.answer(f"<b>ИДИ СЮДА:</b>\n\n🍽 <b>{p['name']}</b>", parse_mode="HTML", reply_markup=next_kb)

async def main(): await dp.start_polling(bot)
if __name__ == "__main__": asyncio.run(main())
