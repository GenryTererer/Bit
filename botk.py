import asyncio
import html
import json
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    ReplyKeyboardMarkup,
    KeyboardButton,
    WebAppInfo,
)

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "8765428711:AAEsg5JjnBMxktvewfbh88Km9dALBTI_iro"
ADMIN_ID = 1287421059
GIRL_ID = 939083008  # <--- ВЕРНИ СЮДА 939083008, КОГДА БУДЕШЬ ОТПРАВЛЯТЬ ЕЙ 6339714345
ACCESS_CODE = "2304"
DELIVERY_DATE = datetime(2026, 12, 22)

# Вставь сюда свои HTTPS-ссылки на 3 HTML-игры (например, с GitHub Pages / Vercel / Netlify)
GAME1_URL = "https://resplendent-cranachan-e2451e.netlify.app"
GAME2_URL = "https://gleaming-daifuku-b0cf57.netlify.app"
GAME3_URL = "https://adorable-tanuki-16dc31.netlify.app"

# Промокоды из 3 игр и награды, которые бот выдаёт при их вводе в чат
PROMO_REWARDS = {
    "CUPID-2304-LOVE": {
        "title": "🍫 Бесплатная шоколадка",
        "desc": "Действителен на 1 любую шоколадку от отправителя ❤️",
    },
    "CUPID-ORDER-22": {
        "title": "☕️ Напиток или десерт на выбор",
        "desc": "Действителен на любимый напиток или вкусняшку при встрече ❤️",
    },
    "CUPID-ROUTE-22": {
        "title": "👑 VIP-купон «Главный получатель»",
        "desc": "Право на 1 внеочередное желание ❤️",
    },
}

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
waiting_for_code = {}
waiting_for_edit = {}
waiting_for_color = {}  # Отслеживание ответа на вопрос про цвет упаковки
quiz_progress = {}
claimed_promos = {}  # {user_id: set(activated_codes)}

status_data = {
    "status": " 💌Прошла сортировку, ожидается к отправке⏰",
}


# ================= ВСПОМОГАТЕЛЬНАЯ ФУНКЦИЯ УВЕДОМЛЕНИЯ АДМИНА =================
async def notify_admin(message: types.Message, tag: str = "Сообщение от пользователя"):
    if message.from_user.id == ADMIN_ID:
        return
    user = message.from_user
    username = f"@{user.username}" if user.username else "без username"
    safe_text = html.escape(message.text or "[нетекстовое сообщение]")
    try:
        await bot.send_message(
            chat_id=ADMIN_ID,
            text=(
                f"📩 <b>{tag}</b>\n"
                f"От: {html.escape(user.full_name)} ({username}, ID: <code>{user.id}</code>)\n"
                f"Текст: {safe_text}"
            ),
            parse_mode="HTML",
        )
    except Exception as e:
        print(f"Не удалось отправить уведомление админу: {e}")


# ================= КЛАВИАТУРЫ =================
def bottom_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="💌 Проверить статус")],
            [KeyboardButton(text="⏰ Когда доставят?")],
            [KeyboardButton(text="🎁 Что за подарок?")],
        ],
        resize_keyboard=True,
        input_field_placeholder="Выберите действие...",
    )


def admin_keyboard():
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить статус", callback_data="edit_status")]
        ]
    )


# ================= СТАРТ =================
@dp.message(Command("start"))
async def start(message: types.Message):
    await notify_admin(message, tag="Нажала /start")
    await message.answer(
        "💘 <b>Здравствуйте!</b>\n\n"
        "Это служба доставки «Купидон» — Посылки, с любовью.\n\n"
        "Мы специализируемся на особенных посылках — тех, которые хочется ждать.\n"
        "В нашем сервисе можно заказать посылку любимому человеку и сделать это с любовью.\n"
        "Мы служба доставки с отсроченным временем получения 😉\n\n"
        "Ваша новая посылка зарегистрирована.\n"
        "📅 <b>Ожидаемая доставка:</b> до 22 декабря.\n"
        "💌 <b>Отправитель:</b> ❤️ (Некий Т)\n"
        "🔢 <b>Трек-номер:</b> CUPID-3202\n\n"
        "🔒 <b>Для доступа подтвердите личность.</b>\n"
        "Код доступа — важная дата. <i>Подсказка: с неё всё началось ❤️</i>\n"
        "Введите код в формате ДДММ:",
        parse_mode="HTML",
    )
    waiting_for_code[message.from_user.id] = True


