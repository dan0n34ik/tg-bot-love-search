from aiogram.fsm.state import State, StatesGroup


class SetLoveForm(StatesGroup):
    """Группа состояний для формы set_love"""

    waiting_for_username = State()
    waiting_for_confirm = State()


class DelLoveForm(StatesGroup):
    """Группа состояний для формы del_love"""

    waiting_for_confirm = State()


class SuggestForm(StatesGroup):
    """Группа состояний для формы suggest"""

    waiting_for_text = State()


class SendMsgForm(StatesGroup):
    """Группа состояний для формы send_msg"""

    waiting_for_msg = State()
    waiting_for_confirm = State()


class ResetLoveForm(StatesGroup):
    """Группа состояний для формы reset_love"""

    waiting_for_username = State()
    waiting_for_confirm = State()


class CheckLoveForm(StatesGroup):
    """Группа состояний для формы check_love"""

    waiting_for_username = State()
