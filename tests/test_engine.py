import copy, itertools, json, random, subprocess, sys, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from engine import solve,normalize

def fixture():return json.loads((ROOT/'examples/balanced.json').read_text())
def oracle(s):
    rs={r['id']:r for r in s['regions']}; idx={r['id']:i for i,r in enumerate(s['regions'])}
    choices=[list(itertools.combinations(w['allowed_regions'],w['replicas'])) for w in s['workloads']]
    answer=None
    for assignment in itertools.product(*choices):
        used={k:0 for k in rs}; cost=0; placement={};valid=True
        for w,combo in zip(s['workloads'],assignment):
            if len({rs[r]['fault_domain'] for r in combo})<w['replicas']:valid=False;break
            placement[w['id']]=combo
            for r in combo:used[r]+=w['demand'];cost+=w['demand']*rs[r]['unit_cost_cents']
        if not valid or any(used[r]>rs[r]['capacity'] for r in rs):continue
        for e in s['dependencies']:
            if any(s['latency_ms'][idx[a]][idx[b]]>e['max_latency_ms'] for a in placement[e['from']] for b in placement[e['to']]):valid=False
        if valid and (answer is None or cost<answer):answer=cost
    return answer

class SolverTests(unittest.TestCase):
    def test_known_optimum_and_replica_accounting(self):
        s=fixture();r=solve(s);self.assertEqual(r['status'],'optimal');self.assertEqual(r['cost_cents'],895)
        self.assertEqual(sum(x['used'] for x in r['utilization']),125)
        self.assertEqual(r['assignments'][1]['regions'],['north-a','north-b'])
    def test_capacity_and_latency_infeasible(self):
        for name in ['capacity-conflict','latency-conflict']:
            s=json.loads((ROOT/'examples'/f'{name}.json').read_text());r=solve(s)
            self.assertEqual(r['status'],'infeasible');self.assertIsNone(r['cost_cents']);self.assertTrue(r['local_gaps'])
    def test_domain_and_allowlist_gap(self):
        s=fixture();s['regions'][1]['fault_domain']='north-a';r=solve(s)
        self.assertEqual(r['status'],'infeasible');self.assertIn('accounts',r['local_gaps'][0])
        s=fixture();s['workloads'][1]['allowed_regions']=['north-a'];self.assertEqual(solve(s)['status'],'infeasible')
    def test_search_limit_is_not_infeasible(self):
        s=fixture();s['node_budget']=1;r=solve(s);self.assertEqual(r['status'],'unknown_limit');self.assertEqual(r['nodes'],1)
    def test_budget_found_solution_is_not_optimal(self):
        s=fixture();s['node_budget']=9;r=solve(s)
        self.assertEqual(r['status'],'feasible_limit');self.assertIsNotNone(r['cost_cents'])
    def test_independent_bruteforce_oracle_50_cases(self):
        rng=random.Random(531)
        for _ in range(50):
            s=fixture();s['regions']=s['regions'][:3];s['latency_ms']=[row[:3] for row in s['latency_ms'][:3]]
            for r in s['regions']:r['capacity']=rng.randint(15,85);r['unit_cost_cents']=rng.randint(0,14)
            for w in s['workloads']:w['demand']=rng.randint(5,35);w['replicas']=rng.randint(1,2);w['allowed_regions']=[r['id'] for r in s['regions'] if rng.random()<.8] or ['north-a']
            s['dependencies'][0]['max_latency_ms']=rng.choice([5,25,100])
            expected=oracle(s);actual=solve(s)
            self.assertEqual(actual['cost_cents'],expected)
            self.assertEqual(actual['status'],'infeasible' if expected is None else 'optimal')
    def test_strict_input_validation(self):
        edits=[lambda s:s.update(node_budget=True),lambda s:s['regions'][0].update(capacity=-1),lambda s:s['workloads'][0].update(allowed_regions=['north-a','north-a']),lambda s:s['workloads'][0].update(allowed_regions=['unknown']),lambda s:s['latency_ms'][0].__setitem__(1,99),lambda s:s['dependencies'][0].update(to='unknown'),lambda s:s.update(unexpected=1),lambda s:s['regions'][0].update(id='bad\tid'),lambda s:s['workloads'][0].update(replicas=4)]
        for edit in edits:
            s=fixture();edit(s)
            with self.assertRaises(ValueError):normalize(s)
    def test_native_engine_rejects_malformed_protocol(self):
        p=subprocess.run([str(ROOT/'build'/'solver')],input='RW1\t2\t2\t0\t100\n',text=True,capture_output=True)
        self.assertEqual(p.returncode,2)
        p=subprocess.run([str(ROOT/'build'/'solver')],input=normalize(fixture())+'extra\n',text=True,capture_output=True)
        self.assertEqual(p.returncode,2)
if __name__=='__main__':unittest.main()
