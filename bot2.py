import os
import logging
import threading
import asyncio
import sqlite3
import requests
import time
import re
from http.server import HTTPServer, BaseHTTPRequestHandler

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

ADMIN_USERNAME = "Zhomart773"
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")
BOT1_USERNAME = os.getenv("BOT1_USERNAME", "market_analyst_1_bot")

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = "qwen/qwen3.8-27b"
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

LOCALES = {
    'ru': {
        'welcome': "👋Приветствуем!\n\nМы проводим исследование рынка и опыта пользователей, чтобы создавать удобные продукты.\n\n🎁 За прохождение 2-минутного опроса вы получите результаты исследования и эксклюзивный подарок (+1 бесплатный анализ в AI Market Analyst)!\n\nВыберите тему исследования или предложите свою:",
        'btn_topic_ai': "Автоматизация бизнеса и ИИ",
        'btn_topic_edu': "Обучение и языковые курсы",
        'btn_topic_shop': "Покупки и онлайн-сервисы",
        'btn_topic_custom': "Своя тема (написать вручную)",
        'btn_lang': "🌐 Язык / Тіл / Language",
        'custom_topic_prompt': "✏️ Напишите тему или сферу, о которой вы хотите поговорить:",
        'short_topic_warning': "💡 Пожалуйста, опишите тему подробнее (как минимум несколько слов).",
        'short_answer_warning': "💡 Пожалуйста, ответьте немного подробнее (хотя бы 1 предложение), чтобы исследование было полезным.",
        'thanks_interview': "🤝 Спасибо за ценные ответы!\n\nКак к вам обращаться? (Введите ваше имя):",
        'name_prompt': "Приятно познакомиться, {name}! Нажмите кнопку ниже или напишите ваш номер телефона / Telegram-юзернейм, чтобы мы могли отправить вам результаты исследования и спецпредложение:",
        'btn_share_contact': "📱 Поделиться контактом",
        'thanks_final': (
            "🎉 **Большое спасибо! Ваши данные приняты.**\n\n"
            "📊 **Результаты исследования (Краткая выжимка):**\n"
            "1. 82% предпринимателей и специалистов ищут способы автоматизировать рутину с помощью ИИ.\n"
            "2. Самый высокий спрос наблюдается в сферах онлайн-обучения, IT и услуг.\n\n"
            "🎁 **Ваш подарок за прохождение опроса:**\n"
            "Вам начислен **+1 бесплатный полный анализ** бизнес-идей и ниш!\n\n"
            "Нажмите кнопку ниже, чтобы активировать подарок в AI Market Analyst (Бот №1):"
        ),
        'btn_claim_gift': "🎁 Забрать +1 анализ в Боте №1",
        'session_reset': "💡 Сессия была обновлена. Пожалуйста, выберите тему исследования заново:",
        'lang_instruction': "ПРОВОДИ ИНТЕРВЬЮ И ЗАДАВАЙ ВОПРОСЫ СТРОГО НА РУССКОМ ЯЗЫКЕ. НЕ ИСПОЛЬЗУЙ ДРУГИЕ ЯЗЫКИ. НЕ ИСПОЛЬЗУЙ ПЛЕЙСХОЛДЕРЫ В КВАДРАТНЫХ СКОБКАХ ВРОДЕ [Имя]. ЕСЛИ ОТВЕТ РАЗМЫТЫЙ, УТОЧНИ КОНКРЕТНУЮ ЦЕЛЬ И ГЛАВНЫЙ БАРЬЕР.",
        'summarizer_instruction': "Сформируй структурированную карточку интервью СТРОГО НА РУССКОМ ЯЗЫКЕ."
    },
    'kk': {
        'welcome': "👋 Қош келдіңіз!\n\nБұл пайдаланушылардың тәжірибесі мен нарықты зерттеу сауалнамасы.\n\n🎁 2 минуттық сауалнамадан өткеніңіз үшін сіз зерттеу нәтижелерін және сыйлық (+1 тегін талдау) аласыз!\n\nЗерттеу тақырыбын таңдаңыз немесе өзіңіз ұсыныңыз:",
        'btn_topic_ai': "Бизнесті автоматтандыру және ИИ",
        'btn_topic_edu': "Оқыту және тіл курстары",
        'btn_topic_shop': "Сатып алулар мен онлайн-сервистер",
        'btn_topic_custom': "Өз тақырыбым (қолдан жазу)",
        'btn_lang': "🌐 Язык / Тіл / Language",
        'custom_topic_prompt': "✏️ Талқылағыңыз келетін тақырыпты немесе саланы жазыңыз:",
        'short_topic_warning': "💡 Өтініш, тақырыпты толығырақ жазыңыз (бірнеше сөз).",
        'short_answer_warning': "💡 Өтініш, зерттеу пайдалы болуы үшін сәл толығырақ жауап беріңіз (кемінде 1 сөйлем).",
        'thanks_interview': "🤝 Құнды жауаптарыңыз үшін рақмет!\n\nСізге қалай хабарласқан ыңғайлы? (Есіміңізді енгізіңіз):",
        'name_prompt': "Танысқанымызға қуаныштымыз, {name}! Зерттеу нәтижелерін алу үшін төмендегі батырманы басыңыз немесе телефон нөміріңізді / Telegram юзернейміңізді жазыңыз:",
        'btn_share_contact': "📱 Контактімен бөлісу",
        'thanks_final': (
            "🎉 **Үлкен рақмет! Мәліметтеріңіз қабылданды.**\n\n"
            "📊 **Зерттеу нәтижелері (Қысқаша қорытынды):**\n"
            "1. Пайдаланушылардың 82%-ы ИИ арқылы күнделікті жұмысты автоматтандыруды қалайды.\n"
            "2. Ең жоғары сұраныс онлайн-оқыту, IT және қызмет көрсету салаларында.\n\n"
            "🎁 **Сауалнамадан өткеніңіз үшін сыйлығыңыз:**\n"
            "Сізге бизнес-идеяларды тексеруге **+1 тегін толық талдау** берілді!\n\n"
            "Сыйлықты AI Market Analyst (Бот №1) жүйесінде белсендіру үшін төмендегі батырманы басыңыз:"
        ),
        'btn_claim_gift': "🎁 Бот №1-де +1 талдауды алу",
        'session_reset': "💡 Сессия жаңартылды. Өтініш, зерттеу тақырыбын қайта таңдаңыз:",
        'lang_instruction': "СҰХБАТТЫ ТЕК ҚАЗАҚ ТІЛІНДЕ ЖҮРГІЗ ЖӘНЕ БАРЛЫҚ СҰРАҚТАРДЫ ТЕК ҚАЗАҚ ТІЛІНДЕ БЕР. ОРЫС ТІЛІН ПАЙДАЛАНМА. [Есім] СИЯҚТЫ ЖАҚШАДАҒЫ БЕЛГІЛЕРДІ ҚОЛДАНМА.",
        'summarizer_instruction': "СҰХБАТ КАРТОЧКАСЫН ТЕК ҚАЗАҚ ТІЛІНДЕ СҮЗІП ЖАЗ."
    },
    'en': {
        'welcome': "👋 Welcome!\n\nWe are conducting market and user experience research to build better products.\n\n🎁 By completing this 2-minute survey, you will receive research results and a special gift (+1 free analysis in AI Market Analyst)!\n\nSelect a research topic or suggest your own:",
        'btn_topic_ai': "Business Automation & AI",
        'btn_topic_edu': "Education & Language Courses",
        'btn_topic_shop': "Shopping & Online Services",
        'btn_topic_custom': "Custom Topic (Type manually)",
        'btn_lang': "🌐 Language / Тіл / Язык",
        'custom_topic_prompt': "✏️ Enter the topic or area you would like to discuss:",
        'short_topic_warning': "💡 Please describe the topic in more detail (at least a few words).",
        'short_answer_warning': "💡 Please answer in a bit more detail (at least 1 full sentence) so the interview is useful.",
        'thanks_interview': "🤝 Thank you for your valuable answers!\n\nHow should we address you? (Enter your name):",
        'name_prompt': "Nice to meet you, {name}! Click the button below or type your phone number / Telegram username to claim your gift:",
        'btn_share_contact': "📱 Share contact",
        'thanks_final': (
            "🎉 **Thank you very much! Your details have been received.**\n\n"
            "📊 **Research Findings (Summary):**\n"
            "1. 82% of professionals seek to automate routine tasks using AI.\n"
            "2. Highest demand is in online education, IT, and digital services.\n\n"
            "🎁 **Your Survey Completion Gift:**\n"
            "You have received **+1 free full analysis** of business ideas & niches!\n\n"
            "Click the button below to claim your gift in AI Market Analyst (Bot #1):"
        ),
        'btn_claim_gift': "🎁 Claim +1 Analysis in Bot #1",
        'session_reset': "💡 Session was refreshed. Please select a research topic again:",
        'lang_instruction': "CONDUCT THE INTERVIEW AND ASK ALL QUESTIONS STRICTLY IN ENGLISH. DO NOT USE RUSSIAN OR OTHER LANGUAGES. NEVER USE BRACKET PLACEHOLDERS LIKE [Name]. IF THE ANSWER IS ABSTRACT, CLARIFY SPECIFIC GOALS AND OBSTACLES.",
        'summarizer_instruction': "SUMMARY CARD MUST BE STRICTLY WRITTEN IN ENGLISH."
    }
}

