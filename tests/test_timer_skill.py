from jarvis_assistant.skills.timer_skill import TimerSkill


def test_timer_parses_seconds():
    skill = TimerSkill()
    result = skill.execute("set a timer for 10 seconds")
    assert result.handled is True
    assert "10 seconds" in result.response


def test_timer_rejects_missing_duration():
    skill = TimerSkill()
    result = skill.execute("set a timer")
    assert "Try:" in result.response
