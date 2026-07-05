"""
🔮 Бот «Море внутри» — Таро, Астрология, Нумерология
Запуск: python bot.py
Требования: pip install aiogram aiohttp python-dotenv anthropic
"""

import asyncio
import logging
from datetime import datetime
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import (
    Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton,
    LabeledPrice, PreCheckoutQuery, ReplyKeyboardMarkup, KeyboardButton,
    ReplyKeyboardRemove
)
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.enums import ParseMode
import os
from dotenv import load_dotenv

load_dotenv()

# ─────────────────────────────────────────────
# КОНФИГ — вставьте свои токены в .env файл
# ─────────────────────────────────────────────
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
ANTHROPIC_KEY = os.getenv("ANTHROPIC_KEY", "YOUR_ANTHROPIC_KEY")
SPECIALIST_ID = int(os.getenv("SPECIALIST_ID", "0"))  # ваш Telegram ID
YOOKASSA_TOKEN = os.getenv("YOOKASSA_TOKEN", "")       # токен ЮКассы

logging.basicConfig(level=logging.INFO)
router = Router()

# ─────────────────────────────────────────────
# СОСТОЯНИЯ FSM
# ─────────────────────────────────────────────
class OrderState(StatesGroup):
    choosing_service = State()
    entering_name = State()
    entering_birthdate = State()
    entering_birthtime = State()
    entering_birthplace = State()
    entering_question = State()
    confirming = State()

class TarotState(StatesGroup):
    entering_question = State()

class NumerologyState(StatesGroup):
    entering_name = State()
    entering_birthdate = State()

# ─────────────────────────────────────────────
# ПРАЙС-ЛИСТ
# ─────────────────────────────────────────────
SERVICES = {
    "one_question": {
        "name": "⚡ Один вопрос",
        "desc": "Чёткий ответ на один конкретный запрос\nАудио 5–7 мин + фото карт",
        "price": 150000,  # в копейках = 1500 ₽
        "label": "1 500 ₽"
    },
    "crossroads": {
        "name": "🔀 Развилка (Выбор пути)",
        "desc": "Анализ двух вариантов развития событий\nАудио 10 мин + схема",
        "price": 250000,
        "label": "2 500 ₽"
    },
    "pro_relations": {
        "name": "💑 PRO Отношения",
        "desc": "Мысли партнёра, перспективы союза на 6–12 месяцев\nАудио 15–20 мин",
        "price": 450000,
        "label": "4 500 ₽"
    },
    "money": {
        "name": "💸 Ресурс и Деньги",
        "desc": "Финансовый потенциал, что блокирует деньги\nАудио 15–20 мин",
        "price": 500000,
        "label": "5 000 ₽"
    },
    "year_vector": {
        "name": "🗓 Вектор года",
        "desc": "Разбор всех сфер жизни на 12 месяцев\nАудио-подкаст 30–40 мин + схема",
        "price": 900000,
        "label": "9 000 ₽"
    },
    "key_to_self": {
        "name": "🗝 Ключ к себе",
        "desc": "Психологический портрет: суперсила, теневые стороны, карма\nАудио-гайд",
        "price": 550000,
        "label": "5 500 ₽"
    },
    "natal_chart": {
        "name": "⭐ Натальная карта",
        "desc": "Построение натальной карты + базовая интерпретация",
        "price": 300000,
        "label": "3 000 ₽"
    },
    "solar": {
        "name": "☀️ Соляр (год рождения)",
        "desc": "Солярный прогноз на текущий год по всем сферам",
        "price": 400000,
        "label": "4 000 ₽"
    },
    "numerology": {
        "name": "🔢 Нумерологический разбор",
        "desc": "Число жизненного пути, имя, совместимость",
        "price": 200000,
        "label": "2 000 ₽"
    },
    "subscription": {
        "name": "💎 Абонемент «Личный Проводник»",
        "desc": "До 4 экспресс-раскладов в месяц, приоритетная связь",
        "price": 1200000,
        "label": "12 000 ₽"
    },
}

