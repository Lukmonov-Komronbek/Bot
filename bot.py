import asyncio
import datetime
import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
import firebase_admin
from firebase_admin import credentials, firestore

# Sozlamalar (Render Environment Variables dan oladi yoki to'g'ridan-to'g'ri yozasiz)
BOT_TOKEN = os.getenv("BOT_TOKEN", "SIZNING_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "123456789"))  # O'zingizning Telegram ID

# Firebase ulanish
cred = credentials.Certificate("serviceAccountKey.json")
firebase_admin.initialize_app(cred)
db = firestore.client()

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# /start komandasi
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    user_id = message.from_user.id
    await message.answer(
        f"👋 Assalomu alaykum! **Prava Pro** to'lov botiga xush kelibsiz.\n\n"
        f"30 kunlik cheksiz obunani faollashtirish uchun to'lov chekini (rasm/skrinshot) shu yerga yuboring.\n"
        f"🆔 Sizning ID raqamingiz: `{user_id}`",
        parse_mode="Markdown"
    )

# Foydalanuvchi chek (rasm) yuborganda
@dp.message(F.photo)
async def handle_receipt(message: types.Message):
    user_id = str(message.from_user.id)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ 30 kun berish", callback_data=f"ok30_{user_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"no_{user_id}")
        ]
    ])
    await bot.send_photo(
        chat_id=ADMIN_ID,
        photo=message.photo[-1].file_id,
        caption=(
            f"🆕 **Yangi to'lov cheki!**\n"
            f"👤 Foydalanuvchi: {message.from_user.full_name}\n"
            f"🆔 ID: `{user_id}`"
        ),
        parse_mode="Markdown",
        reply_markup=kb
    )
    await message.answer("⏳ Chekingiz qabul qilindi va adminga yuborildi. Tasdiqlangach, 30 kunlik obuna avtomatik ochiladi!")

# Admin tasdiqlaganda (30 kun qo'shadi)
@dp.callback_query(F.data.startswith("ok30_"))
async def approve_30(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    user_id = callback.data.split("_")[1]
    expire_date = datetime.datetime.now() + datetime.timedelta(days=30)

    db.collection("users").document(user_id).set({
        "premium_gacha": expire_date.isoformat(),
        "status": "active"
    }, merge=True)

    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n✅ **TASDIQLANDI** ({expire_date.strftime('%Y-%m-%d')} gacha)",
        parse_mode="Markdown"
    )
    await bot.send_message(
        chat_id=int(user_id),
        text=f"🎉 Tabriklaymiz! To'lovingiz tasdiqlandi.\nObunangiz **{expire_date.strftime('%Y-%m-%d')}** gacha faol.",
        parse_mode="Markdown"
    )
    await callback.answer("Tasdiqlandi!")

# Admin rad etganda
@dp.callback_query(F.data.startswith("no_"))
async def reject_payment(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return
    user_id = callback.data.split("_")[1]
    await callback.message.edit_caption(
        caption=f"{callback.message.caption}\n\n❌ **RAD ETILDI**",
        parse_mode="Markdown"
    )
    await bot.send_message(
        chat_id=int(user_id),
        text="❌ Afsuski, chekingiz tasdiqlanmadi. Iltimos, ma'lumotlarni tekshirib qayta yuboring."
    )
    await callback.answer("Rad etildi!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
    