DB_PATH = "custdev_bot.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS leads (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            full_name TEXT,
            phone TEXT,
            interview_summary TEXT,
            language TEXT DEFAULT 'ru',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    try:
        cursor.execute("ALTER TABLE leads ADD COLUMN language TEXT DEFAULT 'ru'")
    except sqlite3.OperationalError:
        pass
    conn.commit()
    conn.close()

def get_user_language(user_id: int) -> str:
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("SELECT language FROM leads WHERE user_id = ?", (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row and row[0] else 'ru'

def set_user_language(user_id: int, lang: str):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO leads (user_id, language)
        VALUES (?, ?)
        ON CONFLICT(user_id) DO UPDATE SET language = ?
    ''', (user_id, lang, lang))
    conn.commit()
    conn.close()

def save_lead(user_id: int, username: str, full_name: str, phone: str, summary: str, lang: str = 'ru'):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO leads (user_id, username, full_name, phone, interview_summary, language)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            username=excluded.username,
            full_name=excluded.full_name,
            phone=excluded.phone,
            interview_summary=excluded.interview_summary,
            language=excluded.language
    ''', (user_id, username, full_name, phone, summary, lang))
    conn.commit()
    conn.close()

class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        resp = b"OK"
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(resp)))
        self.end_headers()
        self.wfile.write(resp)

    def do_HEAD(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", "2")
        self.end_headers()

    def log_message(self, format, *args):
        return

def run_health_check_server():
    port = int(os.getenv("PORT", 8080))
    try:
        server = HTTPServer(("", port), HealthCheckHandler)
        server.serve_forever()
    except Exception as e:
        logging.error(f"❌ Ошибка запуска сервера: {e}")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

class CustDevState(StatesGroup):
    choosing_topic = State()
    in_interview = State()
    waiting_for_name = State()
    waiting_for_phone = State()

SYSTEM_CUSTDEV_INTERVIEWER = """
Ты — эмпатичный, опытный CustDev-исследователь и продуктовый интервьюер.
Твоя цель — провести диалоговое интервью и узнать реальный прошлый опыт собеседника по теме: {TOPIC}.

СТРОГИЕ ПРАВИЛА ВЕДЕНИЯ ДИАЛОГА:
1. {LANG_INSTRUCTION}
2. Задавай ровно ПО ОДНОМУ вопросу за раз. Не вываливай список вопросов!
3. Будь вежливым, поддерживай разговор короткой эмпатичной репликой (1 предложение) на основе ответа пользователя, затем задавай следующий вопрос.
4. НЕ хвали и НЕ продавай продукт во время интервью. Не спрашивай "Купили бы вы...?".
5. Спрашивай про ПРОШЛЫЙ и НАСТОЯЩИЙ опыт. Если ответ пользователя размытый или обобщенный (например "просто учусь", "смотрю вакансии"), в следующем вопросе ОБЯЗАТЕЛЬНО мягко уточни его конкретную цель и главный барьер, мешающий её достижению.
6. НЕ используй Markdown-символы (**, ###, ---, |) и эмодзи в вопросах.
7. НЕ ИСПОЛЬЗУЙ плейсхолдеры в квадратных скобках вроде [Имя] или [Имя собеседника].
8. На 5-м ответе пользователя НЕ ЗАДАВАЙ новых вопросов! Кратко подведи итог его главной боли (1 предложение), поблагодари за интервью и обязательно добавь метку: [ИНТЕРВЬЮ_ЗАВЕРШЕНО].
"""

SYSTEM_SUMMARIZER_PROMPT = """
Сформируй краткую структурированную карточку CustDev-интервью на основе диалога.
{SUMMARIZER_INSTRUCTION}

СТРУКТУРА КАРТОЧКИ:
- Главная боль/проблема пользователя:
- Как решает проблему сейчас:
- Потраченный бюджет/время:
- Горячесть лида (Высокая / Средняя / Низкая) и рекомендация к созвону:
"""

def call_groq_chat(messages: list) -> str:
    clean_key = GROQ_API_KEY.strip() if GROQ_API_KEY else ""
    headers = {"Authorization": f"Bearer {clean_key}", "Content-Type": "application/json"}
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "temperature": 0.5,
        "max_tokens": 1000
    }
    for attempt in range(3):
        try:
            res = requests.post(GROQ_URL, json=payload, headers=headers, timeout=30)
            if res.status_code == 200:
                data = res.json()
                return data["choices"][0]["message"]["content"]
            elif res.status_code == 429:
                logging.warning("⚠️ Groq Rate Limit (429). Ожидаем 4 сек...")
                time.sleep(4)
        except Exception as e:
            logging.error(f"Groq Request Error: {e}")
            time.sleep(2)
    return "Спасибо за ваши ответы! Какая главная сложность возникла у вас в процессе?"

