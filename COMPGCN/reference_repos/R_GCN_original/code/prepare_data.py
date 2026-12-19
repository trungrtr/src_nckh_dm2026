"""Command-line importer for syllabus/ESCO graph exports."""
import argparse
import json
from common.kg_import import prepare_dataset


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, help='ZIP file or CSV directory')
    parser.add_argument('--output', default='.runtime/datasets/Test_Data')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--valid-ratio', type=float, default=0.1)
    parser.add_argument('--test-ratio', type=float, default=0.1)
    args = parser.parse_args()
    report = prepare_dataset(args.source, args.output, args.seed, args.valid_ratio, args.test_ratio)
    print(json.dumps(report, ensure_ascii=True, indent=2))
