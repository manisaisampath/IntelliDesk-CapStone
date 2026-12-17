from intellidesk_ai import PACKAGE_NAME, __version__


def test_ai_engine_package_is_importable() -> None:
    assert PACKAGE_NAME == "IntelliDesk AI Engine"
    assert __version__ == "0.1.0"