# ================= ДАННЫЕ ИЗ MINI APPS (ИГР) =================
@dp.message(F.web_app_data)
async def handle_web_app_data(message: types.Message):
    user = message.from_user
    raw_data = message.web_app_data.data
    try:
        payload = json.loads(raw_data)
    except Exception:
        payload = {"raw": raw_data}

    promo = payload.get("promo") or payload.get("promoCode") or "—"
    score = payload.get("score", "—")
    game_name = payload.get("game", "Мини-игра Купидона")

    if user.id != ADMIN_ID:
        username = f"@{user.username}" if user.username else "без username"
        try:
            await bot.send_message(
                chat_id=ADMIN_ID,
                text=(
                    f"🎮 <b>Результат из мини-игры!</b>\n"
                    f"От: {html.escape(user.full_name)} ({username}, ID: <code>{user.id}</code>)\n"
                    f"Игра: {html.escape(str(game_name))}\n"
                    f"Счёт/итог: <b>{html.escape(str(score))}</b>\n"
                    f"Промокод: <code>{html.escape(str(promo))}</code>"
                ),
                parse_mode="HTML",
            )
        except Exception as e:
            print(f"Ошибка уведомления по web_app_data: {e}")

    await message.answer(
        "🎉 <b>Результат игры получен!</b>\n\n"
        f"Если ты открыла промокод (<code>{html.escape(str(promo))}</code>), просто отправь его мне сообщением в этот чат — и я выдам твой купон ❤️",
        parse_mode="HTML",
    )


# ================= ОБРАБОТКА НИЖНИХ КНОПОК =================
@dp.message(F.text.startswith(("💌", "⏰", "🎁")))
async def handle_bottom_buttons(message: types.Message):
    await notify_admin(message, tag="Нажала кнопку меню")
    if waiting_for_code.get(message.from_user.id):
        await message.answer("Сначала введите код доступа (ДДММ):")
        return

    if message.text.startswith("💌"):
        text = status_data["status"]
    elif message.text.startswith("⏰"):
        days_left = (DELIVERY_DATE - datetime.now()).days
        if days_left > 0:
            text = f"⏰ <b>Доставка:</b> 💌Прошла сортировку, ожидается к отправке⏰\nОсталось дней: <b>{days_left}</b> ❤️"
        else:
            text = "⏰ <b>Доставка:</b> сегодня! Ожидайте 🚚"
    elif message.text.startswith("🎁"):
        text = (
            "🎁 <b>Что за подарок?</b>\n\n"
            "Пока это секрет! 🤫\n"
            "Но отправитель очень старался, чтобы этот день стал особенным.\n\n"
            "Ожидайте до <b>22 декабря</b> ❤️"
        )

    await message.answer(text, parse_mode="HTML")


# ================= АДМИНКА (СОХРАНЕНИЕ ИЗМЕНЕНИЙ) =================
# Срабатывает ТОЛЬКО если пишет админ и он в режиме редактирования
@dp.message(F.text & ~F.text.startswith("/") & (F.from_user.id == ADMIN_ID))
async def save_edit(message: types.Message):
    field = waiting_for_edit.get(message.from_user.id)
    if field:
        status_data[field] = message.text
        waiting_for_edit[message.from_user.id] = None
        await message.answer(f"✅ <b>Обновлено:</b> {field} → {message.text}", parse_mode="HTML")


