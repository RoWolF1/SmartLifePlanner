
from pathlib import Path
import unicodedata
import re
import pandas as pd


BASE_DIR = Path(__file__).resolve().parent.parent

RAW_PATH = BASE_DIR / "data" / "raw" / "intents.csv"

OUTPUT_PATH = (
    BASE_DIR / "data" / "processed" / "intents_clean.csv"
)


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text))

    text = text.lower().strip()

    text = re.sub(r"\s+", " ", text)

    return text


def prepare_data():
    if not RAW_PATH.exists():
        raise FileNotFoundError(
            f"Không tìm thấy dataset: {RAW_PATH}"
        )

    df = pd.read_csv(
        RAW_PATH,
        encoding="utf-8-sig"
    )

    required_columns = {"text", "label"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            "Dataset phải có hai cột text và label"
        )

    original_count = len(df)

    df = df.dropna(subset=["text", "label"]).copy()

    df["text"] = df["text"].apply(normalize_text)

    df["label"] = (
        df["label"].astype(str).str.strip().str.lower()
    )

    df = df[
        (df["text"] != "") &
        (df["label"] != "")
    ]

    conflicts = df.groupby("text")["label"].nunique()

    if (conflicts > 1).any():
        raise ValueError(
            "Có câu hỏi trùng nhưng khác nhãn"
        )

    df = df.drop_duplicates(subset=["text"])

    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8"
    )

    print("=" * 50)
    print("DATA PREPARATION COMPLETED")
    print(f"Original samples: {original_count}")
    print(f"Clean samples: {len(df)}")
    print(f"Number of intents: {df['label'].nunique()}")
    print("=" * 50)

    print(df["label"].value_counts())

    print(f"\nSaved to: {OUTPUT_PATH}")


if __name__ == "__main__":
    prepare_data()
