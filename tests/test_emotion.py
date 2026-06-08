from aura.emotion.text_model import EMOTIONS, EmotionResult, analyze_text, _lexicon_analyze


def test_returns_emotion_result():
    r = analyze_text("Thanks so much, this is awesome work!")
    assert isinstance(r, EmotionResult)
    assert r.label in EMOTIONS
    assert -1.0 <= r.sentiment <= 1.0


def test_empty_text_is_neutral():
    r = analyze_text("")
    assert r.label == "neutral"
    assert r.sentiment == 0.0


def test_lexicon_detects_anger_as_negative():
    r = _lexicon_analyze("this is broken again and it's ridiculous")
    assert r.sentiment < 0
    assert r.is_negative


def test_lexicon_detects_joy_as_positive():
    r = _lexicon_analyze("thanks, great job, I really appreciate it")
    assert r.label == "joy"
    assert r.sentiment > 0


def test_distribution_sums_to_one():
    r = _lexicon_analyze("worried about the deadline, feeling anxious")
    assert abs(sum(r.distribution.values()) - 1.0) < 1e-6
