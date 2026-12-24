"""Accents restored from the neighbouring words (app/accent_restore.py)."""
from app.accent_restore import AccentModel, restore_tokens


def model():
    uni = {"quyền": 40, "quyển": 3, "các": 90, "và": 200, "nghĩa": 60, "vụ": 70, "cổ": 80, "có": 400,
           "phiếu": 30, "đông": 50, "thể": 100, "thê": 2, "chuyển": 30, "chuyên": 25, "nhượng": 30}
    bi = {"các quyền": 30, "quyền và": 25, "cổ phiếu": 20, "có thể": 120, "thể chuyển": 12,
          "chuyển nhượng": 28, "có phiếu": 0, "các quyển": 0}
    return AccentModel(uni, bi)


def fixed(text):
    out, count = restore_tokens(text.split(), model())
    return " ".join(out), count


def test_an_accent_is_restored_when_the_neighbours_name_it():
    assert fixed("các quyển và nghĩa vụ") == ("các quyền và nghĩa vụ", 1)
    assert fixed("thể chuyên nhượng") == ("thể chuyển nhượng", 1)


def test_capitals_and_punctuation_are_kept():
    assert fixed("Các Quyển, và") == ("Các Quyền, và", 1)
    assert fixed("CÓ THÊ") == ("CÓ THỂ", 1)


def test_a_right_word_is_left_alone_even_if_another_accent_exists():
    assert fixed("có thể chuyển nhượng") == ("có thể chuyển nhượng", 0)
    assert fixed("cổ phiếu") == ("cổ phiếu", 0)


def test_weak_evidence_changes_nothing():
    # "quyển" is never seen after "sách" in the model: no change without evidence.
    assert fixed("sách quyển") == ("sách quyển", 0)


def test_digits_and_unknown_words_are_never_touched():
    assert fixed("Điều 26 Zxqv 05") == ("Điều 26 Zxqv 05", 0)


def repaired(text, vietnamese=True):
    out, count = restore_tokens(text.split(), model(), vietnamese)
    return " ".join(out)


def test_letters_read_in_place_of_digits_are_put_back():
    assert repaired("trong 1o ngày") == "trong 10 ngày"
    assert repaired("khoản I6 và l0") == "khoản 16 và 10"
    assert repaired("Luật số 1/2005/QHI1 và 53/2OZO/QH14") == "Luật số 1/2005/QH11 và 53/2OZO/QH14"
    assert repaired("Điều 26 và 2021") == "Điều 26 và 2021"


def test_stray_capitals_and_a_doubled_letter_are_removed():
    assert repaired("các quyềN") == "các quyền"
    assert repaired("cổ phiếuu") == "cổ phiếu"
    assert repaired("MPlaza và Masan") == "MPlaza và Masan"  # names stay


def test_an_unseen_word_becomes_the_variant_that_always_stands_there():
    assert repaired("chuyên ban") == "chuyên ban"  # a known word is never rewritten here
    assert repaired("nghia vụ") == "nghĩa vụ"
    assert repaired("the end", vietnamese=False) == "the end"  # an English page is left alone
