"""Фото кода: распознать локально, показать результат, дождаться подтверждения."""
import secrets
import time
import subprocess
from io import BytesIO
from aiogram import Bot, Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from PIL import Image
from services.ocr import recognize
from services.ai_service import ask_ai
from services.privacy import contains_secret
from services.formatting import send_answer
from languages import languages

router=Router()
router.message.filter(F.chat.type=='private')
pending={}


def clear_ocr(user_id):
    pending.pop(user_id,None)


@router.message(F.photo)
async def screenshot(message: Message,bot: Bot):
    photo=message.photo[-1]
    if photo.file_size and photo.file_size>2_000_000:
        await message.answer('Отправь фото кода до 2 МБ.')
        return
    try:
        buf=BytesIO()
        await bot.download(photo,destination=buf)
        text=await recognize(buf.getvalue())
    except (ValueError,OSError,subprocess.TimeoutExpired,Image.DecompressionBombError):
        await message.answer('Не удалось распознать фото. Пришли код текстом.')
        return
    if contains_secret(text):
        await message.answer('На фото распознан возможный секрет. Убери его и пришли фото заново.')
        return
    if len(text.encode('utf-8'))>8000:
        await message.answer('Распознанный текст больше 8 КБ. Пришли меньший фрагмент.')
        return
    user_id=message.from_user.id
    nonce=secrets.token_hex(4)
    now=time.monotonic()
    for uid,item in list(pending.items()):
        if now-item[2]>300:
            pending.pop(uid,None)
    pending[user_id]=(nonce,text,now)
    await message.answer('📷 Распознал текст. OCR может перепутать буквы, числа и отступы.')
    await send_answer(message,text)
    buttons=InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text='Верно, объясни',callback_data='ocr:yes:'+nonce),
        InlineKeyboardButton(text='Отмена',callback_data='ocr:no:'+nonce)
    ]])
    await message.answer('Проверь распознанный код. Если есть ошибка, отмени и отправь исправленный текст.',reply_markup=buttons)


@router.callback_query(F.data.startswith('ocr:'))
async def confirm_ocr(callback: CallbackQuery):
    await callback.answer()
    user_id=callback.from_user.id
    item=pending.get(user_id)
    parts=callback.data.split(':')
    if not item or len(parts)!=3 or parts[2]!=item[0] or time.monotonic()-item[2]>300:
        return
    pending.pop(user_id,None)
    if parts[1]!='yes':
        await callback.message.answer('Отменено.')
        return
    answer=await ask_ai('Пользователь проверил OCR. Объясни код:\n'+item[1],
                        'Review',user_id,languages.get(user_id,'auto'),remember=False)
    await send_answer(callback.message,answer)
