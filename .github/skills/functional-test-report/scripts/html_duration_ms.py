"""pytest-html plugin: always show durations in milliseconds."""

from pytest_html import basereport


def _format_ms(duration):
    return f"{round(duration * 1000)} ms"


# The "N tests took ..." summary calls this helper directly instead of the hook below.
basereport._format_duration = _format_ms


def pytest_html_duration_format(duration):
    return _format_ms(duration)
