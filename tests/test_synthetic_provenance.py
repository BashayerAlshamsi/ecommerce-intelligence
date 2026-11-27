"""Check provenance/schema consistency without ever running the generator."""
import hashlib
import json
import pandas as pd
from src.data_understanding import ROOT
from scripts.verify_synthetic_dataset import inspect_generator


def test_static_inspection_does_not_execute_source(tmp_path):
    source=(ROOT/'scripts/generate_dirty_ecommerce.py').read_text()
    specimen=tmp_path/'generator_with_side_effect.py'
    specimen.write_text(source+'\nraise RuntimeError("Generator must not execute during inspection")\n')
    inspected=inspect_generator(specimen)
    assert len(inspected['schema'])==24 and inspected['defaults']['n_rows']==250000


def test_generator_and_dictionary_remain_consistent():
    source=ROOT/'scripts/generate_dirty_ecommerce.py'
    inspected=inspect_generator(source)
    dictionary=pd.read_csv(ROOT/'docs/data_dictionary.csv')
    assert dictionary.column.tolist()==inspected['schema']
    assert dictionary.origin.str.startswith('Synthetic;').all()
    assert dictionary.generator_base_rule.notna().all()
    assert dictionary.intentional_quality_issues.notna().all()
    report=json.loads((ROOT/'outputs/data_quality/generator_consistency.json').read_text())
    assert report['generator_sha256']==hashlib.sha256(source.read_bytes()).hexdigest()
    assert report['status']=='STRUCTURALLY_CONSISTENT' and all(report['checks'].values())
    context=json.loads((ROOT/'outputs/metrics/ui_context.json').read_text())
    assert {k:sorted(v) for k,v in inspected['CATEGORIES'].items()}==context['product_category_mapping']