# ================= ОБЩИЙ ОБРАБОТЧИК ТЕКСТА (КОД + УПАКОВКА + ПРОМОКОДЫ + ВИКТОРИНА) =================
@dp.message(F.text & ~F.text.startswith("/"))
async def handle_text_input(message: types.Message):
    user_id = message.from_user.id

    # 1. ПРОВЕРКА КОДА ДОСТУПА
    if waiting_for_code.get(user_id):
        await notify_admin(message, tag="Ввод кода доступа")
        if message.text.strip() == ACCESS_CODE:
            waiting_for_code[user_id] = False
            await message.answer(
                "✅ <b>Личность подтверждена!</b>\n\n"
                "📦 <b>Посылка CUPID-320252</b>\n"
                "Рады Вас видеть, Яна.\n\n"
                "Проверяйте статус — мы будем обновлять его по мере продвижения 👇",
                reply_markup=bottom_keyboard(),
                parse_mode="HTML",
            )
        else:
            await message.answer("❌ Неверный код. Попробуйте ещё раз.")
        return

    # 2. ПРОВЕРКА ОТВЕТА ПРО ЦВЕТ УПАКОВКИ
    if waiting_for_color.get(user_id):
        waiting_for_color[user_id] = False
        await notify_admin(message, tag="🎨 Выбор цвета упаковки")
        await message.answer("Принято❤️")
        return

    # 3. ПРОВЕРКА ПРОМОКОДОВ ИЗ МИНИ-ИГР
    clean_code = message.text.strip().upper()
    if clean_code in PROMO_REWARDS:
        user_claimed = claimed_promos.setdefault(user_id, set())
        reward = PROMO_REWARDS[clean_code]
        if clean_code in user_claimed:
            await message.answer(
                "🎟 <b>Этот купон уже активирован!</b>\n\n"
                f"Код: <code>{clean_code}</code>\n"
                f"Бонус: <b>{reward['title']}</b>\n"
                "Он уже закреплён за тобой ❤️",
                parse_mode="HTML",
            )
        else:
            user_claimed.add(clean_code)
            await notify_admin(message, tag=f"🎟 Активирован промокод {clean_code} ({reward['title']})")
            await message.answer(
                "🎉 <b>Промокод принят!</b>\n\n"
                "╔══════════════════════╗\n"
                "   🎟 <b>КУПОН КУПИДОНА</b>\n"
                f"   <b>{reward['title']}</b>\n"
                f"   🔑 Код: <code>{clean_code}</code>\n"
                "   📅 Срок: до посылки (22.12)\n"
                "╚══════════════════════╝\n\n"
                f"<i>{reward['desc']}\nПокажи или напиши отправителю ❤️</i>",
                parse_mode="HTML",
            )
        return

    # 4. ПРОВЕРКА ОТВЕТОВ ВИКТОРИНЫ
    if user_id in quiz_progress and quiz_progress[user_id] > 0:
        await notify_admin(message, tag=f"Ответ на викторину (Вопрос {quiz_progress[user_id]})")
        answer = message.text.lower().replace("-", " ").replace("ё", "е").strip()

        if quiz_progress[user_id] == 1:
            if "крестный" in answer or "отец" in answer:
                quiz_progress[user_id] = 2
                await message.answer(
                    "✅ Верно! Это «Крестный отец».\n\n"
                    "❓ <b>Вопрос 2:</b> Какая любимая книга отправителя?\n\n"
                    "<i>Напиши свой ответ в чат.</i>",
                    parse_mode="HTML",
                )
            else:
                await message.answer("❌ Не совсем. Попробуй еще раз (подсказка: это классика про мафию).")

        elif quiz_progress[user_id] == 2:
            if "монте" in answer and "кристо" in answer:
                quiz_progress[user_id] = 3
                await message.answer(
                    "✅ Верно! Это «Граф Монте-Кристо».\n\n"
                    "❓ <b>Вопрос 3:</b> Какой любимый напиток отправителя?\n\n"
                    "<i>Напиши свой ответ в чат.</i>",
                    parse_mode="HTML",
                )
            else:
                await message.answer("❌ Не совсем. Попробуй еще раз (подсказка: это приключенческий роман).")

        elif quiz_progress[user_id] == 3:
            if "липтон" in answer:
                quiz_progress[user_id] = 0
                await message.answer(
                    "🎉 <b>Абсолютно верно! Ты справилась!</b>\n\n"
                    "Ты знаешь отправителя очень хорошо. А теперь...\n"
                    "Настоящий подарок ждет тебя 22 декабря. И это...\n\n"
                    "🎁 <b>Твой подарок:</b>\n"
                    "<blockquote>📖 Фанфик\n"
                    "<b>«Ошибка по фрейду / Перелом»</b></blockquote>\n"
                    "✨ <i>Отправитель очень старался, чтобы этот день стал особенным ❤️</i>",
                    parse_mode="HTML",
                )
            else:
                await message.answer("❌ Не совсем. Попробуй еще раз (подсказка: это чай в желтой упаковке).")
        return

    # 5. ЕСЛИ ЭТО ПРОСТО ПРОИЗВОЛЬНОЕ СООБЩЕНИЕ В ЧАТ
    await notify_admin(message, tag="Сообщение от пользователя")


# ================= ПЕРЕСЫЛКА МЕДИА/СТИКЕРОВ/ГОЛОСОВЫХ АДМИНУ =================
@dp.message(~F.text & ~F.web_app_data & (F.from_user.id != ADMIN_ID))
async def forward_media_to_admin(message: types.Message):
    try:
        await message.forward(chat_id=ADMIN_ID)
    except Exception as e:
        print(f"Ошибка пересылки медиа: {e}")


