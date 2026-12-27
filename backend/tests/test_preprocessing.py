from app.services.preprocessing import clean_text


def test_rupee_artifact_fixed_before_digit():
    raw = "minimum deposit of I1,000 up to I50,00,000 per booking"
    cleaned = clean_text(raw)
    assert "₹1,000" in cleaned
    assert "₹50,00,000" in cleaned


def test_ordinary_words_starting_with_I_are_untouched():
    raw = "Issuing Authority: FinBase Wealth Management Interest Rate Important"
    cleaned = clean_text(raw)
    assert "Issuing" in cleaned
    assert "Interest" in cleaned
    assert "Important" in cleaned


def test_page_number_lines_removed():
    raw = "Some policy text.\n12\nMore policy text."
    cleaned = clean_text(raw)
    assert "\n12\n" not in cleaned


def test_whitespace_collapsed():
    raw = "Foreclosure   charge    is 3%"
    cleaned = clean_text(raw)
    assert "Foreclosure charge is 3%" in cleaned


def test_percentages_and_financial_figures_preserved():
    raw = "The applicable rate is 7.50% p.a. and GST is 18%."
    cleaned = clean_text(raw)
    assert "7.50%" in cleaned
    assert "18%" in cleaned


def test_headings_preserved():
    raw = "Section 6.2: Foreclosure Charges & Rules\nSome body text."
    cleaned = clean_text(raw)
    assert "Section 6.2: Foreclosure Charges & Rules" in cleaned
