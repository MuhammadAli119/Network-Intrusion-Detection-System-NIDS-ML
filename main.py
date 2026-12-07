"""Command-line interface for training and final test-set evaluation."""
import argparse
import json
from src.config import BINARY_TARGET, MULTICLASS_TARGET, REPORTS_DIR, ensure_output_directories
from src.data_loader import load_testing_data, load_training_data
from src.evaluate import evaluate_classifier, save_report
from src.predict import load_model
from src.preprocessing import feature_frame
from src.train import train_all
from src.unsupervised import compare_kmeans

def main() -> None:
    parser = argparse.ArgumentParser(description="UNSW-NB15 NIDS")
    parser.add_argument("--task", choices=["train", "evaluate", "cluster"], required=True)
    args = parser.parse_args()
    if args.task == "train":
        print(json.dumps(train_all(), indent=2))
        return
    if args.task == "cluster":
        print(compare_kmeans(load_training_data()).to_string(index=False))
        return
    data = load_testing_data()  # The official testing set is used only here.
    ensure_output_directories()
    for task, target in (("binary", BINARY_TARGET), ("multiclass", MULTICLASS_TARGET)):
        try:
            evaluation_data = data.dropna(subset=[target]) if task == "multiclass" else data
            result = evaluate_classifier(load_model(task), feature_frame(evaluation_data, task), evaluation_data[target], f"official_{task}")
            save_report(result, REPORTS_DIR / f"official_{task}_evaluation.json")
            print(f"{task}: {json.dumps({k:v for k,v in result.items() if k != 'classification_report'}, indent=2)}")
        except (FileNotFoundError, ValueError) as error:
            print(f"{task} evaluation skipped: {error}")
if __name__ == "__main__": main()
