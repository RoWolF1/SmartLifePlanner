from pathlib import Path

import json

from app.schemas import (
    MiningRequest,
    MiningResponse
)

from app.clustering import (
    mine_lifestyle,
    load_model
)


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_PATH = BASE_DIR / "data/raw/lifestyle_demo.json"


def evaluate():

    artifact = load_model()

    if not artifact["is_demo"]:
        raise ValueError(
            "Evaluation nay danh cho demo model"
        )

    with open(
        DATA_PATH,
        "r",
        encoding="utf-8"
    ) as f:

        records = json.load(f)

    records = sorted(
        records,
        key=lambda record: record["date"]
    )

    split_index = int(len(records) * 0.8)

    test_records = records[split_index:]

    request = MiningRequest(
        history=test_records,
        demo_mode=True
    )

    result = mine_lifestyle(request)

    response = MiningResponse.model_validate(
        result
    )

    distribution = result[
        "cluster_distribution"
    ]

    total_days = sum(
        item["days"]
        for item in distribution
    )

    total_percentage = sum(
        item["percentage"]
        for item in distribution
    )

    assert total_days == result["analyzed_days"]

    assert abs(total_percentage - 100) < 0.1

    assert result["is_demo"] is True

    assert len(
        result["daily_clusters"]
    ) == result["analyzed_days"]

    assert all(
        0 <= item["cluster_id"]
        < artifact["model"].n_clusters
        for item in result["daily_clusters"]
    )

    print("=" * 50)
    print("CLUSTERING EVALUATION")
    print("=" * 50)

    print(
        f"Analyzed days: "
        f"{result['analyzed_days']}"
    )

    print(
        f"Dominant cluster: "
        f"{result['dominant_cluster']}"
    )

    print(
        f"Train silhouette: "
        f"{artifact['metrics']['train_silhouette']}"
    )

    print(
        f"Test silhouette: "
        f"{artifact['metrics']['test_silhouette']}"
    )

    print("\nCLUSTER DISTRIBUTION:")

    for item in distribution:

        print(
            f"Cluster {item['cluster_id']}: "
            f"{item['days']} days - "
            f"{item['percentage']}%"
        )

    print("\nTRENDS:")

    for trend in result["trends"]:

        print(
            f"{trend['feature']}: "
            f"{trend['change_percent']}%"
        )

    print("\nSCHEMA VALIDATION PASSED")
    print("CONSTRAINT TESTS PASSED")
    print("WARNING: Synthetic data only")

    return response


if __name__ == "__main__":
    evaluate()