"""Build local e determinístico do Datatran; não baixa nem altera as fontes."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

UFS=set('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())
REQUIRED={'id','data_inversa','uf','br','pessoas','mortos','feridos','veiculos','latitude','longitude'}
SOURCE='https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf'


def nonnegative_int(value):
    n=int(value)
    if n<0:
        raise ValueError('Contagem negativa')
    return n


def build(paths):
    totals=Counter(); issues=Counter(); sources=[]; seen={}; samples=[]
    groups=defaultdict(lambda:[0,0,0,0,0])
    for path in map(Path,paths):
        raw=path.read_bytes()
        sha=hashlib.sha256(raw).hexdigest()
        local=Counter(); dates=[]
        with path.open(encoding='latin-1',newline='') as handle:
            reader=csv.DictReader(handle,delimiter=';')
            if not REQUIRED.issubset(reader.fieldnames or []):
                raise ValueError(f'{path.name}: colunas obrigatórias ausentes: {sorted(REQUIRED-set(reader.fieldnames or []))}')
            for line,row in enumerate(reader,2):
                totals['read']+=1; local['read']+=1
                try:
                    if not row['id'].isdigit():
                        raise ValueError('Identificador fora do formato inteiro esperado')
                    identifier=str(nonnegative_int(row['id']))
                    when=date.fromisoformat(row['data_inversa'])
                    if row['uf'] not in UFS:
                        raise ValueError('UF inválida')
                    people,deaths,injured,vehicles=[nonnegative_int(row[k]) for k in ['pessoas','mortos','feridos','veiculos']]
                    if deaths+injured>people:
                        raise ValueError('Vítimas excedem pessoas')
                    content=hashlib.sha256(json.dumps(row,sort_keys=True,ensure_ascii=False).encode()).digest()
                    if identifier in seen:
                        if seen[identifier]!=content:
                            raise ValueError('ID repetido com conteúdo divergente')
                        issues['duplicate']+=1;totals['rejected']+=1;local['rejected']+=1
                        continue
                    seen[identifier]=content
                except (ValueError,TypeError) as exc:
                    issues['invalid']+=1;totals['rejected']+=1;local['rejected']+=1
                    if len(samples)<20:
                        samples.append({'source':path.name,'line':line,'reason':str(exc)})
                    continue
                br=row['br'].strip()
                try:
                    number=float(br.replace(',','.'))
                    if not number.is_integer() or not 1<=number<=999:
                        raise ValueError()
                    br=f'{int(number):03}'
                except (ValueError,OverflowError):
                    br='Não informada';issues['missing_road']+=1
                geo_missing=0
                try:
                    lat=float(row['latitude'].replace(',','.'));lon=float(row['longitude'].replace(',','.'))
                    if not (-90<=lat<=90 and -180<=lon<=180) or (lat==0 and lon==0):
                        raise ValueError()
                except (ValueError,TypeError):
                    geo_missing=1;issues['invalid_coordinate']+=1
                key=(when.year,when.month,row['uf'],br)
                bucket=groups[key]
                for i,value in enumerate([1,deaths,injured,vehicles,geo_missing]):
                    bucket[i]+=value
                totals['accepted']+=1;local['accepted']+=1
                totals['deaths']+=deaths;totals['injured']+=injured;dates.append(when)
        sources.append({'file':path.name,'sha256':sha,**local,'start':str(min(dates)) if dates else None,'end':str(max(dates)) if dates else None})
    records=[list(key)+value for key,value in sorted(groups.items())]
    assert totals['read']==totals['accepted']+totals['rejected']
    assert sum(r[4] for r in records)==totals['accepted']
    assert sum(r[5] for r in records)==totals['deaths']
    return {'schema_version':1,'source_url':SOURCE,'sources':sources,'totals':dict(totals),'issues':dict(issues),'rejected_samples':samples,
        'columns':['year','month','uf','br','incidents','deaths','injured','vehicles','invalid_coordinates'],'records':records}


def main():
    root=Path(__file__).resolve().parents[1]
    parser=argparse.ArgumentParser()
    parser.add_argument('--sources',nargs='+',type=Path,default=[root/'datatran2024.csv',root/'datatran2025_atualizada.csv'])
    parser.add_argument('--output',type=Path,default=root/'docs/data/datatran.json')
    args=parser.parse_args()
    result=build(args.sources)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    print(json.dumps({'sources':result['sources'],'totals':result['totals'],'issues':result['issues'],'groups':len(result['records'])},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
