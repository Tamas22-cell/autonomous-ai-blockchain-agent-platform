from unittest.mock import patch
from backend.app.security.policy_engine import evaluate_policy

AGENT = "0x0000000000000000000000000000000000001234"
TARGET = "backend.app.security.policy_engine.is_authorized"


@patch(TARGET, return_value=True)
def test_authorized_agent(mock):
    assert evaluate_policy(AGENT, "research")["allowed"] is True


@patch(TARGET, return_value=False)
def test_unauthorized_agent(mock):
    assert evaluate_policy(AGENT, "research")["allowed"] is False


@patch(TARGET, return_value=True)
def test_blocked_transfer(mock):
    assert evaluate_policy(AGENT, "transfer")["allowed"] is False


def test_invalid_address():
    assert evaluate_policy("invalid", "research")["allowed"] is False


def test_unknown_action():
    assert evaluate_policy(AGENT, "unknown")["allowed"] is False


@patch(TARGET, side_effect=RuntimeError("RPC failure"))
def test_fail_closed(mock):
    assert evaluate_policy(AGENT, "research")["allowed"] is False
