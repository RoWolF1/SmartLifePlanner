import re
import unicodedata


def normalize_text(text: str) -> str:
    """
    Normalize Vietnamese text while preserving accents.
    """

    if not isinstance(text, str):
        raise TypeError("Input text must be a string")

    text = unicodedata.normalize("NFC", text)

    text = text.lower().strip()

    text = re.sub(r"\s+", " ", text)

    return text


def remove_vietnamese_accents(text: str) -> str:
    """
    Convert Vietnamese text into accent-free text.
    """

    text = normalize_text(text)

    text = text.replace("đ", "d")

    text = unicodedata.normalize("NFD", text)

    text = "".join(
        char
        for char in text
        if unicodedata.category(char) != "Mn"
    )

    return unicodedata.normalize("NFC", text)


def run_tests():

    cases = [
        (
            "Tôi đã uống bao nhiêu nước?",
            "toi da uong bao nhieu nuoc?"
        ),
        (
            "Đêm qua ngủ được mấy tiếng?",
            "dem qua ngu duoc may tieng?"
        ),
        (
            "  BMI   của tôi  ",
            "bmi cua toi"
        ),
        (
            "Tôi còn 350 kcal",
            "toi con 350 kcal"
        ),
        (
            "Dự báo cân nặng",
            "du bao can nang"
        ),
        (
            "Điểm giấc ngủ",
            "diem giac ngu"
        ),
        (
            "hom nay uong nuoc",
            "hom nay uong nuoc"
        ),
        (
            "Đã ăn 150g cá hồi",
            "da an 150g ca hoi"
        ),
        (
            "TDEE = 2451 kcal",
            "tdee = 2451 kcal"
        ),
        (
            "Chỉ số kg/m²",
            "chi so kg/m²"
        ),
    ]

    print("=" * 60)
    print("VIETNAMESE TEXT PREPROCESSING TEST")
    print("=" * 60)

    passed = 0

    for index, (text, expected) in enumerate(
        cases, start=1
    ):

        actual = remove_vietnamese_accents(text)

        assert actual == expected, (
            f"Test {index} failed: "
            f"{actual} != {expected}"
        )

        passed += 1

        print(f"[PASS] Test {index}")
        print(f"  Input:  {text}")
        print(f"  Output: {actual}")

    print("=" * 60)
    print(f"ALL {passed} PREPROCESSING TESTS PASSED")


if __name__ == "__main__":
    run_tests()