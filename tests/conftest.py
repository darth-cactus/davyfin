import pytest

from tagdad import fonts


@pytest.fixture(scope="session")
def font_path():
    """A usable system font, or skip the test if the machine has none."""
    try:
        return str(fonts.find_font())
    except fonts.FontNotFoundError as error:  # pragma: no cover - machine dependent
        pytest.skip(str(error))