# ================= АДМИНКА (ПАНЕЛЬ) =================
@dp.message(Command("admin"))
async def admin_panel(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    await message.answer(
        "🛠 <b>Админ-панель «Купидон»</b>\nВыберите, что изменить:",
        reply_markup=admin_keyboard(),
        parse_mode="HTML",
    )


@dp.callback_query(F.data.startswith("edit_"))
async def edit_field(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    field = callback.data.replace("edit_", "")
    await callback.message.answer(f"Введите новое значение для <b>{field}</b>:", parse_mode="HTML")
    waiting_for_edit[callback.from_user.id] = field
    await callback.answer()


# ================= ОТПРАВКА МИНИ-ИГР (1, 2, 3) =================
@dp.message(Command("send_game1"))
async def send_game1(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="💘 Играть: Сортировка посылок", web_app=WebAppInfo(url=GAME1_URL))]
        ]
    )
    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "🎮 <b>Мини-игра от службы доставки «Купидон»!</b>\n\n"
                "На складе начинается предпраздничная суета! Помоги поймать все любовные посылки и золотые билеты.\n\n"
                "🏆 <i>В конце тебя ждёт секретный промокод на сладкий бонус в реальной жизни!</i>"
            ),
            reply_markup=kb,
            parse_mode="HTML",
        )
        await message.answer("✅ Игра №1 (Сортировка посылок) отправлена!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


@dp.message(Command("send_game2"))
async def send_game2(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📦 Играть: Сборка по заказу", web_app=WebAppInfo(url=GAME2_URL))]
        ]
    )
    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "📦 <b>Новая смена в отделе упаковки «Купидона»!</b>\n\n"
                "Собирай посылки строго по бланку заказа на скорость и внимательность.\n\n"
                "🎁 <i>За успешную смену откроется новый промокод на бонус!</i>"
            ),
            reply_markup=kb,
            parse_mode="HTML",
        )
        await message.answer("✅ Игра №2 (Сборка по заказу) отправлена!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


@dp.message(Command("send_game3"))
async def send_game3(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🗺 Играть: Маршрут Купидона", web_app=WebAppInfo(url=GAME3_URL))]
        ]
    )
    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "🗺 <b>Финальная миссия «Купидона»!</b>\n\n"
                "Проложи маршрут от склада доставки прямо до получателя и собери все сердечки по пути.\n\n"
                "👑 <i>В финале ждёт финальный промокод, перед будущим ивентом!</i>"
            ),
            reply_markup=kb,
            parse_mode="HTML",
        )
        await message.answer("✅ Игра №3 (Маршрут Купидона) отправлена!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ОТПРАВКА ВОПРОСА ПРО ЦВЕТ УПАКОВКИ =================
@dp.message(Command("send_color"))
async def send_color_question(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "🎀 <b>Уточнение по оформлению посылки перед отправкой</b>\n\n"
                "Какого цвета упаковку вы хотите? Есть ли особые пожелания? Напиши ответ в чат 👇"
            ),
            parse_mode="HTML",
        )
        waiting_for_color[GIRL_ID] = True
        await message.answer("✅ Вопрос про цвет упаковки отправлен! Жду её ответ.")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ОТПРАВКА СООБЩЕНИЙ ДЕВУШКЕ =================
