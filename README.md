# Telegram Bot с облачным AI

Telegram бот с интеграцией облачного AI (Groq/OpenAI), курсом биткоина и криптоновостями.

**Не требует установки Ollama локально!** Работает с облачными AI API.

## Функции

- `/start` - приветствие и справка
- `/btc` - текущий курс Bitcoin (USD, GBP, EUR)
- `/ask <вопрос>` - задать вопрос AI модели (Groq/OpenAI)
- `/news [тема]` - последние новости по теме (по умолчанию криптовалюты)

## Установка

### 1. Зависимости

```bash
pip install -r requirements.txt
```

### 2. Telegram Bot Token

1. Найдите [@BotFather](https://t.me/botfather) в Telegram
2. Отправьте `/newbot` и следуйте инструкциям
3. Скопируйте полученный токен
4. Добавьте в `.env`:
   ```
   BOT_TOKEN=ваш_токен_здесь
   ```

### 3. Облачный AI (Groq - рекомендуемый)

**Groq** - бесплатный tier, очень быстрый, OpenAI-совместимый API.

#### Получение API ключа Groq:

1. Зарегистрируйтесь на [console.groq.com](https://console.groq.com)
2. Создайте новый API ключ
3. Добавьте в `.env`:
   ```
   AI_PROVIDER=groq
   AI_API_KEY=ваш_groq_api_key
   AI_MODEL=llama-3.3-70b-versatile
   ```

#### Доступные модели Groq:
- `llama-3.3-70b-versatile` - Llama 3.3 70B (рекомендуется)
- `llama3-8b-8192` - Llama 3 8B (быстрее)
- `mixtral-8x7b-32768` - Mixtral 8x7B
- `gemma-7b-it` - Gemma 7B

### 4. OpenAI API (альтернатива)

Если хотите использовать OpenAI вместо Groq:

1. Получите API ключ на [platform.openai.com](https://platform.openai.com)
2. Добавьте в `.env`:
   ```
   AI_PROVIDER=openai
   AI_API_KEY=ваш_openai_api_key
   AI_MODEL=gpt-4o
   ```

### 5. NewsAPI (опционально)

Для функции `/news` нужен ключ NewsAPI:

1. Зарегистрируйтесь на [newsapi.org](https://newsapi.org)
2. Получите бесплатный API ключ
3. Добавьте в `.env`:
   ```
   NEWS_API_KEY=ваш_ключ_newsapi
   ```

**Без этого ключа функция `/news` не будет работать.**

## Запуск

### Локальный запуск

```bash
python bot.py
```

### Запуск через Docker

#### С помощью Docker Compose (рекомендуется):

```bash
docker-compose up -d
```

Для остановки:
```bash
docker-compose down
```

Для просмотра логов:
```bash
docker-compose logs -f
```

#### С помощью Docker:

```bash
docker build -t telegram-crypto-bot .
docker run -d --name telegram-crypto-bot --env-file .env telegram-crypto-bot
```

Для остановки:
```bash
docker stop telegram-crypto-bot
docker rm telegram-crypto-bot
```

## Структура проекта

- `bot.py` - основной код бота
- `.env` - переменные окружения (не коммитить в git)
- `requirements.txt` - зависимости Python
- `cache.json` - файл кэша (создается автоматически)
- `Dockerfile` - конфигурация Docker контейнера
- `docker-compose.yml` - конфигурация Docker Compose
- `.dockerignore` - исключения для Docker

## Troubleshooting

### AI не отвечает

1. Проверьте, что `AI_API_KEY` указан в `.env`
2. Убедитесь, что ключ действительный (проверьте в консоли провайдера)
3. Проверьте, что модель указана правильно

### Бот не запускается

- Проверьте, что `BOT_TOKEN` указан в `.env`
- Убедитесь, что все зависимости установлены:
  ```bash
  pip install -r requirements.txt
  ```

## Системные требования

- Python 3.10+
- Linux/Windows/Mac
- Интернет-соединение (для облачных API)