# ─────────────────────────────────────────────
# КЛАВИАТУРЫ
# ─────────────────────────────────────────────
def main_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🃏 Таро-расклад", callback_data="cat_tarot"),
         InlineKeyboardButton(text="⭐ Астрология", callback_data="cat_astro")],
        [InlineKeyboardButton(text="🔢 Нумерология", callback_data="cat_numerology"),
         InlineKeyboardButton(text="💎 Абонемент", callback_data="service_subscription")],
        [InlineKeyboardButton(text="🤖 Бесплатный мини-расклад", callback_data="free_tarot")],
        [InlineKeyboardButton(text="📞 Написать специалисту", callback_data="contact_specialist")],
        [InlineKeyboardButton(text="📋 Все услуги и цены", callback_data="all_services")],
    ])

def tarot_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚡ Один вопрос — 1 500 ₽", callback_data="service_one_question")],
        [InlineKeyboardButton(text="🔀 Развилка — 2 500 ₽", callback_data="service_crossroads")],
        [InlineKeyboardButton(text="💑 PRO Отношения — 4 500 ₽", callback_data="service_pro_relations")],
        [InlineKeyboardButton(text="💸 Ресурс и Деньги — 5 000 ₽", callback_data="service_money")],
        [InlineKeyboardButton(text="🗓 Вектор года — 9 000 ₽", callback_data="service_year_vector")],
        [InlineKeyboardButton(text="🗝 Ключ к себе — 5 500 ₽", callback_data="service_key_to_self")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

def astro_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⭐ Натальная карта — 3 000 ₽", callback_data="service_natal_chart")],
        [InlineKeyboardButton(text="☀️ Соляр — 4 000 ₽", callback_data="service_solar")],
        [InlineKeyboardButton(text="🗓 Вектор года — 9 000 ₽", callback_data="service_year_vector")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

def numerology_menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔢 Нумерологический разбор — 2 000 ₽", callback_data="service_numerology")],
        [InlineKeyboardButton(text="🗝 Ключ к себе — 5 500 ₽", callback_data="service_key_to_self")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

def pay_keyboard(service_key: str) -> InlineKeyboardMarkup:
    svc = SERVICES[service_key]
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💳 Оплатить {svc['label']}", callback_data=f"pay_{service_key}")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")],
    ])

def confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Подтвердить и оплатить", callback_data="confirm_pay")],
        [InlineKeyboardButton(text="✏️ Изменить данные", callback_data="back_main")],
    ])

# ─────────────────────────────────────────────
# СТАРТ
# ─────────────────────────────────────────────
@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🌊 *Добро пожаловать в «Море внутри»*\n\n"
        "Таро · Астрология · Нумерология\n\n"
        "Я помогу вам:\n"
        "• Заказать профессиональный расклад\n"
        "• Получить бесплатный мини-расклад от ИИ\n"
        "• Рассчитать натальную карту\n"
        "• Нумерологический анализ\n\n"
        "Выберите, что вас интересует 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=main_menu()
    )

# ─────────────────────────────────────────────
# НАВИГАЦИЯ ПО МЕНЮ
# ─────────────────────────────────────────────
@router.callback_query(F.data == "back_main")
async def back_to_main(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text(
        "🌊 *Главное меню*\n\nВыберите, что вас интересует 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=main_menu()
    )

@router.callback_query(F.data == "cat_tarot")
async def cat_tarot(callback: CallbackQuery):
    await callback.message.edit_text(
        "🃏 *Расклады на картах Таро*\n\n"
        "Все расклады отправляются в формате подробных аудиосообщений "
        "(которые остаются у вас навсегда) + эстетичные фото ваших карт.\n\n"
        "Выберите формат 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=tarot_menu()
    )

@router.callback_query(F.data == "cat_astro")
async def cat_astro(callback: CallbackQuery):
    await callback.message.edit_text(
        "⭐ *Астрология*\n\n"
        "Натальная карта, соляр и годовые прогнозы.\n"
        "Для расчёта понадобятся дата, время и место рождения.\n\n"
        "Выберите услугу 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=astro_menu()
    )

@router.callback_query(F.data == "cat_numerology")
async def cat_numerology(callback: CallbackQuery):
    await callback.message.edit_text(
        "🔢 *Нумерология*\n\n"
        "Анализ числа жизненного пути, имени, совместимости.\n\n"
        "Выберите услугу 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=numerology_menu()
    )

@router.callback_query(F.data == "all_services")
async def all_services(callback: CallbackQuery):
    text = "📋 *Все услуги и цены*\n\n"
    for key, svc in SERVICES.items():
        text += f"*{svc['name']}* — {svc['label']}\n_{svc['desc']}_\n\n"
    await callback.message.edit_text(
        text,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")]
        ])
    )

