import types

import pytest

import app.handler.lark_ws_handler as lark_ws_handler


class _Id:
    def __init__(self, open_id: str, user_id: str | None = None):
        self.open_id = open_id
        self.user_id = user_id


class _Mention:
    def __init__(self, open_id: str, key: str = "@bot", name: str = "bot"):
        self.id = _Id(open_id=open_id)
        self.key = key
        self.name = name


class _SenderId:
    def __init__(self, open_id: str):
        self.open_id = open_id


class _Sender:
    def __init__(self, open_id: str):
        self.sender_id = _SenderId(open_id=open_id)


class _Message:
    def __init__(
        self,
        chat_id: str,
        message_id: str,
        message_type: str,
        chat_type: str,
        content: str,
        mentions=None,
    ):
        self.chat_id = chat_id
        self.message_id = message_id
        self.message_type = message_type
        self.chat_type = chat_type
        self.content = content
        self.mentions = mentions or []


class _Event:
    def __init__(self, sender_open_id: str, message: _Message):
        self.sender = _Sender(sender_open_id)
        self.message = message


class _Data:
    def __init__(self, sender_open_id: str, message: _Message):
        self.event = _Event(sender_open_id, message)


def _make_data(sender_open_id: str, chat_type: str, mentions=None):
    msg = _Message(
        chat_id="oc_test",
        message_id="om_test",
        message_type="text",
        chat_type=chat_type,
        content='{"text":"hi"}',
        mentions=mentions,
    )
    return _Data(sender_open_id, msg)


@pytest.fixture
def deny_all_users(monkeypatch):
    monkeypatch.setattr(lark_ws_handler, "is_allowed_user", lambda _uid: False)


@pytest.fixture
def mock_bot_info(monkeypatch):
    async def _get_bot_info():
        return types.SimpleNamespace(open_id="ou_bot")

    # handle_message_receive 内部是 from app.client.bot_info_provider import bot_info_provider
    import app.client.bot_info_provider as bot_info_provider_module

    monkeypatch.setattr(
        bot_info_provider_module,
        "bot_info_provider",
        types.SimpleNamespace(get_bot_info=_get_bot_info),
    )


def test_group_not_mentioned_no_permission_message(monkeypatch, deny_all_users, mock_bot_info):
    sent = []
    monkeypatch.setattr(lark_ws_handler, "send_text_message", lambda chat_id, text: sent.append((chat_id, text)))

    data = _make_data(sender_open_id="ou_user", chat_type="group", mentions=[])
    lark_ws_handler.handle_message_receive(data)

    assert sent == []


def test_group_mentioned_sends_no_permission_message(monkeypatch, deny_all_users, mock_bot_info):
    sent = []
    monkeypatch.setattr(lark_ws_handler, "send_text_message", lambda chat_id, text: sent.append((chat_id, text)))

    data = _make_data(sender_open_id="ou_user", chat_type="group", mentions=[_Mention("ou_bot")])
    lark_ws_handler.handle_message_receive(data)

    assert sent == [("oc_test", "❌ 您没有权限使用此机器人")]


def test_p2p_sends_no_permission_message(monkeypatch, deny_all_users, mock_bot_info):
    sent = []
    monkeypatch.setattr(lark_ws_handler, "send_text_message", lambda chat_id, text: sent.append((chat_id, text)))

    data = _make_data(sender_open_id="ou_user", chat_type="p2p", mentions=[])
    lark_ws_handler.handle_message_receive(data)

    assert sent == [("oc_test", "❌ 您没有权限使用此机器人")]
