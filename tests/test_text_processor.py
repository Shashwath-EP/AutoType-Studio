from core.text_processor import TextProcessor


def test_normalize_preserves_indentation_and_converts_crlf():
    raw = "Line 1\r\n    Indented\rLine 3"
    assert TextProcessor.normalize(raw) == "Line 1\n    Indented\nLine 3"


def test_analyze_counts():
    sample = "Hello world! How are you?\n\nSecond paragraph here."
    stats = TextProcessor.analyze(sample)
    assert stats.words == 8
    assert stats.sentences == 3
    assert stats.paragraphs == 2
    assert stats.characters == len(sample)
    assert stats.non_ascii_chars == 0


def test_find_unicode_characters():
    chars = TextProcessor.find_unicode_characters("café naïve — €")
    assert "é" in chars
    assert "ï" in chars
    assert "—" in chars
    assert "€" in chars


def test_estimate_duration_and_format():
    text = "a" * 300  # 60 words at 5 chars/word
    secs = TextProcessor.estimate_duration_seconds(text, 60)
    assert abs(secs - 60.0) < 0.01
    assert TextProcessor.format_duration(secs) == "01:00"