# ─────────────────────────────────────────────
# ВЫБОР УСЛУГИ → СБОР ДАННЫХ
# ─────────────────────────────────────────────
@router.callback_query(F.data.startswith("service_"))
async def choose_service(callback: CallbackQuery, state: FSMContext):
    service_key = callback.data.replace("service_", "")
    svc = SERVICES.get(service_key)
    if not svc:
        return

    await state.update_data(service_key=service_key)

    # Услуги, требующие данных рождения
    needs_birth = service_key in ["natal_chart", "solar", "year_vector", "key_to_self", "numerology"]

    await callback.message.edit_text(
        f"*{svc['name']}*\n\n{svc['desc']}\n\n💰 Стоимость: *{svc['label']}*\n\n"
        f"Для оформления заказа введите ваше *имя* 👇",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")]
        ])
    )
    await state.update_data(needs_birth=needs_birth)
    await state.set_state(OrderState.entering_name)

@router.message(OrderState.entering_name)
async def get_name(message: Message, state: FSMContext):
    await state.update_data(client_name=message.text)
    data = await state.get_data()
    needs_birth = data.get("needs_birth", False)

    if needs_birth:
        await message.answer(
            "📅 Введите *дату рождения* в формате ДД.ММ.ГГГГ\n"
            "Например: 15.03.1990",
            parse_mode=ParseMode.MARKDOWN
        )
        await state.set_state(OrderState.entering_birthdate)
    else:
        await message.answer(
            "❓ Опишите ваш *вопрос или ситуацию* подробнее:",
            parse_mode=ParseMode.MARKDOWN
        )
        await state.set_state(OrderState.entering_question)

@router.message(OrderState.entering_birthdate)
async def get_birthdate(message: Message, state: FSMContext):
    await state.update_data(birthdate=message.text)
    await message.answer(
        "🕐 Введите *время рождения* (если знаете)\n"
        "Например: 14:30\n\n"
        "Если не знаете — напишите *не знаю*",
        parse_mode=ParseMode.MARKDOWN
    )
    await state.set_state(OrderState.entering_birthtime)

@router.message(OrderState.entering_birthtime)
async def get_birthtime(message: Message, state: FSMContext):
    await state.update_data(birthtime=message.text)
    await message.answer(
        "📍 Введите *город рождения*\n"
        "Например: Москва или Уссурийск",
        parse_mode=ParseMode.MARKDOWN
    )
    await state.set_state(OrderState.entering_birthplace)

@router.message(OrderState.entering_birthplace)
async def get_birthplace(message: Message, state: FSMContext):
    await state.update_data(birthplace=message.text)
    await message.answer(
        "❓ Опишите ваш *вопрос или ситуацию* (можно кратко):\n\n"
        "Например: «Что ждёт меня в карьере в этом году?»",
        parse_mode=ParseMode.MARKDOWN
    )
    await state.set_state(OrderState.entering_question)

