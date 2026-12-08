import csv
import importlib.util
from pathlib import Path
import pytest

spec=importlib.util.spec_from_file_location('build_dataset',Path(__file__).resolve().parents[1]/'scripts/build_dataset.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


def write(tmp_path,rows):
    path=tmp_path/'dados.csv'
    keys=['id','data_inversa','uf','br','pessoas','mortos','feridos','veiculos','latitude','longitude']
    with path.open('w',encoding='latin-1',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys,delimiter=';');w.writeheader();w.writerows(rows)
    return path


def row(**changes):
    return dict(id='1',data_inversa='2025-01-01',uf='PB',br='230',pessoas='3',mortos='1',feridos='1',veiculos='2',latitude='-7,1',longitude='-35,1')|changes


def test_duplicates_do_not_inflate_totals(tmp_path):
    result=module.build([write(tmp_path,[row(),row()])])
    assert result['totals']=={'read':2,'accepted':1,'deaths':1,'injured':1,'rejected':1}
    assert result['issues']['duplicate']==1


@pytest.mark.parametrize('changes',[{'mortos':'-1'},{'uf':'XX'},{'data_inversa':'2025-02-30'},{'feridos':'4'},{'id':'abc'}])
def test_invalid_rows_are_accounted_for(tmp_path,changes):
    result=module.build([write(tmp_path,[row(**changes)])])
    assert result['totals']['read']==result['totals']['rejected']==1
    assert result['records']==[]


def test_conflicting_id_and_optional_geography(tmp_path):
    result=module.build([write(tmp_path,[row(br='',latitude=''),row(mortos='0')])])
    assert result['totals']['accepted']==1 and result['totals']['rejected']==1
    assert result['issues']['missing_road']==result['issues']['invalid_coordinate']==1
    assert result['records'][0][3]=='Não informada'


def test_rebuild_is_deterministic(tmp_path):
    path=write(tmp_path,[row(),row(id='2',uf='SP',data_inversa='2024-12-31')])
    assert module.build([path])==module.build([path])


def test_missing_schema_is_rejected(tmp_path):
    path=tmp_path/'invalid.csv';path.write_text('id;uf\n1;PB\n',encoding='latin-1')
    with pytest.raises(ValueError,match='colunas obrigatórias'):
        module.build([path])
