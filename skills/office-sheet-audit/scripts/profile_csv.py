#!/usr/bin/env python3
"""Read-only office CSV profiling. Python 3.10+, no third-party dependencies."""
from __future__ import annotations
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from pathlib import Path


class ProfileError(ValueError):
    pass


def decimal_ok(value: str) -> bool:
    try:
        return bool(value.strip()) and Decimal(value.strip()).is_finite()
    except (InvalidOperation, ValueError):
        return False


def formula_like(value: str) -> bool:
    text = value.lstrip()
    return bool(text) and (text[0] in "=@" or (text[0] in "+-" and not decimal_ok(text)))


def profile_csv(file: Path, *, encoding: str = "utf-8-sig", delimiter: str = ",",
                keys: list[str] | None = None, numeric: list[str] | None = None,
                max_rows: int = 100000, sample_limit: int = 20) -> dict:
    if max_rows < 1 or sample_limit < 1 or len(delimiter) != 1:
        raise ProfileError("max_rows/sample_limit must be positive; delimiter must be one character")
    if file.stat().st_size > 64 * 1024 * 1024:
        raise ProfileError("Input exceeds 64 MiB; split the file or use a streaming data tool")
    report = {"schema_version": "1.0.0", "file": file.name, "encoding": encoding,
              "delimiter": delimiter, "partial": False, "rows_scanned": 0, "header": [],
              "duplicate_headers": [], "empty_header_columns": [], "columns": [],
              "issues": {}, "positions": "CSV logical record number (header=1) and physical line range"}
    issue_counts: Counter = Counter()
    samples: dict[str, list] = defaultdict(list)
    seen_rows, seen_keys = {}, {}

    def issue(kind, position):
        issue_counts[kind] += 1
        if len(samples[kind]) < sample_limit:
            samples[kind].append(position)

    try:
        with file.open("r", encoding=encoding, newline="") as stream:
            reader = csv.reader(stream, delimiter=delimiter, strict=True)
            try:
                header = next(reader)
            except StopIteration:
                raise ProfileError("Empty file: no header") from None
            if not header:
                raise ProfileError("Blank header record")
            report["header"] = header
            counts = Counter(header)
            report["duplicate_headers"] = [name for name, count in counts.items() if count > 1]
            report["empty_header_columns"] = [i + 1 for i, name in enumerate(header) if not name.strip()]
            requested = list(dict.fromkeys((keys or []) + (numeric or [])))
            for name in requested:
                if counts[name] != 1:
                    raise ProfileError(f"Requested column is missing or ambiguous: {name}")
            key_indices = [header.index(name) for name in keys or []]
            numeric_indices = [header.index(name) for name in numeric or []]
            blanks = [0] * len(header)
            previous_line = reader.line_num
            for record_number, row in enumerate(reader, start=2):
                start, end = previous_line + 1, reader.line_num
                previous_line = end
                if report["rows_scanned"] >= max_rows:
                    report["partial"] = True
                    break
                report["rows_scanned"] += 1
                pos = {"record": record_number, "line_start": start, "line_end": end}
                if len(row) != len(header):
                    issue("row_width", {**pos, "expected": len(header), "actual": len(row)})
                for i in range(len(header)):
                    if i >= len(row) or not row[i].strip():
                        blanks[i] += 1
                row_tuple = tuple(row)
                if row_tuple in seen_rows:
                    issue("duplicate_row", {**pos, "first_record": seen_rows[row_tuple]})
                else:
                    seen_rows[row_tuple] = record_number
                if key_indices:
                    if any(i >= len(row) or not row[i].strip() for i in key_indices):
                        issue("missing_key", pos)
                    else:
                        key = tuple(row[i] for i in key_indices)
                        if key in seen_keys:
                            issue("duplicate_key", {**pos, "first_record": seen_keys[key]})
                        else:
                            seen_keys[key] = record_number
                for i in numeric_indices:
                    if i < len(row) and row[i].strip() and not decimal_ok(row[i]):
                        issue("invalid_number", {**pos, "column": i + 1, "header": header[i]})
                for i, value in enumerate(row):
                    if formula_like(value):
                        issue("formula_like_cell", {**pos, "column": i + 1})
            report["columns"] = [{"column": i + 1, "header": name, "blank_or_missing": blanks[i]} for i, name in enumerate(header)]
    except (UnicodeError, csv.Error) as error:
        raise ProfileError(f"Could not parse CSV ({type(error).__name__}); check encoding, delimiter and quoting") from None
    except LookupError:
        raise ProfileError("Unknown encoding") from None
    report["issues"] = {kind: {"count": count, "samples": samples[kind]} for kind, count in sorted(issue_counts.items())}
    report["sample_limit_per_issue"] = sample_limit
    report["notes"] = ["Source values remain text; no changes or business calculations were made.",
                       "Duplicate keys are exact text matches; conflicts need human review.",
                       "Numeric columns accept finite Decimal syntax only; currency symbols, grouping separators and percent suffixes need an explicit business conversion.",
                       "Formula-like cells are leads for review, not confirmed errors. Values are omitted from samples."]
    return report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    p.add_argument("--encoding", default="utf-8-sig")
    p.add_argument("--delimiter", choices=(",", ";", "tab"), default=",")
    p.add_argument("--key", action="append", help="Repeat for composite key columns (exact header text)")
    p.add_argument("--numeric", action="append", help="Repeat for numeric columns; no implicit currency/date conversion")
    p.add_argument("--max-rows", type=int, default=100000)
    p.add_argument("--out", type=Path)
    p.add_argument("--force", action="store_true")
    args = p.parse_args(argv)
    if args.max_rows < 1:
        p.error("max-rows must be positive")
    if args.out and (args.input.resolve() == args.out.resolve() or
                     (args.input.exists() and args.out.exists() and args.input.samefile(args.out))):
        p.error("report path cannot be the source file")
    if args.out and args.out.exists() and not args.force:
        p.error("output already exists; choose another path or use --force")
    try:
        report = profile_csv(args.input, encoding=args.encoding, delimiter="\t" if args.delimiter == "tab" else args.delimiter,
                             keys=args.key, numeric=args.numeric, max_rows=args.max_rows)
        body = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("w" if args.force else "x", encoding="utf-8", newline="\n") as output:
                output.write(body)
        else:
            print(body, end="")
        return 2 if report["partial"] else 0
    except (ProfileError, OSError) as error:
        message = str(error) if isinstance(error, ProfileError) else type(error).__name__
        print("CSV profile failed: " + message, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
