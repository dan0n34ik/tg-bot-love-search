from aiogram.fsm.state import State, StatesGroup


class SetLoveForm(StatesGroup):
    """Группа состояний для формы set_love"""

    waiting_for_username = State()
    waiting_for_confirm = State()


class DelLoveForm(StatesGroup):
    """Группа состояний для формы del_love"""

    waiting_for_confirm = State()
