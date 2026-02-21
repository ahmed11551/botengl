from aiogram.fsm.state import State, StatesGroup


class AdmState(StatesGroup):
    rassilka = State()
    text = State()
    clean = State()