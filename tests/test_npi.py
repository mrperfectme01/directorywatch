import pytest

from directorywatch.npi import is_valid_npi, npi_check_digit


def test_cms_example_npi():
    # Worked example in the CMS NPI check-digit specification.
    assert npi_check_digit("123456789") == 3
    assert is_valid_npi("1234567893")


@pytest.mark.parametrize("bad", ["1234567890", "123456789", "12345678931", "3234567893", "12345A7893", None, ""])
def test_invalid(bad):
    assert not is_valid_npi(bad)


def test_single_digit_typo_is_caught():
    good = "1234567893"
    for pos in range(10):
        for d in "0123456789":
            if d != good[pos]:
                assert not is_valid_npi(good[:pos] + d + good[pos + 1:])