@dp.message(Command("send"))
async def send_to_girl(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    text_to_send = message.text.replace("/send", "", 1).strip()
    if not text_to_send:
        await message.answer("Напиши так: /send Текст сообщения")
        return
    try:
        await bot.send_message(chat_id=GIRL_ID, text=text_to_send, parse_mode="HTML")
        await message.answer("✅ Сообщение отправлено!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ОТПРАВКА ПРИВЕТСТВИЯ =================
@dp.message(Command("send_intro"))
async def send_intro(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "💘 <b>Здравствуйте!</b>\n\n"
                "Это служба доставки «Купидон» — Посылки, с любовью.\n\n"
                "Мы специализируемся на особенных посылках — тех, которые хочется ждать.\n"
                "В нашем сервисе можно заказать посылку любимому человеку и сделать это с любовью.\n"
                "Мы служба доставки с отсроченным временем получения 😉\n\n"
                "Ваша новая посылка зарегистрирована.\n"
                "📅 <b>Ожидаемая доставка:</b> до 22 декабря.\n"
                "💌 <b>Отправитель:</b> ❤️ (Некий Т)\n"
                "🔢 <b>Трек-номер:</b> CUPID-001\n\n"
                "🔒 <b>Для доступа подтвердите личность.</b>\n"
                "Код доступа — важная дата. <i>Подсказка: с неё всё началось ❤️</i>\n"
                "Введите код в формате ДДММ:"
            ),
            parse_mode="HTML",
        )
        await message.answer("✅ Приветствие отправлено!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ОЧИСТКА ЧАТА =================
@dp.message(Command("clear_chat"))
async def clear_chat(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    await message.answer("⏳ Начинаю очистку последних сообщений...")

    try:
        temp_msg = await bot.send_message(chat_id=GIRL_ID, text="Очистка...")
        last_id = temp_msg.message_id

        deleted_count = 0
        for i in range(last_id, last_id - 100, -1):
            try:
                await bot.delete_message(chat_id=GIRL_ID, message_id=i)
                deleted_count += 1
            except:
                pass

        await message.answer(f"✅ Очистка завершена. Удалено сообщений: {deleted_count}")
    except Exception as e:
        await message.answer(f"❌ Ошибка при очистке: {e}")


# ================= ОТПРАВКА ПРИВЕТСТВИЯ С КНОПКОЙ =================
@dp.message(Command("send_start_btn"))
async def send_start_btn(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    start_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="📦 Отследить посылку", callback_data="fake_start")]]
    )

    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "💌 <b>Служба доставки «Купидон»</b>\n\n"
                "Здравствуйте, Яна!\n\n"
                "На ваше имя зарегистрирована особая посылка. Отправитель пожелал остаться неизвестным, но он очень старался, чтобы этот день стал особенным. ❤️\n\n"
                "Чтобы подтвердить получение и узнать детали, нажмите на кнопку ниже."
            ),
            reply_markup=start_kb,
            parse_mode="HTML",
        )
        await message.answer("✅ Уведомление с кнопкой отправлено!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ОБРАБОТКА КНОПКИ "ОТСЛЕДИТЬ ПОСЫЛКУ" =================
@dp.callback_query(F.data == "fake_start")
async def fake_start_handler(callback: types.CallbackQuery):
    await callback.message.answer(
        "💘 <b>Здравствуйте!</b>\n\n"
        "Это служба доставки «Купидон» — Посылки, с любовью.\n\n"
        "Мы специализируемся на особенных посылках — тех, которые хочется ждать.\n"
        "В нашем сервисе можно заказать посылку любимому человеку и сделать это с любовью.\n"
        "Мы служба доставки с отсроченным временем получения 😉\n\n"
        "Ваша новая посылка зарегистрирована.\n"
        "📅 <b>Ожидаемая доставка:</b> до 22 декабря.\n"
        "💌 <b>Отправитель:</b> ❤️ (Некий Т)\n"
        "🔢 <b>Трек-номер:</b> CUPID-3202\n\n"
        "🔒 <b>Для доступа подтвердите личность.</b>\n"
        "Код доступа — важная дата. <i>Подсказка: с неё всё началось ❤️</i>\n"
        "Введите код в формате ДДММ:",
        parse_mode="HTML",
    )
    waiting_for_code[callback.from_user.id] = True
    await callback.answer()


# ================= ОТПРАВКА СООБЩЕНИЯ С КНОПКОЙ ДЛЯ ВИКТОРИНЫ =================
@dp.message(Command("send_quiz_btn"))
async def send_quiz_btn(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    quiz_start_kb = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="🎁 Начать викторину", callback_data="start_quiz")]]
    )

    try:
        await bot.send_message(
            chat_id=GIRL_ID,
            text=(
                "💌 <b>Секретное уведомление от «Купидона»</b>\n\n"
                "Яна, привет!\n\n"
                "Помнишь про особую посылку? Ты можешь узнать, что внутри, прямо сейчас!\n"
                "Но для этого нужно ответить на 3 вопроса про отправителя. Готова? 😉"
            ),
            reply_markup=quiz_start_kb,
            parse_mode="HTML",
        )
        await message.answer("✅ Сообщение с кнопкой викторины отправлено!")
    except Exception as e:
        await message.answer(f"❌ Ошибка: {e}")


# ================= ЗАПУСК ВИКТОРИНЫ =================
@dp.callback_query(F.data == "start_quiz")
async def start_quiz_handler(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    quiz_progress[user_id] = 1

    await callback.message.answer(
        "❓ <b>Вопрос 1:</b> Какой любимый фильм у отправителя?\n\n"
        "<i>Напиши свой ответ в чат.</i>",
        parse_mode="HTML",
    )
    await callback.answer()


# ================= ЗАПУСК =================
async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())