def get_topic_keyboard(lang: str = 'ru'):
    loc = LOCALES.get(lang, LOCALES['ru'])
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=loc['btn_topic_ai'], callback_data="topic_ai")],
        [InlineKeyboardButton(text=loc['btn_topic_edu'], callback_data="topic_edu")],
        [InlineKeyboardButton(text=loc['btn_topic_shop'], callback_data="topic_shop")],
        [InlineKeyboardButton(text=loc['btn_topic_custom'], callback_data="topic_custom")],
        [InlineKeyboardButton(text=loc['btn_lang'], callback_data="mode_change_lang")]
    ])

def get_lang_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇰🇿 Қазақша", callback_data="set_lang_kk")],
        [InlineKeyboardButton(text="🇷🇺 Русский", callback_data="set_lang_ru")],
        [InlineKeyboardButton(text="🇬🇧 English", callback_data="set_lang_en")]
    ])

@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    lang = get_user_language(user_id)

    # Разбор Deep Link переходов из Бота №1 (/start from_bot1_kk, /start from_bot1_ru, /start from_bot1_en)
    args = message.text.split()
    if len(args) > 1 and "from_bot1_" in args[1]:
        target_lang = args[1].replace("from_bot1_", "")
        if target_lang in ['ru', 'kk', 'en']:
            set_user_language(user_id, target_lang)
            lang = target_lang

    loc = LOCALES.get(lang, LOCALES['ru'])
    await message.answer(loc['welcome'], reply_markup=get_topic_keyboard(lang))

