from pathlib import Path

import json

from app.schemas import PredictionRequest
from app.prediction import predict_weight


BASE_DIR = Path(__file__).resolve().parent.parent


def evaluate():

    with open(
        BASE_DIR / "models/prediction/metrics.json",
        encoding="utf-8"
    ) as f:

        metrics = json.load(f)

    print("=" * 50)
    print("PREDICTION MODEL EVALUATION")

    print(json.dumps(metrics, indent=4))

    filename = (
        "weight_demo.json"
        if metrics["data_source"] == "synthetic_demo"
        else "weight_history.json"
    )

    with open(
        BASE_DIR / "data/raw" / filename,
        encoding="utf-8-sig"
    ) as f:

        records = json.load(f)

    request = PredictionRequest(
        history=records[-14:],
        horizon_days=7,
        demo_mode=True
    )

    result = predict_weight(request)

    print("=" * 50)
    print("INFERENCE TEST")

    print(
        json.dumps(
            result,
            indent=4,
            default=str,
            ensure_ascii=False
        )
    )

    assert result["horizon_days"] == 7

    assert result["predicted_weight"] > 0

    assert result["trend"] in [
        "increasing",
        "decreasing",
        "stable"
    ]

    if result["is_demo"]:

        blocked = False

        try:

            predict_weight(
                request.model_copy(
                    update={"demo_mode": False}
                )
            )

        except ValueError:

            blocked = True

        assert blocked

    print("=" * 50)
    print("PREDICTION TESTS PASSED")


if __name__ == "__main__":
    evaluate()