@router.message(OrderState.entering_question)
async def get_question(message: Message, state: FSMContext):
    await state.update_data(question=message.text)
    data = await state.get_data()
    svc = SERVICES[data["service_key"]]

    # Формируем сводку заказа
    summary = (
        f"✅ *Проверьте данные заказа:*\n\n"
        f"🔮 Услуга: *{svc['name']}*\n"
        f"💰 Стоимость: *{svc['label']}*\n"
        f"👤 Имя: *{data['client_name']}*\n"
    )
    if data.get("birthdate"):
        summary += f"📅 Дата рождения: *{data['birthdate']}*\n"
    if data.get("birthtime"):
        summary += f"🕐 Время: *{data['birthtime']}*\n"
    if data.get("birthplace"):
        summary += f"📍 Место: *{data['birthplace']}*\n"
    summary += f"❓ Вопрос: _{data['question']}_\n\n"
    summary += "Всё верно?"

    await message.answer(
        summary,
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=confirm_keyboard()
    )
    await state.set_state(OrderState.confirming)

# ─────────────────────────────────────────────
# ОПЛАТА
# ─────────────────────────────────────────────
@router.callback_query(F.data == "confirm_pay")
async def confirm_and_pay(callback: CallbackQuery, state: FSMContext, bot: Bot):
    data = await state.get_data()
    svc = SERVICES[data["service_key"]]

    if YOOKASSA_TOKEN:
        # Реальная оплата через ЮКассу
        await bot.send_invoice(
            chat_id=callback.from_user.id,
            title=svc["name"],
            description=svc["desc"],
            payload=f"order_{data['service_key']}_{callback.from_user.id}",
            provider_token=YOOKASSA_TOKEN,
            currency="RUB",
            prices=[LabeledPrice(label=svc["name"], amount=svc["price"])],
            start_parameter="payment",
            need_name=False,
            need_phone_number=False,
        )
        await callback.message.edit_text(
            "💳 Счёт выставлен! Оплатите удобным способом 👆",
            reply_markup=None
        )
    else:
        # Telegram Stars (тестовый режим)
        stars_amount = max(1, svc["price"] // 10000)
        await bot.send_invoice(
            chat_id=callback.from_user.id,
            title=svc["name"],
            description=svc["desc"],
            payload=f"order_{data['service_key']}_{callback.from_user.id}",
            provider_token="",
            currency="XTR",
            prices=[LabeledPrice(label=svc["name"], amount=stars_amount)],
        )

@router.pre_checkout_query()
async def pre_checkout(query: PreCheckoutQuery, bot: Bot):
    await bot.answer_pre_checkout_query(query.id, ok=True)

@router.message(F.successful_payment)
async def successful_payment(message: Message, state: FSMContext, bot: Bot):
    data = await state.get_data()
    svc = SERVICES.get(data.get("service_key", ""), {})

    # Уведомляем специалиста
    if SPECIALIST_ID:
        order_text = (
            f"🆕 *НОВЫЙ ЗАКАЗ!*\n\n"
            f"👤 Клиент: @{message.from_user.username or message.from_user.full_name}\n"
            f"📱 ID: {message.from_user.id}\n"
            f"🔮 Услуга: {svc.get('name', 'неизвестно')}\n"
            f"💰 Оплачено: {svc.get('label', '')}\n"
            f"👤 Имя: {data.get('client_name', '—')}\n"
            f"📅 Дата рождения: {data.get('birthdate', '—')}\n"
            f"🕐 Время: {data.get('birthtime', '—')}\n"
            f"📍 Место: {data.get('birthplace', '—')}\n"
            f"❓ Вопрос: {data.get('question', '—')}\n"
            f"📆 {datetime.now().strftime('%d.%m.%Y %H:%M')}"
        )
        await bot.send_message(SPECIALIST_ID, order_text, parse_mode=ParseMode.MARKDOWN)

    await message.answer(
        "✅ *Оплата прошла успешно!*\n\n"
        "🌊 Ваш заказ принят. Специалист свяжется с вами в течение 24–48 часов.\n\n"
        "Если у вас есть вопросы — напишите нам напрямую.",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")]
        ])
    )
    await state.clear()

