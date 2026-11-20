"""All fixtures here are SYNTHETIC software-test data, not research observations."""
import json
import pandas as pd
import pytest
from src.data.inspect import InspectionError, inspect_dataset, main


@pytest.fixture
def csv_file(tmp_path):
    p = tmp_path / 'synthetic.csv'
    p.write_text('request_id,timestamp,label,value\n001,2026-01-01,normal,\n002,2026-01-02,abnormal,NA\n003,2026-01-03,,4\n')
    return p


def test_csv_preserves_ids_and_does_not_infer_labels(csv_file):
    r = inspect_dataset(csv_file)
    assert r['rows'] == 3
    assert r['sample_rows'][0]['request_id'] == '001'
    assert r['sample_rows'][1]['value'] == 'NA'
    assert r['missing']['value'] == 1
    assert r['class_counts'] is None
    assert r['candidate_fields']['labels'] == ['label']


def test_explicit_labels(csv_file):
    r = inspect_dataset(csv_file, label='label', sample_rows=0)
    assert r['class_counts'] == [{'value': 'normal', 'count': 1}, {'value': 'abnormal', 'count': 1}]
    assert r['label_missing'] == 1
    assert r['sample_rows'] == []


def test_missing_label(csv_file):
    with pytest.raises(InspectionError, match='not found'):
        inspect_dataset(csv_file, label='invented')


def test_parquet(tmp_path):
    p = tmp_path / 'synthetic.parquet'
    pd.DataFrame({'request_id': ['001', '002'], 'value': [1., None]}).to_parquet(p)
    r = inspect_dataset(p)
    assert r['rows'] == 2
    assert r['missing']['value'] == 1
    assert r['sample_rows'][1]['value'] is None


def test_metadata_not_flattened(tmp_path):
    p = tmp_path / 'synthetic.json'
    p.write_text(json.dumps({'events': [{'label': 'normal'}], 'source': 'synthetic'}))
    r = inspect_dataset(p)
    assert r['kind'] == 'metadata'
    assert r['keys']['events'] == 'list'
    with pytest.raises(InspectionError, match='no row labels'):
        inspect_dataset(p, label='label')


def test_json_records(tmp_path):
    p = tmp_path / 'synthetic.json'
    p.write_text('[{"label":"normal","x":1},{"label":"abnormal"}]')
    r = inspect_dataset(p, label='label')
    assert r['rows'] == 2
    assert r['missing']['x'] == 1


@pytest.mark.parametrize('content', ['bad json', '42', '[1,2]'])
def test_invalid_json(tmp_path, content):
    p = tmp_path / 'synthetic.json'
    p.write_text(content)
    with pytest.raises(InspectionError):
        inspect_dataset(p)


def test_missing_file(tmp_path):
    with pytest.raises(InspectionError, match='File not found'):
        inspect_dataset(tmp_path / 'absent.csv')


def test_unsupported_file(tmp_path):
    p = tmp_path / 'synthetic.log'
    p.write_text('synthetic')
    with pytest.raises(InspectionError, match='Unsupported'):
        inspect_dataset(p)


def test_empty_csv(tmp_path):
    p = tmp_path / 'synthetic.csv'
    p.write_text('')
    with pytest.raises(InspectionError, match='Cannot read'):
        inspect_dataset(p)


def test_cli(csv_file, capsys):
    assert main([str(csv_file), '--sample-rows', '0']) == 0
    assert json.loads(capsys.readouterr().out)['rows'] == 3
    assert main([str(csv_file), '--label', 'missing']) == 2
    assert 'Error:' in capsys.readouterr().err


@pytest.mark.parametrize('n', [-1, 21])
def test_sample_bounds(csv_file, n):
    with pytest.raises(InspectionError, match='between'):
        inspect_dataset(csv_file, sample_rows=n)


def test_duplicate_csv_headers(tmp_path):
    p = tmp_path / 'synthetic.csv'
    p.write_text('label,label\na,b\n')
    with pytest.raises(InspectionError, match='unique'):
        inspect_dataset(p)


def test_nested_labels_rejected(tmp_path):
    p = tmp_path / 'synthetic.json'
    p.write_text('[{"label":{"status":"normal"}}]')
    with pytest.raises(InspectionError, match='scalar'):
        inspect_dataset(p, label='label')
