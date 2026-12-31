from jarvis_assistant.skills.datetime_skill import DateTimeSkill


def test_time_matches():
    skill = DateTimeSkill()
    assert skill.matches("what time is it") is True


def test_date_matches():
    skill = DateTimeSkill()
    assert skill.matches("what's today's date") is True


def test_time_execution():
    result = DateTimeSkill().execute("what time is it")
    assert result.handled is True
    assert "It is" in result.response
