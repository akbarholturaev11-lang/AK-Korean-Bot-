from datetime import datetime, timezone, timedelta

from aiogram import Router
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from app.services.onboarding_service import OnboardingService
from app.bot.utils.i18n import t
from app.bot.keyboards.onboarding import language_keyboard, level_keyboard
from app.bot.keyboards.main_menu import main_menu_keyboard
from app.bot.fsm.onboarding import OnboardingStates


router = Router()


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    state: FSMContext,
    session,
    command: CommandObject,
):
    service = OnboardingService(session)
    first_name = message.from_user.first_name if message.from_user and message.from_user.first_name else "Friend"

    referral_code = command.args if command and command.args else None

    user, created = await service.get_or_create_user(
        telegram_id=message.from_user.id,
        full_name=message.from_user.full_name if message.from_user else None,
        username=message.from_user.username if message.from_user else None,
        referral_code=referral_code,
    )

    await state.clear()

    if not created and user.language and user.level:
        user.learning_mode = "qa"
        user.voice_mode = "none"
        await session.commit()
        await message.answer(
            f"{t('welcome_back', user.language, name=first_name)}\n\n{t('send_first_message', user.language)}",
            reply_markup=main_menu_keyboard(user.language),
        )
        return

    onboarding_msg = await message.answer(
        f"{t('welcome', user.language, name=first_name)}\n\n{t('choose_language', user.language)}",
        reply_markup=language_keyboard(),
    )

    await state.update_data(
        onboarding_message_id=onboarding_msg.message_id,
        first_name=first_name,
    )
    await state.set_state(OnboardingStates.choosing_language)


@router.callback_query(OnboardingStates.choosing_language)
async def process_language(callback: CallbackQuery, state: FSMContext, session):
    lang = callback.data.split(":")[1]

    service = OnboardingService(session)

    user, _ = await service.get_or_create_user(
        telegram_id=callback.from_user.id,
        full_name=callback.from_user.full_name if callback.from_user else None,
        username=callback.from_user.username if callback.from_user else None,
    )
    user.language = lang
    await session.commit()

    await callback.answer()

    data = await state.get_data()
    onboarding_message_id = data.get("onboarding_message_id")
    first_name = data.get("first_name", "Friend")

    try:
        if onboarding_message_id:
            await callback.bot.edit_message_text(
                chat_id=callback.message.chat.id,
                message_id=onboarding_message_id,
                text=f"{t('welcome', lang, name=first_name)}\n\n{t('choose_level', lang)}",
                reply_markup=level_keyboard(lang),
            )
    except Exception:
        pass

    await state.update_data(lang=lang)
    await state.set_state(OnboardingStates.choosing_level)


