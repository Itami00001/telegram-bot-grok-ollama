import asyncio
import json
import os
import time
from datetime import datetime
from typing import Optional, Dict, Any

import aiohttp
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import Message
from dotenv import load_dotenv
from openai import AsyncOpenAI

load_dotenv()

# ---------- Конфигурация ----------
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не задан")

# Облачный AI (Groq / Ollama Cloud)
AI_PROVIDER = os.getenv("AI_PROVIDER", "groq")  # groq, ollama_cloud
AI_API_KEY = os.getenv("AI_API_KEY")
AI_API_URL = os.getenv("AI_API_URL")  # опционально, для кастомных endpoint
AI_MODEL = os.getenv("AI_MODEL", "llama3-70b-8192")  # модель по умолчанию для Groq

# CoinDesk API (альернативный источник)
COINDESK_API_URL = "https://api.coindesk.com/v1/bpi/currentprice.json"
COINDESK_API_KEY = os.getenv("COINDESK_API_KEY")  # опционально

# Binance API (альтернативный источник для BTC)
BINANCE_API_URL = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"

# NewsAPI
NEWS_API_KEY = os.getenv("NEWS_API_KEY")

# ---------- Логирование конфигурации ----------
print("=" * 50)
print("КОНФИГУРАЦИЯ БОТА:")
print(f"BOT_TOKEN: {'{' + BOT_TOKEN[:10] + '...}' if BOT_TOKEN else 'НЕ ЗАДАН'}")
print(f"AI_PROVIDER: {AI_PROVIDER}")
print(f"AI_API_KEY: {'{' + AI_API_KEY[:10] + '...}' if AI_API_KEY else 'НЕ ЗАДАН'}")
print(f"AI_API_URL: {AI_API_URL if AI_API_URL else 'НЕ ЗАДАН (используется стандартный)'}")
print(f"AI_MODEL: {AI_MODEL}")
print(f"COINDESK_API_KEY: {'{' + COINDESK_API_KEY[:10] + '...}' if COINDESK_API_KEY else 'НЕ ЗАДАН'}")
print(f"NEWS_API_KEY: {'{' + NEWS_API_KEY[:10] + '...}' if NEWS_API_KEY else 'НЕ ЗАДАН'}")
print("=" * 50)

# Настройки кэша (в секундах)
CACHE_TTL = {
    "price": 60,      # цену BTC кэшируем на 1 минуту
    "news": 300,      # новости на 5 минут
}

CACHE_FILE = "cache.json"

# ---------- Класс для кэширования ----------
class FileCache:
    def __init__(self, filename: str):
        self.filename = filename
        self._load()

    def _load(self):
        if os.path.exists(self.filename):
            with open(self.filename, "r") as f:
                try:
                    self.data = json.load(f)
                except:
                    self.data = {}
        else:
            self.data = {}

    def _save(self):
        with open(self.filename, "w") as f:
            json.dump(self.data, f, indent=2)

    def get(self, key: str) -> Optional[Any]:
        entry = self.data.get(key)
        if entry and entry["expires"] > time.time():
            return entry["value"]
        return None

    def set(self, key: str, value: Any, ttl_seconds: int):
        self.data[key] = {
            "value": value,
            "expires": time.time() + ttl_seconds
        }
        self._save()

cache = FileCache(CACHE_FILE)

