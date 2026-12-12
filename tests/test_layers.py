from show_layers import find_violations


def test_layers_depend_only_in_allowed_direction():
    assert find_violations() == []