def _get_demo_lesson(level: str, lang: str) -> tuple:
    """Returns (display_text, ai_context) tuple."""

    challenges = {
        "beginner": {
            "tj": (
                "🎮 <b>Омода-ед? Бозӣ мекунем!</b>\n\n"
                "Ман ба шумо 3 калимаи кореягӣ медиҳам:\n\n"
                "✨ <b>안녕하세요</b> · <b>감사합니다</b> · <b>안녕히 가세요</b>\n\n"
                "Аз ин калимаҳо як ҷумла ё диалоги кӯтоҳ созед — хато ҳам бошад, бот тасҳеҳ мекунад 😄",
                "The user just started learning Korean (beginner level). "
                "You gave them a challenge: make a short sentence or dialogue using 안녕하세요, 감사합니다, 안녕히 가세요. "
                "Their next message is their attempt. Encourage them, correct gently, explain the Korean words."
            ),
            "uz": (
                "🎮 <b>Tayyor bo'ldingizmi? O'yin boshlanadi!</b>\n\n"
                "Sizga 3 ta koreyscha so'z beraman:\n\n"
                "✨ <b>안녕하세요</b> · <b>감사합니다</b> · <b>안녕히 가세요</b>\n\n"
                "Shulardan bitta gap yoki kichik dialog tuzing — xato bo'lsa ham, bot tuzatadi 😄",
                "The user just started learning Korean (beginner level). "
                "You gave them a challenge: make a short sentence or dialogue using 안녕하세요, 감사합니다, 안녕히 가세요. "
                "Their next message is their attempt. Encourage them, correct gently, explain the Korean words."
            ),
            "ru": (
                "🎮 <b>Готовы? Начинаем игру!</b>\n\n"
                "Даю вам 3 корейские фразы:\n\n"
                "✨ <b>안녕하세요</b> · <b>감사합니다</b> · <b>안녕히 가세요</b>\n\n"
                "Составьте короткое предложение или диалог — ошибки не страшны, бот поправит 😄",
                "The user just started learning Korean (beginner level). "
                "You gave them a challenge: make a short sentence or dialogue using 안녕하세요, 감사합니다, 안녕히 가세요. "
                "Their next message is their attempt. Encourage them, correct gently, explain the Korean words."
            ),
        },
        "hsk1": {
            "tj": (
                "🎯 <b>TOPIK I — Мушкил нест!</b>\n\n"
                "Ин 3 рақамро истифода баред:\n\n"
                "🔢 <b>하나</b> · <b>둘</b> · <b>셋</b>\n\n"
                "Бо онҳо як ҷумла созед — масалан шумораи китоб ё дӯст 🕵️",
                "The user is TOPIK I beginner level. You gave them a challenge: "
                "make a Korean sentence using 하나(one), 둘(two), 셋(three). "
                "Their next message is their attempt. Correct and encourage."
            ),
            "uz": (
                "🎯 <b>TOPIK I — Qiyin emas!</b>\n\n"
                "Bu 3 ta sonni ishlating:\n\n"
                "🔢 <b>하나</b> · <b>둘</b> · <b>셋</b>\n\n"
                "Sonlar bilan gap tuzing — masalan kitob yoki do'stlar soni 🕵️",
                "The user is TOPIK I beginner level. You gave them a challenge: "
                "make a Korean sentence using 하나(one), 둘(two), 셋(three). "
                "Their next message is their attempt. Correct and encourage."
            ),
            "ru": (
                "🎯 <b>TOPIK I — Это несложно!</b>\n\n"
                "Используйте эти 3 числа:\n\n"
                "🔢 <b>하나</b> · <b>둘</b> · <b>셋</b>\n\n"
                "Составьте предложение с числами — например про книги или друзей 🕵️",
                "The user is TOPIK I beginner level. You gave them a challenge: "
                "make a Korean sentence using 하나(one), 둘(two), 셋(three). "
                "Their next message is their attempt. Correct and encourage."
            ),
        },
        "hsk2": {
            "tj": (
                "🕵️ <b>TOPIK I — Ибораи машҳур!</b>\n\n"
                "Ин калимаҳоро якҷо кунед:\n\n"
                "🇰🇷 <b>만나다 · 반갑다 · -어요</b>\n\n"
                "Як ҷумла созед — ибораи шиносоӣ ҳосил мешавад 😏",
                "The user is TOPIK I elementary level. You gave them a challenge: "
                "combine 만나다(meet), 반갑다(glad), -어요(politeness ending) into a sentence. "
                "The target phrase is 만나서 반가워요. Their next message is their attempt. "
                "Reveal the phrase if they get close, explain it warmly."
            ),
            "uz": (
                "🕵️ <b>TOPIK I — Mashhur ibora!</b>\n\n"
                "Bu so'zlardan gap tuzing:\n\n"
                "🇰🇷 <b>만나다 · 반갑다 · -어요</b>\n\n"
                "Natijada tanishuvdagi mashhur ibora chiqadi 😏",
                "The user is TOPIK I elementary level. You gave them a challenge: "
                "combine 만나다(meet), 반갑다(glad), -어요(politeness ending) into a sentence. "
                "The target phrase is 만나서 반가워요. Their next message is their attempt. "
                "Reveal the phrase if they get close, explain it warmly."
            ),
            "ru": (
                "🕵️ <b>TOPIK I — Известная фраза!</b>\n\n"
                "Соберите предложение из этих частей:\n\n"
                "🇰🇷 <b>만나다 · 반갑다 · -어요</b>\n\n"
                "Получится фраза для знакомства 😏",
                "The user is TOPIK I elementary level. You gave them a challenge: "
                "combine 만나다(meet), 반갑다(glad), -어요(politeness ending) into a sentence. "
                "The target phrase is 만나서 반가워요. Their next message is their attempt. "
                "Reveal the phrase if they get close, explain it warmly."
            ),
        },
        "hsk3": {
            "tj": (
                "🔥 <b>TOPIK II — Имтиҳони зудӣ!</b>\n\n"
                "Ин ҷумларо тарҷума кунед:\n\n"
                "🇰🇷 <b>오늘 기분이 어때요?</b>\n\n"
                "Ҷавобро ба кореягӣ нависед — бе луғат 😤",
                "The user is TOPIK II lower-intermediate level. You gave them a challenge: "
                "translate 오늘 기분이 어때요? (How are you feeling today?) and answer in Korean without a dictionary. "
                "Their next message is their attempt. Evaluate their Korean, correct errors, praise effort."
            ),
            "uz": (
                "🔥 <b>TOPIK II — Tezkor imtihon!</b>\n\n"
                "Bu jumlani tarjima qiling:\n\n"
                "🇰🇷 <b>오늘 기분이 어때요?</b>\n\n"
                "Javobni koreyscha yozing — lug'atsiz 😤",
                "The user is TOPIK II lower-intermediate level. You gave them a challenge: "
                "translate 오늘 기분이 어때요? (How are you feeling today?) and answer in Korean without a dictionary. "
                "Their next message is their attempt. Evaluate their Korean, correct errors, praise effort."
            ),
            "ru": (
                "🔥 <b>TOPIK II — Быстрый тест!</b>\n\n"
                "Переведите это предложение:\n\n"
                "🇰🇷 <b>오늘 기분이 어때요?</b>\n\n"
                "Ответьте по-корейски — без словаря 😤",
                "The user is TOPIK II lower-intermediate level. You gave them a challenge: "
                "translate 오늘 기분이 어때요? (How are you feeling today?) and answer in Korean without a dictionary. "
                "Their next message is their attempt. Evaluate their Korean, correct errors, praise effort."
            ),
        },
        "hsk4": {
            "tj": (
                "⚡ <b>TOPIK II — Устодро санҷем!</b>\n\n"
                "Ин грамматикаро дар ҷумла истифода баред:\n\n"
                "🇰🇷 <b>-지만</b>\n\n"
                "Мавзуъ ихтиёрӣ — аз зиндагии худ мисол оред 🎓",
                "The user is TOPIK II intermediate level. You gave them a challenge: "
                "use the Korean grammar pattern -지만 (but/although) in a sentence about their life. "
                "Their next message is their attempt. Analyze grammar, suggest improvements."
            ),
            "uz": (
                "⚡ <b>TOPIK II — Ustani sinaylik!</b>\n\n"
                "Bu grammatikani gapda ishlating:\n\n"
                "🇰🇷 <b>-지만</b>\n\n"
                "Mavzu istalgan — o'z hayotingizdan misol keltiring 🎓",
                "The user is TOPIK II intermediate level. You gave them a challenge: "
                "use the Korean grammar pattern -지만 (but/although) in a sentence about their life. "
                "Their next message is their attempt. Analyze grammar, suggest improvements."
            ),
            "ru": (
                "⚡ <b>TOPIK II — Проверим мастера!</b>\n\n"
                "Используйте эту грамматику в предложении:\n\n"
                "🇰🇷 <b>-지만</b>\n\n"
                "Тема любая — возьмите пример из своей жизни 🎓",
                "The user is TOPIK II intermediate level. You gave them a challenge: "
                "use the Korean grammar pattern -지만 (but/although) in a sentence about their life. "
                "Their next message is their attempt. Analyze grammar, suggest improvements."
            ),
        },
    }

    level_key = level.lower().replace(" ", "").replace("_", "")
    lang_key = lang if lang in ("tj", "uz", "ru") else "ru"

    level_map = {
        "beginner": "beginner", "az0": "beginner",
        "hsk1": "hsk1", "hsk2": "hsk2", "hsk3": "hsk3", "hsk4": "hsk4",
        "topik1": "hsk1", "topik2": "hsk2", "topik3": "hsk3", "topik4": "hsk4",
    }
    mapped = level_map.get(level_key, "beginner")
    result = challenges.get(mapped, {}).get(lang_key)
    if result:
        return result
    return ("", "")