# ---------- Инициализация бота ----------
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# ---------- Функции API ----------
async def get_btc_price() -> str:
    """Получает текущую цену BTC с CoinDesk или Binance (с кэшем 60 сек)"""
    print(f"\n[BTC ЗАПРОС] Попытка получить цену BTC")
    
    cached = cache.get("btc_price")
    if cached:
        print("[BTC] Использование кэшированных данных")
        return cached

    # Сначала пробуем CoinDesk
    headers = {}
    if COINDESK_API_KEY:
        headers["Authorization"] = f"Bearer {COINDESK_API_KEY}"
        print(f"[BTC] CoinDesk: Используется API ключ")
    
    print(f"[BTC] CoinDesk: Попытка подключения к {COINDESK_API_URL}")
    
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(COINDESK_API_URL, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                print(f"[BTC] CoinDesk: Статус ответа: {resp.status}")
                if resp.status == 200:
                    data = await resp.json()
                    print(f"[BTC] CoinDesk: Получены данные")
                    bpi = data.get("bpi", {})
                    usd = bpi.get("USD", {}).get("rate_float", 0)
                    gbp = bpi.get("GBP", {}).get("rate_float", 0)
                    eur = bpi.get("EUR", {}).get("rate_float", 0)
                    updated = data.get("time", {}).get("updated", "неизвестно")

                    result = (
                        f"📈 *Bitcoin (BTC) курсы:*\\n"
                        f"🇺🇸 USD: ${usd:,.2f}\\n"
                        f"🇬🇧 GBP: £{gbp:,.2f}\\n"
                        f"🇪🇺 EUR: €{eur:,.2f}\\n"
                        f"🕒 Обновлено: {updated}"
                    )
                    cache.set("btc_price", result, CACHE_TTL["price"])
                    print(f"[BTC] CoinDesk УСПЕХ: Данные сохранены в кэш")
                    return result
                else:
                    print(f"[BTC] CoinDesk ОШИБКА: Статус {resp.status}")
        except Exception as e:
            print(f"[BTC] CoinDesk ОШИБКА: {str(e)[:100]}")
        
        # Если CoinDesk не сработал, пробуем Binance
        print(f"[BTC] Binance: Попытка подключения к {BINANCE_API_URL}")
        try:
            async with session.get(BINANCE_API_URL, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                print(f"[BTC] Binance: Статус ответа: {resp.status}")
                if resp.status == 200:
                    data = await resp.json()
                    print(f"[BTC] Binance: Получены данные")
                    price = float(data.get("price", 0))
                    
                    result = (
                        f"📈 *Bitcoin (BTC) курс:*\\n"
                        f"🇺🇸 USD: ${price:,.2f}\\n"
                        f"🕒 Источник: Binance API"
                    )
                    cache.set("btc_price", result, CACHE_TTL["price"])
                    print(f"[BTC] Binance УСПЕХ: Данные сохранены в кэш")
                    return result
                else:
                    print(f"[BTC] Binance ОШИБКА: Статус {resp.status}")
        except Exception as e:
            print(f"[BTC] Binance ОШИБКА: {str(e)[:100]}")
        
        return "❌ Не удалось получить цену BTC. Ни CoinDesk, ни Binance недоступны. Проверьте интернет соединение."


# ---------- Инициализация AI клиента ----------
ai_client = None
if AI_API_KEY:
    base_url = AI_API_URL if AI_API_URL else None
    if AI_PROVIDER == "groq":
        base_url = base_url or "https://api.groq.com/openai/v1"
    elif AI_PROVIDER == "ollama_cloud":
        base_url = base_url or "https://ollama.com/api"
    print(f"Инициализация AI клиента: provider={AI_PROVIDER}, base_url={base_url}")
    ai_client = AsyncOpenAI(api_key=AI_API_KEY, base_url=base_url)
    print("AI клиент успешно инициализирован")
else:
    print("ПРЕДУПРЕЖДЕНИЕ: AI_API_KEY не задан - AI функции не будут работать")


async def ask_ai(prompt: str) -> str:
    """Отправляет запрос к облачному AI (Groq/Ollama Cloud)"""
    print(f"\n[AI ЗАПРОС] prompt: {prompt[:50]}...")
    print(f"[AI КОНФИГ] provider={AI_PROVIDER}, model={AI_MODEL}")
    
    if not ai_client:
        print("[AI ОШИБКА] AI клиент не инициализирован (отсутствует AI_API_KEY)")
        return "❌ AI не настроен: отсутствует AI_API_KEY в .env файле"

    try:
        print(f"[AI] Отправка запроса к {AI_PROVIDER}...")
        print(f"[AI] Base URL: {ai_client.base_url}")
        response = await ai_client.chat.completions.create(
            model=AI_MODEL,
            messages=[
                {"role": "system", "content": "Ты полезный AI-ассистент. Отвечай на русском языке, если вопрос на русском."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            max_tokens=2048,
            timeout=120.0
        )
        result = response.choices[0].message.content
        print(f"[AI УСПЕХ] Получен ответ длиной {len(result)} символов")
        print(f"[AI ОТВЕТ] {result[:100]}...")
        return result
    except Exception as e:
        error_msg = str(e)
        print(f"[AI ОШИБКА] {error_msg}")
        if "Connection" in error_msg or "connect" in error_msg.lower():
            return f"❌ Ошибка подключения к AI: Проверьте интернет соединение и правильность API_URL в .env"
        elif "401" in error_msg or "authentication" in error_msg.lower():
            return f"❌ Ошибка авторизации AI: Неверный API_KEY в .env"
        elif "404" in error_msg:
            return f"❌ Ошибка AI: Модель '{AI_MODEL}' не найдена. Проверьте название модели в .env"
        else:
            return f"❌ Ошибка AI: {error_msg}"


async def get_crypto_news(query: str = "cryptocurrency", limit: int = 3) -> str:
    """Новости через NewsAPI с кэшем (ключ темы + лимит)"""
    if not NEWS_API_KEY:
        return "❌ NewsAPI не настроен (отсутствует NEWS_API_KEY)"

    cache_key = f"news_{query}_{limit}"
    cached = cache.get(cache_key)
    if cached:
        return cached

    url = "https://newsapi.org/v2/everything"
    params = {
        "q": query,
        "apiKey": NEWS_API_KEY,
        "language": "en",
        "sortBy": "publishedAt",
        "pageSize": limit
    }
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, params=params, timeout=10) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    articles = data.get("articles", [])
                    if not articles:
                        result = f"Новости по запросу '{query}' не найдены"
                    else:
                        news_lines = []
                        for idx, art in enumerate(articles[:limit], 1):
                            title = art.get("title", "Без заголовка")
                            url_news = art.get("url", "#")
                            published = art.get("publishedAt", "")[:10]  # YYYY-MM-DD
                            news_lines.append(f"{idx}. [{title}]({url_news})  _{published}_")
                        result = "📰 *Последние новости о криптовалютах:*\n\n" + "\n\n".join(news_lines)
                    cache.set(cache_key, result, CACHE_TTL["news"])
                    return result
                else:
                    return f"Ошибка NewsAPI: {resp.status}"
        except Exception as e:
            return f"Ошибка при получении новостей: {e}"


# ---------- Обработчики команд ----------
@dp.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "🤖 Привет! Я бот-посредник между тобой и искусственным интеллектом, а ещё показываю курс биткоина и криптоновости.\n\n"
        "/btc — текущий курс BTC\n"
        "/ask <вопрос> — задать вопрос AI модели (Groq/Ollama Cloud)\n"
        "/news [тема] — новости по теме (по умолчанию 'cryptocurrency')\n"
        "Примеры: /news ethereum   или   /ask Что такое децентрализация?"
    )

@dp.message(Command("btc"))
async def cmd_btc(message: Message):
    await message.answer("🔄 Запрашиваю курс биткоина...")
    result = await get_btc_price()
    await message.answer(result, parse_mode="Markdown")

@dp.message(Command("ask"))
async def cmd_ask(message: Message):
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("Напиши вопрос после /ask, например: /ask Как работает блокчейн?")
        return
    user_question = args[1]
    thinking = await message.answer("🧠 Передаю вопрос модели AI...")
    response = await ask_ai(user_question)
    await thinking.delete()
    if len(response) > 4000:
        response = response[:4000] + "...(обрезано)"
    await message.answer(response)

@dp.message(Command("news"))
async def cmd_news(message: Message):
    args = message.text.split(maxsplit=1)
    topic = args[1] if len(args) > 1 else "cryptocurrency"
    await message.answer(f"📡 Ищу новости по теме '{topic}'...")
    result = await get_crypto_news(topic, limit=5)
    await message.answer(result, parse_mode="Markdown", disable_web_page_preview=True)

# ---------- Запуск ----------
async def main():
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())