"""Strict JSON boundary for the bounded C++17 placement engine."""
import json, re, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent

def integer(v, lo, hi, name):
    if type(v) is not int or not lo <= v <= hi:
        raise ValueError(f'{name} must be an integer from {lo} to {hi}')
    return v

def ident(v, name):
    if not isinstance(v, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', v):
        raise ValueError(f'{name} must use 1–40 letters, digits, underscores or hyphens')
    return v

def exact(obj, keys, name):
    if not isinstance(obj, dict) or set(obj) != set(keys):
        raise ValueError(f'{name} must have exactly: {", ".join(keys)}')

def normalize(s):
    exact(s, ['regions','workloads','latency_ms','dependencies','node_budget'], 'scenario')
    rs, ws, edges = s['regions'], s['workloads'], s['dependencies']
    if not isinstance(rs,list) or not 1 <= len(rs) <= 8: raise ValueError('Use 1–8 regions')
    if not isinstance(ws,list) or not 1 <= len(ws) <= 8: raise ValueError('Use 1–8 workloads')
    if not isinstance(edges,list) or len(edges)>28: raise ValueError('Use at most 28 dependencies')
    budget=integer(s['node_budget'],1,300000,'node_budget')
    rows=[f'RW1\t{len(rs)}\t{len(ws)}\t{len(edges)}\t{budget}']
    regions={}; works={}
    for i,r in enumerate(rs):
        exact(r,['id','label','jurisdiction','fault_domain','capacity','unit_cost_cents'],'region')
        rid=ident(r['id'],'region id')
        if rid in regions: raise ValueError('Duplicate region id')
        regions[rid]=i
        for field in ['label','jurisdiction']:
            if not isinstance(r[field],str) or not 1<=len(r[field])<=80: raise ValueError(f'Invalid {field}')
        domain=ident(r['fault_domain'],'fault domain')
        cap=integer(r['capacity'],1,100000,'capacity');cost=integer(r['unit_cost_cents'],0,1000000,'unit cost')
        rows.append(f'R\t{rid}\t{domain}\t{cap}\t{cost}')
    for i,w in enumerate(ws):
        exact(w,['id','demand','replicas','allowed_regions'],'workload')
        wid=ident(w['id'],'workload id')
        if wid in works: raise ValueError('Duplicate workload id')
        works[wid]=i
        demand=integer(w['demand'],1,100000,'demand'); replicas=integer(w['replicas'],1,3,'replicas')
        allowed=w['allowed_regions']
        if not isinstance(allowed,list) or not allowed or any(not isinstance(a,str) or a not in regions for a in allowed) or len(set(allowed))!=len(allowed): raise ValueError('Allowed regions must be unique known IDs')
        rows.append(f'W\t{wid}\t{demand}\t{replicas}\t{len(allowed)}\t'+','.join(str(regions[a]) for a in allowed))
    matrix=s['latency_ms']
    if not isinstance(matrix,list) or len(matrix)!=len(rs): raise ValueError('Latency matrix size must match regions')
    for i,row in enumerate(matrix):
        if not isinstance(row,list) or len(row)!=len(rs):raise ValueError('Latency matrix must be square')
        for j,v in enumerate(row): integer(v,0,10000,'latency')
        rows.append('L\t'+'\t'.join(map(str,row)))
    for i in range(len(rs)):
        for j in range(len(rs)):
            if matrix[i][j]!=matrix[j][i] or (i==j and matrix[i][j]!=0):raise ValueError('Latency matrix must be symmetric with zero diagonal')
    seen=set()
    for e in edges:
        exact(e,['from','to','max_latency_ms'],'dependency')
        if not isinstance(e['from'],str) or not isinstance(e['to'],str) or e['from'] not in works or e['to'] not in works or e['from']==e['to']:raise ValueError('Dependency endpoints must be different known workloads')
        pair=tuple(sorted((e['from'],e['to'])))
        if pair in seen:raise ValueError('Duplicate dependency')
        seen.add(pair)
        lim=integer(e['max_latency_ms'],0,10000,'latency limit')
        rows.append(f'E\t{works[e["from"]]}\t{works[e["to"]]}\t{lim}')
    return '\n'.join(rows)+'\n'

def solve(s):
    data=normalize(s)
    p=subprocess.run([str(ROOT/'build'/'solver')],input=data,text=True,capture_output=True,timeout=5,check=False)
    if p.returncode:raise ValueError('Engine rejected input: '+p.stderr.strip())
    result=json.loads(p.stdout)
    used={r['id']:0 for r in s['regions']}; demands={w['id']:w['demand'] for w in s['workloads']}
    for a in result['assignments']:
        for region in a['regions']:used[region]+=demands[a['workload']]
    result['utilization']=[{'region':r['id'],'used':used[r['id']],'capacity':r['capacity']} for r in s['regions']]
    if result['status']=='infeasible' and not result['local_gaps']:
        result['local_gaps']=['No complete assignment satisfies all capacity and dependency latency constraints together. This is not a minimal conflicting constraint set.']
    result['assumptions']=['Synthetic capacities, prices, jurisdictions and latency values.','Each replica consumes full demand; replicas use distinct fault domains.','Every pair of replicas across each dependency must meet its latency limit.','Cost is demand × per-unit cents × replicas per modeled period.','Jurisdiction labels are descriptive; allowed_regions is the enforced location constraint. No legal compliance determination.']
    return result
