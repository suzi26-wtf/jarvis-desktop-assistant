from jarvis_assistant.router import CommandRouter


def test_greeting():
    router = CommandRouter()
    result = router.route("hello jarvis")
    assert result.handled is True
    assert "ready" in result.response.lower()


def test_capabilities():
    router = CommandRouter()
    result = router.route("what can you do")
    assert result.handled is True
    assert "timer" in result.response.lower()


def test_unknown_command_falls_through():
    router = CommandRouter()
    result = router.route("explain recursion")
    assert result.handled is False
