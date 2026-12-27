"""Summarize answer spans without printing or modifying any examples."""

import argparse
import json
import sys
from pathlib import Path


FILES = {
    "drcd": {"train": "DRCD_training", "dev": "DRCD_dev", "test": "DRCD_test"},
    "cmrc2018": {"train": "train", "dev": "dev", "test": "test", "trial": "trial"},
    "cail": {"train": "big_train_data", "dev": "dev_ground_truth", "test": "test_ground_truth"},
}
COUNTS = ("articles", "paragraphs", "questions", "answers", "matched", "mismatched",
          "yes_no", "no_span", "unlocated", "invalid", "empty_answers",
          "duplicate_ids", "blank_questions")


def objects(parent, key, allow_empty=False):
    items = parent.get(key) if isinstance(parent, dict) else None
    if not isinstance(items, list) or (not allow_empty and not items):
        raise ValueError(f"missing or empty {key}")
    for item in items:
        if not isinstance(item, dict):
            raise ValueError(f"expected objects in {key}")
        yield item


def classify(context, answer, dataset):
    start, text = answer.get("answer_start"), answer.get("text")
    if type(start) is not int or start < -1 or not isinstance(text, str):
        return "invalid"
    if start == -1:
        if dataset == "cail":
            if text in ("YES", "NO"):
                return "yes_no"
            if not text:
                return "no_span"
        return "unlocated"
    if not text:
        return "invalid"
    if context[start:start + len(text)] == text:
        return "matched"
    return "mismatched"


def inspect(path, dataset, split, label):
    with path.open(encoding="utf-8-sig") as f:
        data = json.load(f)
    counts = dict.fromkeys(COUNTS, 0)
    seen = set()
    for article in objects(data, "data"):
        counts["articles"] += 1
        for paragraph in objects(article, "paragraphs"):
            counts["paragraphs"] += 1
            context = paragraph.get("context")
            if not isinstance(context, str) or not context.strip():
                raise ValueError("invalid context")
            for qa in objects(paragraph, "qas"):
                counts["questions"] += 1
                ident = qa.get("id")
                if not isinstance(ident, str) or not ident.strip():
                    raise ValueError("missing question id (expected a nonempty string)")
                counts["duplicate_ids"] += ident in seen
                seen.add(ident)
                question = qa.get("question")
                if not isinstance(question, str) or not question.strip():
                    counts["blank_questions"] += 1
                for answer in objects(qa, "answers", allow_empty=True):
                    counts["answers"] += 1
                    counts[classify(context, answer, dataset)] += 1
                if not qa["answers"]:
                    counts["empty_answers"] += 1
    ready = (counts["matched"] == counts["answers"] and
             not any(counts[k] for k in ("duplicate_ids", "blank_questions", "empty_answers")))
    return dict(dataset=dataset, split=split, path=label, **counts, extractive_ready=ready)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=str.lower, choices=FILES, help="default: all three")
    parser.add_argument("--split", choices=("train", "dev", "test", "trial"))
    parser.add_argument("--path", type=Path, help="check one custom file (optionally specify --dataset for CAIL)")
    parser.add_argument("--strict", action="store_true", help="exit 1 unless all questions have aligned spans only")
    parser.add_argument("--json", action="store_true", help="print an array of aggregate counts")
    args = parser.parse_args()
    if args.path:
        if args.split:
            parser.error("--path and --split cannot be combined")
        selected = [(args.path, args.dataset or "custom", "custom", args.path.name)]
    else:
        selected = []
        for dataset, splits in FILES.items():
            if args.dataset and args.dataset != dataset:
                continue
            for split, stem in splits.items():
                if not args.split or args.split == split:
                    label = f"{dataset}/{stem}.json"
                    selected.append((Path(__file__).resolve().parent / label, dataset, split, label))
    if not selected:
        parser.error("no such split for this dataset")
    rows = []
    for path, dataset, split, label in selected:
        try:
            rows.append(inspect(path, dataset, split, label))
        except (ValueError, OSError, RecursionError) as error:
            reason = "unreadable file" if isinstance(error, OSError) else "invalid JSON or schema"
            if type(error) is ValueError and str(error).startswith(("missing", "invalid context", "expected")):
                reason = str(error)
            parser.error(f"{label}: {reason}")
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for row in rows:
            print(f"{row['path']} ({row['split']})")
            for start in range(0, len(COUNTS), 4):
                print("  " + "  ".join(f"{k}={row[k]}" for k in COUNTS[start:start+4]))
            print(f"  extractive_ready={row['extractive_ready']}")
    return int(args.strict and not all(r["extractive_ready"] for r in rows))


if __name__ == "__main__":
    sys.exit(main())
