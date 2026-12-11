"""Fail-closed local preflight and transactional stage sequencing (no bpy)."""
from math import isfinite


def preflight(audit, contacts):
    failures=[]; warnings=[]
    def check(ok, message):
        if not ok: failures.append(message)
    check(audit.get('local_pass') is True, 'Malla: revisar presupuesto, UV, cierre y orientación')
    check(contacts.get('complete_within_scope') is True, 'Escaneo de contactos incompleto')
    check(contacts.get('degenerate_skipped') == 0, 'Triángulos degenerados o sin comprobación')
    counts=contacts.get('classified_counts',{})
    keys=('same_shell_transverse','between_shells_transverse','same_shell_other','between_shells_other')
    valid=all(type(counts.get(k)) is int and counts[k]>=0 for k in keys)
    check(valid, 'Clasificación de contactos inválida o incompleta')
    if valid:
        check(sum(counts[k] for k in keys)==contacts.get('contact_pairs'), 'Conteo de contactos inconsistente')
        check(counts[keys[0]]==0, 'Cruces transversales dentro de una pieza')
        check(counts[keys[1]]==0, 'Cruces transversales entre piezas')
        if counts[keys[2]] or counts[keys[3]]: warnings.append('Otros contactos requieren inspección visual')
    return {'accepted':not failures,'failures':failures,'warnings':warnings,'official_validation':False}


def validate_weights(rows, allowed, tolerance=1e-5):
    if not rows or not allowed: raise ValueError('Sin vértices o huesos deformadores')
    max_inf=0; max_error=0.
    for i,row in enumerate(rows):
        if not row or len(row)>4 or any(name not in allowed or not isfinite(w) or w<=0 or w>1 for name,w in row.items()):
            raise ValueError(f'Pesos inválidos en vértice {i}')
        err=abs(sum(row.values())-1)
        if err>tolerance: raise ValueError(f'Pesos sin normalizar en vértice {i}')
        max_error=max(max_error,err);max_inf=max(max_inf,len(row))
    return {'vertices':len(rows),'max_influences':max_inf,'max_normalization_error':max_error}


def run_stages(stages, rollback, report):
    """Stop at first failure; rollback once, retain diagnostic stage log."""
    report['stages']=[];report['status']='RUNNING';report['official_validation']=False
    try:
        for name,fn in stages:
            entry={'name':name,'status':'RUNNING'};report['stages'].append(entry)
            try: entry['result']=fn();entry['status']='PASS_LOCAL'
            except Exception as exc:
                entry['status']='FAILED';entry['error']=str(exc) or type(exc).__name__;raise
    except Exception as exc:
        report['status']='REJECTED';report['error']=str(exc) or type(exc).__name__
        try: rollback();report['rollback']='COMPLETE'
        except Exception as rollback_exc:
            report['rollback']='FAILED';report['rollback_error']=str(rollback_exc)
        return False
    report['status']='CANDIDATE_REVIEW';return True
