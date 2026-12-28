import asyncio
import datetime
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import firebase_admin
from firebase_admin import credentials, firestore

BOT_TOKEN = os.getenv("BOT_TOKEN", "SIZNING_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "123456789"))

cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Foydalanuvchilar yuborgan sayt ID larini vaqtincha saqlash
user_site_ids = {}

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Assalomu alaykum! **Prava Pro** to'lov botiga xush kelibsiz.\n\n"
        "30 kunlik cheksiz obunani faollashtirish uchun:\n"
        "1️⃣ Saytdan o'zingizning **ID raqamingizni** (Google bilan kirganingizdan keyin chiqadi) nusxalab shu yerga yuboring.\n"
        "2️⃣ Keyin to'lov chekini (rasm/skrinshot) yuboring.\n\n"
        "*(Yoki chek rasmiga izoh/caption qilib ID ni yozib yuborishingiz ham mumkin)*",
        parse_mode="Markdown"
    )

# Foydalanuvchi matn (saytdagi userId) yuborganda
@dp.message(F.text & ~F.text.startswith("/"))
async def save_site_id(message: types.Message):
    site_uid = message.text.strip()
    if len(site_uid) < 10:
        await message.answer("⚠️ Bu sayt ID ga o'xshamayapti. Saytdagi uzun ID raqamingizni to'liq nusxalab yuboring.")
        return
    user_site_ids[message.from_user.id] = site_uid
    await message.answer(
        f"✅ Sayt ID qabul qilindi: `{site_uid}`\n"
        f"Endi to'lov chekini (rasm/skrinshot) yuboring!",
        parse_mode="Markdown"
    )

# Foydalanuvchi chek (rasm) yuborganda
@dp.message(F.photo)
async def handle_receipt(message: types.Message):
    tg_id = message.from_user.id
    # ID ni izohdan (caption) yoki oldin yuborgan xabaridan olamiz
    site_uid = (message.caption or "").strip() or user_site_ids.get(tg_id)

    if not site_uid or len(site_uid) < 10:
        await message.answer(
            "❗ Avval saytdagi **ID raqamingizni** yuboring (yoki rasm izohiga yozib qayta tashlang)!",
            parse_mode="Markdown"
        )
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ 30 kun berish", callback_data=f"ok30:{tg_id}:{site_uid}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"no:{tg_id}")
        ]
    ])
    await bot.send_photo(
        chat_id=ADMIN_ID,
        photo=message.photo[-1].file_id,
        caption=(
            f"🆕 **Yangi to'lov cheki!**\n"
            f"👤 Foydalanuvchi: {message.from_user.full_name}\n"
            f"🆔 Sayt ID: `{site_uid}`"
        ),
        parse_mode="Markdown",
        reply_markup=kb
    )
    await message.answer("⏳ Chekingiz adminga yuborildi. Tasdiqlangach, saytda 30 kunlik obuna avtomatik ochiladi!")

# Admin tasdiqlaganda -> Firestore 'pro' kolleksiyasiga 'until' (Timestamp) yozadi
@dp.callback_query(F.data.startswith("ok30:"))
async def approve_30(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    _, tg_id, site_uid = callback.data.split(":", 2)

    expire_date = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=30)

    db.collection("pro").document(site_uid).set({
        "until": expire_date
    }, merge=True)

    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n✅ **TASDIQLANDI** ({expire_date.strftime('%Y-%m-%d')} gacha)",
        parse_mode="Markdown"
    )
    await bot.send_message(
        chat_id=int(tg_id),
        text=f"🎉 Tabriklaymiz! To'lovingiz tasdiqlandi.\n"
             f"Saytdagi obunangiz **{expire_date.strftime('%Y-%m-%d')}** gacha avtomatik ochildi!",
        parse_mode="Markdown"
    )
    await callback.answer("Tasdiqlandi!")

# Admin rad etganda
@dp.callback_query(F.data.startswith("no:"))
async def reject_payment(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    tg_id = callback.data.split(":", 1)[1]
    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n❌ **RAD ETILDI**",
        parse_mode="Markdown"
    )
    await bot.send_message(
        chat_id=int(tg_id),
        text="❌ Afsuski, chekingiz tasdiqlanmadi. Ma'lumotlarni tekshirib qayta yuboring."
    )
    await callback.answer("Rad etildi!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
