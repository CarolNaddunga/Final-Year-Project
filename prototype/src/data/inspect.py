"""Read-only dataset profiling; never infers ground-truth labels."""
import argparse
import csv
import json
from pathlib import Path
import sys

# Direct script execution puts this directory ahead of the standard library.
if __name__ == "__main__" and not __package__:
    script_dir = Path(__file__).resolve().parent
    sys.path[:] = [entry for entry in sys.path if Path(entry).resolve() != script_dir]

import pandas as pd


class InspectionError(ValueError):
    """An input cannot be inspected safely or unambiguously."""


def inspect_dataset(path, label=None, sample_rows=3):
    path = Path(path)
    if not path.is_file():
        raise InspectionError(f"File not found: {path}")
    if sample_rows < 0 or sample_rows > 20:
        raise InspectionError("sample_rows must be between 0 and 20")
    suffix = path.suffix.lower()
    metadata = None
    try:
        if suffix == '.csv':
            with path.open(encoding='utf-8-sig', newline='') as stream:
                header = next(csv.reader(stream), [])
            if len(header) != len(set(header)):
                raise InspectionError('Column names must be unique')
            # Preserve identifiers and NA-like strings; blank fields alone are missing.
            frame = pd.read_csv(path, dtype='string', keep_default_na=False, na_values=[''])
        elif suffix == '.parquet':
            frame = pd.read_parquet(path)
        elif suffix == '.json':
            content = json.loads(path.read_text(encoding='utf-8'))
            if isinstance(content, list) and all(isinstance(x, dict) for x in content):
                frame = pd.DataFrame(content)
            elif isinstance(content, dict):
                metadata = content
                frame = pd.DataFrame()
            else:
                raise InspectionError('JSON must be a metadata object or a list of record objects')
        else:
            raise InspectionError('Unsupported file type. Use .csv, .parquet or .json')
    except InspectionError:
        raise
    except Exception as exc:
        raise InspectionError(f"Cannot read {path.name}: {exc}") from exc
    if metadata is not None:
        if label is not None:
            raise InspectionError('Metadata JSON has no row labels; provide a record table')
        return {'source': str(path.resolve()), 'kind': 'metadata',
                'keys': {k: type(v).__name__ for k, v in metadata.items()},
                'note': 'Metadata only; nested collections are not assumed to be events.'}
    if not frame.columns.is_unique:
        raise InspectionError('Column names must be unique')
    if label is not None and label not in frame.columns:
        raise InspectionError(f"Explicit label column {label!r} was not found")
    columns = [str(c) for c in frame.columns]
    hints = {
        'timestamps': [c for c in columns if any(t in c.lower() for t in ('time', 'date'))],
        'identifiers': [c for c in columns if c.lower() == 'id' or c.lower().endswith('_id')],
        'labels': [c for c in columns if any(t in c.lower() for t in ('label', 'class', 'anomaly', 'target'))],
    }
    counts = None
    if label is not None:
        if frame[label].dropna().map(lambda value: isinstance(value, (dict, list))).any():
            raise InspectionError('Label values must be scalar, not objects or arrays')
        counts = [{'value': k, 'count': int(v)}
                  for k, v in frame[label].dropna().value_counts().items()]
    # pandas JSON serialization handles timestamps and nulls consistently.
    samples = json.loads(frame.head(sample_rows).to_json(orient='records', date_format='iso'))
    result = {'source': str(path.resolve()), 'kind': 'table', 'rows': len(frame),
              'columns': columns, 'dtypes': {str(k): str(v) for k, v in frame.dtypes.items()},
              'missing': {str(k): int(v) for k, v in frame.isna().sum().items()},
              'candidate_fields': hints, 'sample_rows': samples,
              'explicit_label': label, 'class_counts': counts,
              'label_missing': int(frame[label].isna().sum()) if label is not None else None,
              'note': 'Candidates are name-based hints, not validated field meanings. CSV values are preserved as strings. No suitability decision is automatic.'}
    return json.loads(json.dumps(result, default=str))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--label', help='Explicit ground-truth column; never inferred')
    parser.add_argument('--sample-rows', type=int, default=3, help='0–20; use 0 to omit sample values')
    args = parser.parse_args(argv)
    try:
        report = inspect_dataset(args.path, args.label, args.sample_rows)
    except InspectionError as exc:
        print(f'Error: {exc}', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