@router.callback_query(OnboardingStates.choosing_level)
async def process_level(callback: CallbackQuery, state: FSMContext, session):
    level = callback.data.split(":")[1]

    service = OnboardingService(session)

    user, _ = await service.get_or_create_user(
        telegram_id=callback.from_user.id,
        full_name=callback.from_user.full_name if callback.from_user else None,
        username=callback.from_user.username if callback.from_user else None,
    )
    now = datetime.now(timezone.utc)
    user.level = level
    user.learning_mode = "qa"
    user.voice_mode = "none"
    user.status = "active"
    user.start_date = now
    user.end_date = now + timedelta(hours=24)
    user.expiry_reminder_sent_at = None
    await session.commit()

    await callback.answer()

    data = await state.get_data()
    onboarding_message_id = data.get("onboarding_message_id")

    user_num = str(user.id)

    try:
        if onboarding_message_id:
            await callback.bot.delete_message(
                chat_id=callback.message.chat.id,
                message_id=onboarding_message_id,
            )
    except Exception:
        pass

    await callback.message.answer(
        t("onboarding_special_welcome", user.language, user_num=user_num),
        parse_mode="HTML",
    )

    display_text, ai_context = _get_demo_lesson(level, user.language)

    if display_text:
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=display_text,
            parse_mode="HTML",
        )

    if ai_context:
        from app.repositories.message_repo import MessageRepository
        msg_repo = MessageRepository(session)
        await msg_repo.create(
            user_id=user.id,
            role="system",
            content=ai_context,
            content_type="onboarding_challenge",
        )
        await session.commit()

    await callback.message.answer(
        t("send_first_message", user.language),
        reply_markup=main_menu_keyboard(user.language),
    )

    await state.clear()
