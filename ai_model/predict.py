import json
import sys

from . import config
from .models.flood_predictor import predict
from .preprocessing.data_loader import load_inputs


def main() -> None:
    inputs = load_inputs()

    for issue in inputs["issues"]:
        print(f"Input warning: {issue}", file=sys.stderr)

    response = predict(inputs)

    config.FLOOD_RISK_OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    with config.FLOOD_RISK_OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(response, file, ensure_ascii=False, indent=2)
        file.write("\n")

    print(f"Status: {response['status']}")
    print(f"Predictions: {len(response['predictions'])}")
    print(f"Output: {config.FLOOD_RISK_OUTPUT_FILE}")


if __name__ == "__main__":
    main()