from app.ocr_correction import PHRASES, correct_text, correct_tokens, correct_words


def test_frequent_kb_errors_are_fixed():
    text, fixes = correct_text("Đại hội đồng cô đông thông qua việc chào bán cô phần và ủy quyên cho Tông giám đốc.")
    assert text == "Đại hội đồng cổ đông thông qua việc chào bán cổ phần và ủy quyền cho Tổng giám đốc."
    assert fixes == 4


def test_errors_that_depend_on_each_other_are_both_fixed():
    assert correct_text("Ban Tông Giám đôc phê duyệt") == ("Ban Tổng Giám đốc phê duyệt", 2)


def test_case_spacing_and_punctuation_are_kept():
    text, _ = correct_text("CÔ ĐÔNG,  Cô đông\nhoặc nhóm cô đông.")
    assert text == "CỔ ĐÔNG,  Cổ đông\nhoặc nhóm cổ đông."


def test_real_words_are_left_alone():
    for sentence in ("Cô giáo đến lớp.", "Nhân viên có quyên góp cho quỹ.", "Tông màu xanh.",
                     "Cô, đông người quá."):
        assert correct_text(sentence) == (sentence, 0)


def test_article_word_needs_a_number():
    assert correct_text("Điêu 12. Quyền của cổ đông")[0] == "Điều 12. Quyền của cổ đông"
    assert correct_text("theo Điêu IV:")[0] == "theo Điều IV:"
    assert correct_text("điêu khắc")[0] == "điêu khắc"


def test_word_boxes_keep_their_geometry():
    words = [{"text": "cô", "x": 0.1}, {"text": "đông", "x": 0.2}, {"text": "lớn", "x": 0.3}]
    corrected, fixes = correct_words(words)
    assert [w["text"] for w in corrected] == ["cổ", "đông", "lớn"]
    assert [w["x"] for w in corrected] == [0.1, 0.2, 0.3] and fixes == 1


def test_every_rule_keeps_syllable_lengths():
    for wrong, right in PHRASES:
        assert [len(w) for w in wrong.split()] == [len(r) for r in right.split()]
        assert correct_tokens(wrong.split())[0] == right.split()