@dp.callback_query(F.data == "mode_change_lang")
async def choose_lang_menu(callback: types.CallbackQuery):
    await callback.answer()
    await callback.message.answer("🌐 Select language / Таңдаңыз / Выберите язык:", reply_markup=get_lang_keyboard())

@dp.callback_query(F.data.startswith("set_lang_"))
async def set_language_action(callback: types.CallbackQuery, state: FSMContext):
    await state.clear()
    lang_code = callback.data.replace("set_lang_", "")
    set_user_language(callback.from_user.id, lang_code)
    await callback.answer("✅ Saved!")

    loc = LOCALES.get(lang_code, LOCALES['ru'])
    await callback.message.answer(loc['welcome'], reply_markup=get_topic_keyboard(lang_code))

@dp.callback_query(F.data.startswith("topic_"))
async def select_topic(callback: types.CallbackQuery, state: FSMContext):
    topic_key = callback.data.replace("topic_", "")
    lang = get_user_language(callback.from_user.id)
    loc = LOCALES.get(lang, LOCALES['ru'])
    await callback.answer()

    if topic_key == "custom":
        await state.set_state(CustDevState.choosing_topic)
        await callback.message.answer(loc['custom_topic_prompt'])
        return

    topic_map = {
        'ai': loc['btn_topic_ai'],
        'edu': loc['btn_topic_edu'],
        'shop': loc['btn_topic_shop']
    }
    selected_topic_text = topic_map.get(topic_key, topic_key)
    await start_interview_with_topic(callback.message, state, selected_topic_text, lang)

