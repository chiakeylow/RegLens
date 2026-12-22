from src.dummy import add_numbers


def test_add_numbers_returns_sum() -> None:
    """Check that add_numbers returns the sum of its inputs."""
    assert add_numbers(2, 3) == 5
