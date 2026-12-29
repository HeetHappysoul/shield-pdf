import importlib.util
from pathlib import Path

FILE = Path(__file__).parents[1] / "tools" / "no_secrets.py"
spec = importlib.util.spec_from_file_location("no_secrets", FILE)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

FAKE = (
    b"AI" + b"zaFAKE" + b"x" * 33
)  # in two parts, so that the guard ignores this file


def test_a_clean_history_passes():
    assert guard.problems(b"+total = 4.90", [b"my-real-value"], [".env.example"]) == []


def test_a_value_from_env_is_found_whatever_it_looks_like():
    (found,) = guard.problems(b"+k = 'my-real-value'", [b"my-real-value"], [])
    assert "my-real-value" not in found


def test_a_key_shape_and_an_env_file_are_found():
    assert len(guard.problems(b"+k = " + FAKE, [], [".env", "web/.env.local"])) == 3


def test_empty_and_short_env_values_are_not_searched_for(tmp_path):
    (tmp_path / ".env").write_text("A=\nPORT=8501\nKEY='a-long-secret-value'\n")
    assert guard.values(tmp_path / ".env") == [b"a-long-secret-value"]