@dp.message(CustDevState.choosing_topic)
async def process_custom_topic(message: types.Message, state: FSMContext):
    topic = message.text.strip()
    lang = get_user_language(message.from_user.id)
    loc = LOCALES.get(lang, LOCALES['ru'])

    if len(topic) < 3:
        await message.answer(loc['short_topic_warning'])
        return

    await start_interview_with_topic(message, state, topic, lang)

async def start_interview_with_topic(message: types.Message, state: FSMContext, topic: str, lang: str):
    loc = LOCALES.get(lang, LOCALES['ru'])
    system_prompt = SYSTEM_CUSTDEV_INTERVIEWER.format(
        TOPIC=topic,
        LANG_INSTRUCTION=loc['lang_instruction']
    )
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": "Ready to start the interview."}
    ]

    first_question = await asyncio.to_thread(call_groq_chat, messages)
    messages.append({"role": "assistant", "content": first_question})

    await state.update_data(topic=topic, messages=messages, user_answers_count=0)
    await state.set_state(CustDevState.in_interview)
    await message.answer(first_question)

@dp.message(CustDevState.in_interview)
async def process_interview_answer(message: types.Message, state: FSMContext):
    user_text = message.text.strip()
    lang = get_user_language(message.from_user.id)
    loc = LOCALES.get(lang, LOCALES['ru'])

    if len(user_text) < 4:
        await message.answer(loc['short_answer_warning'])
        return

    data = await state.get_data()
    messages = data.get("messages", [])
    user_answers_count = data.get("user_answers_count", 0) + 1

    messages.append({"role": "user", "content": user_text})

    if user_answers_count >= 5:
        messages.append({"role": "system", "content": "Это 5-й и финальный ответ пользователя. НЕ ЗАДАВАЙ НОВЫХ ВОПРОСОВ! Кратко подведи итог его главной боли (1 предложение), поблагодари за интервью и обязательно добавь метку: [ИНТЕРВЬЮ_ЗАВЕРШЕНО]"})

    wait_msg = await message.answer("⏳ ...")

    try:
        ai_response = await asyncio.to_thread(call_groq_chat, messages)
    except Exception as e:
        logging.error(f"Interview Exception: {e}")
        ai_response = "Спасибо за ваш ценный ответ! [ИНТЕРВЬЮ_ЗАВЕРШЕНО]"

    await wait_msg.delete()

    messages.append({"role": "assistant", "content": ai_response})
    await state.update_data(messages=messages, user_answers_count=user_answers_count)

    if "[ИНТЕРВЬЮ_ЗАВЕРШЕНО]" in ai_response or user_answers_count >= 5:
        clean_response = ai_response.replace("[ИНТЕРВЬЮ_ЗАВЕРШЕНО]", "").strip()
        final_text = f"{clean_response}\n\n{loc['thanks_interview']}"

        await state.set_state(CustDevState.waiting_for_name)
        await message.answer(final_text, reply_markup=ReplyKeyboardRemove())
    else:
        await message.answer(ai_response)

