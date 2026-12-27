import asyncio
import io
import os
import qrcode
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
    BufferedInputFile
)

import database as db

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

class AddItem(StatesGroup):
    name = State()
    model = State()
    serial_number = State()
    location = State()
    employee = State()

class EditItem(StatesGroup):
    waiting_for_value = State()

def main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Добавить технику"), KeyboardButton(text="📋 Список техники")]
        ],
        resize_keyboard=True
    )

def generate_qr(link: str) -> BufferedInputFile:
    qr = qrcode.make(link)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    buf.seek(0)
    return BufferedInputFile(buf.read(), filename="qr.png")

async def send_item_card(chat_id: int, inv_number: str):
    item = db.get_equipment_by_inv(inv_number)
    if not item:
        await bot.send_message(chat_id, "❌ Устройство с таким инвентарным номером не найдено.")
        return

    bot_info = await bot.get_me()
    deep_link = f"https://t.me/{bot_info.username}?start={item['inv_number']}"
    qr_image = generate_qr(deep_link)

    text = (
        f"🖥 <b>Карточка оборудования</b>\n\n"
        f"🔢 <b>Инв. номер:</b> <code>{item['inv_number']}</code>\n"
        f"📦 <b>Название:</b> {item['name']}\n"
        f"🏷 <b>Модель:</b> {item['model']}\n"
        f"🔑 <b>Серийный номер:</b> {item['serial_number']}\n"
        f"📍 <b>Местоположение:</b> {item['location']}\n"
        f"👤 <b>Ответственный:</b> {item['employee']}\n\n"
        f"🔗 Ссылка в QR: {deep_link}"
    )

    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Изменить местоположение", callback_data=f"edit:location:{item['inv_number']}")],
        [InlineKeyboardButton(text="👤 Сменить ответственного", callback_data=f"edit_emp:{item['inv_number']}")],
        [InlineKeyboardButton(text="📝 Изменить название/модель", callback_data=f"edit:name:{item['inv_number']}")]
    ])

    await bot.send_photo(chat_id=chat_id, photo=qr_image, caption=text, parse_mode="HTML", reply_markup=keyboard)

@dp.message(CommandStart())
async def cmd_start(message: types.Message, command: CommandObject, state: FSMContext):
    await state.clear()
    args = command.args
    if args:
        await send_item_card(message.chat.id, args)
    else:
        await message.answer(
            "👋 Привет! Это бот для инвентаризации оборудования.\nВыберите действие в меню ниже или отсканируйте QR-код на технике.",
            reply_markup=main_menu()
        )

@dp.message(F.text == "📋 Список техники")
async def list_items(message: types.Message):
    items = db.get_all_equipment()
    if not items:
        await message.answer("Список оборудования пока пуст.")
        return

    buttons = []
    for item in items:
        btn_text = f"{item['inv_number']} | {item['name']} ({item['location']})"
        buttons.append([InlineKeyboardButton(text=btn_text, callback_data=f"view:{item['inv_number']}")])

    await message.answer("Выберите устройство для просмотра карточки и QR-кода:", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(F.data.startswith("view:"))
async def view_item_callback(callback: types.CallbackQuery):
    inv_number = callback.data.split(":")[1]
    await send_item_card(callback.message.chat.id, inv_number)
    await callback.answer()

@dp.message(F.text == "➕ Добавить технику")
async def start_add(message: types.Message, state: FSMContext):
    await state.set_state(AddItem.name)
    await message.answer("Введите <b>название</b> устройства (например, Ноутбук):", parse_mode="HTML")

@dp.message(AddItem.name)
async def process_name(message: types.Message, state: FSMContext):
    await state.update_data(name=message.text)
    await state.set_state(AddItem.model)
    await message.answer("Введите <b>модель</b> устройства:", parse_mode="HTML")

@dp.message(AddItem.model)
async def process_model(message: types.Message, state: FSMContext):
    await state.update_data(model=message.text)
    await state.set_state(AddItem.serial_number)
    await message.answer("Введите <b>серийный номер</b>:", parse_mode="HTML")

@dp.message(AddItem.serial_number)
async def process_serial(message: types.Message, state: FSMContext):
    await state.update_data(serial_number=message.text)
    await state.set_state(AddItem.location)
    await message.answer("Введите <b>местоположение</b> (например, Кабинет 305):", parse_mode="HTML")

@dp.message(AddItem.location)
async def process_location(message: types.Message, state: FSMContext):
    await state.update_data(location=message.text)
    await state.set_state(AddItem.employee)
    
    buttons = [[InlineKeyboardButton(text=emp, callback_data=f"emp:{emp}")] for emp in db.EMPLOYEES]
    await message.answer("Выберите <b>ответственного сотрудника</b> из списка:", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))

@dp.callback_query(AddItem.employee, F.data.startswith("emp:"))
async def process_employee(callback: types.CallbackQuery, state: FSMContext):
    employee = callback.data.split(":", 1)[1]
    data = await state.get_data()
    inv_number = db.add_equipment(
        name=data["name"],
        model=data["model"],
        serial_number=data["serial_number"],
        location=data["location"],
        employee=employee
    )
    await state.clear()
    await callback.message.answer(f"✅ Оборудование зарегистрировано! Присвоен номер <b>{inv_number}</b>.", parse_mode="HTML", reply_markup=main_menu())
    await send_item_card(callback.message.chat.id, inv_number)
    await callback.answer()

@dp.callback_query(F.data.startswith("edit:"))
async def start_edit_field(callback: types.CallbackQuery, state: FSMContext):
    _, field, inv_number = callback.data.split(":")
    await state.update_data(field=field, inv_number=inv_number)
    await state.set_state(EditItem.waiting_for_value)
    
    field_names = {"location": "новое местоположение", "name": "новое название"}
    await callback.message.answer(f"Введите {field_names.get(field, 'новое значение')} для <b>{inv_number}</b>:", parse_mode="HTML")
    await callback.answer()

@dp.message(EditItem.waiting_for_value)
async def save_edited_field(message: types.Message, state: FSMContext):
    data = await state.get_data()
    db.update_equipment_field(data["inv_number"], data["field"], message.text)
    await state.clear()
    await message.answer("✅ Данные обновлены!")
    await send_item_card(message.chat.id, data["inv_number"])

@dp.callback_query(F.data.startswith("edit_emp:"))
async def start_edit_emp(callback: types.CallbackQuery):
    inv_number = callback.data.split(":")[1]
    buttons = [[InlineKeyboardButton(text=emp, callback_data=f"set_emp:{inv_number}:{emp}")] for emp in db.EMPLOYEES]
    await callback.message.answer("Выберите нового ответственного:", reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))
    await callback.answer()

@dp.callback_query(F.data.startswith("set_emp:"))
async def save_edited_emp(callback: types.CallbackQuery):
    _, inv_number, emp = callback.data.split(":", 2)
    db.update_equipment_field(inv_number, "employee", emp)
    await callback.message.answer("✅ Ответственный обновлён!")
    await send_item_card(callback.message.chat.id, inv_number)
    await callback.answer()

async def main():
    db.init_db()
    print("Бот запущен...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
