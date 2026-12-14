from jarvis.brain.engine import ConversationEngine
from jarvis.security.permissions import is_action_allowed


def test_greeting_addresses_danny():
    assert "Danny" in ConversationEngine().respond("Hello JARVIS")


def test_unknown_actions_are_denied():
    assert is_action_allowed("run_arbitrary_command") is False


def test_sensitive_actions_need_confirmation():
    assert is_action_allowed("delete_file") is False
    assert is_action_allowed("delete_file", confirmed=True) is True
