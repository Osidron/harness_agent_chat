from datetime import date
from itertools import combinations
import math
import re
from uuid import uuid4
from common import load, ROOT
from .models import RenalInput

def normalize(s):
    s = s.casefold()
    found = []
    for key, aliases in load('data/catalog.json').items():
        if any(re.search(r'(?<!\w)' + re.escape(a) + (r'(?:а|у|ом|е)?' if re.search('[а-яё]',a) else '') + r'(?!\w)', s) for a in aliases): found.append(key)
    return found

def calculate(x):
    x = RenalInput.model_validate(x)
    scr = x.creatinine / 88.4 if x.unit == 'umol/L' else x.creatinine
    if not .1 <= scr <= 30: raise ValueError('invalid creatinine range')
    k, alpha = (.7, -.241) if x.sex == 'female' else (.9, -.302)
    value = 142 * min(scr/k, 1)**alpha * max(scr/k, 1)**-1.2 * .9938**x.age * (1.012 if x.sex == 'female' else 1)
    category = next(label for bound, label in [(90,'G1'), (60,'G2'), (45,'G3a'), (30,'G3b'), (15,'G4'), (0,'G5')] if value >= bound)
    return {'egfr_unrounded': value, 'egfr_display': round(value, 2), 'unit': 'мл/мин/1.73 м²', 'category_G': category, 'formula': 'CKD-EPI 2021', 'formula_source': 'https://doi.org/10.1056/NEJMoa2102953', 'creatinine_mg_dl': scr}

def renal_context(args):
    from .models import RenalArgs
    a = RenalArgs.model_validate(args)
    path = load('data/cases.json').get(a.case_id)
    if not path: raise ValueError('case not allowed')
    cutoff = date.fromisoformat(a.as_of)
    case = load(path)
    if not any(t.get('code') == 'synthetic' for t in case.get('meta', {}).get('tag', [])): raise ValueError('synthetic only')
    resources = [e['resource'] for e in case['entry']]
    patients = [r for r in resources if r['resourceType'] == 'Patient' and r['id'] == a.case_id]
    if len(patients) != 1: raise ValueError('patient mismatch')
    p = patients[0]
    subject = 'Patient/' + a.case_id
    drugs = []
    for r in resources:
        if r['resourceType'] == 'MedicationStatement' and r.get('status') == 'active' and r.get('subject', {}).get('reference') == subject:
            name = r.get('medication', {}).get('concept', {}).get('text', '') or r.get('medicationCodeableConcept', {}).get('text', '')
            drugs.append({'ref': 'MedicationStatement/' + r['id'], 'drug_ids': normalize(name), 'source_text': name, 'dosage': r.get('dosage', [])})
    base = {'result_id': uuid4().hex, 'run_id': a.run_id, 'case_id': a.case_id, 'as_of': a.as_of, 'medications': drugs, 'drug_ids': sorted({x for d in drugs for x in d['drug_ids']}), 'limitations': 'Расчет для взрослых при стабильном креатинине; неприменим при ОПП, беременности и диализе. Категория G не является диагнозом ХБП. По разовому результату диагноз не устанавливается.'}
    labs = []
    for r in resources:
        if r['resourceType'] != 'Observation' or r.get('subject', {}).get('reference') != subject or r.get('status') not in {'final', 'amended', 'corrected'}: continue
        codes = r.get('code', {}).get('coding', [])
        if not any(c.get('system') in {'LOINC', 'http://loinc.org'} and c.get('code') == '2160-0' for c in codes): continue
        d = r.get('effectiveDateTime', '')[:10]
        if not d or date.fromisoformat(d) > cutoff: continue
        q = r.get('valueQuantity', {})
        value, unit = q.get('value'), q.get('unit')
        if unit not in {'umol/L', 'mg/dL'} or type(value) not in {int, float} or not math.isfinite(value): raise ValueError('invalid lab units/value')
        labs.append({'date': d, 'value': float(value), 'unit': unit, 'ref': 'Observation/' + r['id'], 'codes': codes})
    if not labs: return dict(base, calculation_status='missing_creatinine', missing=['креатинин с единицами и датой'])
    latest = max(x['date'] for x in labs)
    labs = [x for x in labs if x['date'] == latest]
    unique = {round(x['value'] / 88.4 if x['unit'] == 'umol/L' else x['value'], 6) for x in labs}
    if len(unique) != 1: return dict(base, calculation_status='ambiguous_creatinine', missing=['однозначный последний анализ'])
    if not p.get('birthDate') or p.get('gender') not in {'female', 'male'}: return dict(base, calculation_status='missing_demographics', missing=['возраст и пол для формулы'])
    born = date.fromisoformat(p['birthDate'])
    age = cutoff.year - born.year - ((cutoff.month, cutoff.day) < (born.month, born.day))
    lab = labs[0]
    calc = calculate({'age': age, 'sex': p['gender'], 'creatinine': lab['value'], 'unit': lab['unit']})
    return dict(base, calculation_status='calculated', age=age, sex=p['gender'], input_refs={'age': 'Patient/' + a.case_id + '/age_at_as_of', 'creatinine': [x['ref'] for x in labs]}, lab=lab, duplicate_count=len(labs)-1, **calc)

def medication_rules(args, renal_results):
    from .models import RulesArgs
    a = RulesArgs.model_validate(args)
    if a.renal_result_id:
        renal = renal_results.get(a.renal_result_id)
        if not renal or renal['run_id'] != a.run_id: raise ValueError('foreign renal result')
    catalog = load('data/catalog.json')
    if any(d not in catalog for d in a.drug_ids): raise ValueError('unrecognized ingredient')
    rows = load('data/rules.json')
    if a.ids:
        rows = [r for r in rows if any(i in {r['id'], r.get('table_id'), r.get('row_id'), *[x['row_id'] for x in r.get('rows',[])]} for i in a.ids)]
    rows = [r for r in rows if set(r['drug_ids']) & set(a.drug_ids) and r['status'] == 'active']
    records = []
    for r in rows:
        # Explicit named ingredient mentions only. No expansion from an ingredient to a class.
        scoped = re.sub(r'\(other than [^)]+\)', '', r['text'], flags=re.I)
        named = set(normalize(scoped)) | set(r['drug_ids'])
        facts=[{'literal':m.group(),'value':float(m.group()),'start':m.start(),'end':m.end(),'source_chunk_id':r['id']} for m in re.finditer(r'(?<!\w)\d+(?:\.\d+)?',r['text'])]
        records.append(dict(r, mentioned_drug_ids=sorted(named), source_facts={'exact_source_text': r['text'],'numeric_literals':facts}, provenance={'source_chunk_ids': r['source_chunk_ids'], 'source_version': r['source_version'], 'source_url': r['source_url']}))
    pairs = [list(p) for p in combinations(sorted(set(a.drug_ids)), 2)]
    covered = [p for p in pairs if any(r['type'] == 'interaction' and set(p) <= set(r['mentioned_drug_ids']) for r in records)]
    return {'result_id': uuid4().hex, 'run_id': a.run_id, 'records': records, 'coverage': covered, 'uncovered_pairs': [p for p in pairs if p not in covered], 'codes': 'not_available', 'corpus_version': load('release.yaml')['corpus_version']}