# ─────────────────────────────────────────────
# БЕСПЛАТНЫЙ МИНИ-РАСКЛАД (ИИ)
# ─────────────────────────────────────────────
@router.callback_query(F.data == "free_tarot")
async def free_tarot_start(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "🤖 *Бесплатный мини-расклад от ИИ*\n\n"
        "Задайте один вопрос, и ИИ даст краткую интерпретацию карты.\n\n"
        "⚠️ Это демо-версия. Для полноценного разбора от специалиста — выберите платную услугу.\n\n"
        "✍️ Напишите ваш вопрос:",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back_main")]
        ])
    )
    await state.set_state(TarotState.entering_question)

@router.message(TarotState.entering_question)
async def free_tarot_answer(message: Message, state: FSMContext, bot: Bot):
    await message.answer("🔮 Тяну карту для вас...")

    # Список карт Таро для случайного выбора
    import random
    cards = [
        "Шут", "Маг", "Верховная Жрица", "Императрица", "Император",
        "Иерофант", "Влюблённые", "Колесница", "Сила", "Отшельник",
        "Колесо Фортуны", "Справедливость", "Повешенный", "Смерть",
        "Умеренность", "Дьявол", "Башня", "Звезда", "Луна", "Солнце",
        "Суд", "Мир"
    ]
    card = random.choice(cards)
    is_reversed = random.random() > 0.7

    card_str = f"{card}{'  (перевёрнутая)' if is_reversed else ''}"

    # ИИ-интерпретация через Anthropic API
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=ANTHROPIC_KEY)
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=400,
            messages=[{
                "role": "user",
                "content": (
                    f"Ты опытный таролог. Вопрос клиента: «{message.text}»\n"
                    f"Выпала карта: {card_str}\n\n"
                    f"Дай краткую (3-4 предложения) интерпретацию этой карты применительно к вопросу. "
                    f"Пиши тепло, образно, на русском языке. "
                    f"В конце добавь одну короткую рекомендацию."
                )
            }]
        )
        interpretation = response.content[0].text
    except Exception:
        interpretation = (
            f"Карта {card_str} говорит о важном периоде трансформации в вашей жизни. "
            "Обратите внимание на своё внутреннее состояние — ответ уже есть внутри вас. "
            "Для глубокого разбора рекомендую полноценный расклад со специалистом."
        )

    await message.answer(
        f"🃏 *Ваша карта: {card_str}*\n\n"
        f"{interpretation}\n\n"
        f"━━━━━━━━━━━━━━━━\n"
        f"💫 _Это краткий ИИ-разбор. Для полного анализа с аудио и фото карт — "
        f"закажите расклад у специалиста._",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔮 Заказать полный расклад", callback_data="cat_tarot")],
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")]
        ])
    )
    await state.clear()

# ─────────────────────────────────────────────
# СВЯЗЬ СО СПЕЦИАЛИСТОМ
# ─────────────────────────────────────────────
@router.callback_query(F.data == "contact_specialist")
async def contact_specialist(callback: CallbackQuery, bot: Bot):
    user = callback.from_user
    if SPECIALIST_ID:
        await bot.send_message(
            SPECIALIST_ID,
            f"📞 *Клиент хочет связаться!*\n\n"
            f"👤 {user.full_name}\n"
            f"📱 @{user.username or '—'}\n"
            f"🆔 ID: {user.id}",
            parse_mode=ParseMode.MARKDOWN
        )
    await callback.message.edit_text(
        "📞 *Специалист уже получил уведомление!*\n\n"
        "Мы напишем вам в ближайшее время.\n\n"
        "Обычно отвечаем в течение нескольких часов в рабочее время (10:00–23:00).",
        parse_mode=ParseMode.MARKDOWN,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="◀️ Главное меню", callback_data="back_main")]
        ])
    )

# ─────────────────────────────────────────────
# ЗАПУСК
# ─────────────────────────────────────────────
async def main():
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    print("🔮 Бот «Море внутри» запущен!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