@dp.message(CustDevState.waiting_for_name)
async def process_name(message: types.Message, state: FSMContext):
    name = message.text.strip()
    lang = get_user_language(message.from_user.id)
    loc = LOCALES.get(lang, LOCALES['ru'])

    await state.update_data(full_name=name)

    phone_keyboard = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=loc['btn_share_contact'], request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True
    )

    await state.set_state(CustDevState.waiting_for_phone)
    await message.answer(
        loc['name_prompt'].format(name=name),
        reply_markup=phone_keyboard
    )

@dp.message(CustDevState.waiting_for_phone)
async def process_phone(message: types.Message, state: FSMContext):
    lang = get_user_language(message.from_user.id)
    loc = LOCALES.get(lang, LOCALES['ru'])

    if message.contact:
        phone = message.contact.phone_number
    else:
        phone = message.text.strip()

    data = await state.get_data()
    full_name = data.get("full_name", "Не указано")
    topic = data.get("topic", "Общая")
    messages = data.get("messages", [])
    user_id = message.from_user.id
    username = f"@{message.from_user.username}" if message.from_user.username else "Нет юзернейма"

    # Генерация резюме интервью через ИИ
    dialogue_text = "\n".join([f"{m['role']}: {m['content']}" for m in messages if m['role'] != 'system'])
    summary_prompt = f"{SYSTEM_SUMMARIZER_PROMPT.format(SUMMARIZER_INSTRUCTION=loc['summarizer_instruction'])}\n\nДИАЛОГ:\n{dialogue_text}"
    summary_result = await asyncio.to_thread(call_groq_chat, [{"role": "user", "content": summary_prompt}])

    # Сохранение в базу SQLite
    save_lead(user_id, username, full_name, phone, summary_result, lang)

    # Очистка резюме от ** и эмодзи для администратора
    clean_summary = re.sub(r'[*_`#~]', '', summary_result)

    # Отправка чистой карточки лида Администратору
    admin_id_clean = None
    if ADMIN_CHAT_ID:
        digits = re.findall(r'\d+', str(ADMIN_CHAT_ID))
        if digits:
            admin_id_clean = int(digits[0])

    if admin_id_clean:
        admin_card = (
            f"НОВЫЙ CUSTDEV-ЛИД!\n\n"
            f"Имя: {full_name}\n"
            f"Контакты: {phone}\n"
            f"Telegram: {username} (ID: {user_id})\n"
            f"Язык общения: {lang.upper()}\n"
            f"Тема: {topic}\n\n"
            f"РЕЗЮМЕ ИНТЕРВЬЮ:\n{clean_summary}"
        )
        try:
            await bot.send_message(chat_id=admin_id_clean, text=admin_card)
        except Exception as e:
            logging.error(f"❌ Не удалось отправить лид админу ({admin_id_clean}): {e}")

    # Создание кнопки-подарка с передачей текущего языка пользователя (gift1_kk / gift1_ru / gift1_en)
    gift_url = f"t.me/{BOT1_USERNAME}?start=gift1_{lang}"
    gift_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=loc['btn_claim_gift'], url=gift_url)]
    ])

    await message.answer(
        loc['thanks_final'],
        reply_markup=gift_keyboard,
        parse_mode="Markdown"
    )
    await state.clear()

@dp.message()
async def fallback_handler(message: types.Message, state: FSMContext):
    current_state = await state.get_state()
    if current_state is None:
        lang = get_user_language(message.from_user.id)
        loc = LOCALES.get(lang, LOCALES['ru'])
        await message.answer(
            f"{loc['session_reset']}\n\n{loc['welcome']}",
            reply_markup=get_topic_keyboard(lang)
        )

# ----------------------------------------------------------------------
# 8. ЗАПУСК
# ----------------------------------------------------------------------
async def main():
    logging.basicConfig(level=logging.INFO)
    init_db()
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        print("🚀 Бот №2 (CustDev-Интервьюер) запущен (Версия 2.6 - Deep Link Sync & Fixed Polling)!")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()

if __name__ == "__main__":
    threading.Thread(target=run_health_check_server, daemon=True).start()
    asyncio.run(main())
