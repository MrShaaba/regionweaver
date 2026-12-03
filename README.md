# RegionWeaver

An offline workload-placement studio. Define capacity, replica isolation, allowed regions and latency constraints; inspect the lowest-cost assignment found by a bounded C++17 search. Fictional provider names, jurisdiction labels, rates and latency values are used throughout the examples.

## Run

Requires a C++17 compiler (`c++`, GCC or Clang) and Python 3.10 or later. There are no package dependencies, downloads, CDN assets, AI models, API keys or cloud connections.

```sh
./run.sh
```

Open **http://localhost:4334**. `PORT=4400 ./run.sh` selects another port. The server binds only to `127.0.0.1`. Linux and macOS are supported by the source; the observed checks below were performed on macOS. Windows requires a compatible shell/compiler environment and has not been tested.

`run.sh` compiles the native solver into `build/solver`, then starts the Python HTTP bridge. A compiler must already be available on an offline machine. The application uses only same-origin local HTTP. Standard library runtime and compiler packages are not bundled here; a macOS binary is not a Linux binary.

## Workbench

- Choose the balanced scenario, a capacity conflict or a latency conflict.
- Edit workload demand, replica count and allowed region IDs.
- Edit regional capacity, price in cents per capacity unit per modeled period, fault domains and jurisdiction labels.
- Edit dependency latency limits and the symmetric latency matrix.
- Run **Find placement**. Review assigned replicas, capacity consumption, modeled cost, search status and conflict explanation.
- Save/open a complete JSON scenario and export a result with its inputs. Changes invalidate the old result and disable its export.
- The JSON editor permits adding/removing regions, workloads and dependencies. Structural inputs are validated again by the server and native engine.

The initial balanced fixture's proven optimum is **895 cents per modeled period**: checkout and accounts each use both northern fault domains, while analytics uses coast-a. A monthly or hourly meaning must be supplied by the user; the application does not assume one.

## Constraint and objective contract

Each workload has an integer demand and 1–3 replicas. Every replica consumes the full demand in one allowed region. Replicas of the same workload must use distinct fault-domain identifiers. Region capacity is shared across all workloads and their replicas.

For a dependency, **every pair of replicas across both workloads** must satisfy the given latency maximum. This deliberately conservative all-to-all rule is different from nearest-replica routing. Same-region latency is zero. Latency is static and symmetric.

The objective is the sum of `demand × unit_cost_cents` over all assigned replicas. Costs and capacities are integers. No currency conversion, discount, transfer cost, reliability probability or network routing optimization is included.

Jurisdiction is a display label. The explicit `allowed_regions` list is the enforced location constraint. This tool **does not determine legal compliance**, sovereignty or real provider suitability. It is not linked to AWS or any other cloud inventory.

## Search results

The engine enumerates allowed region combinations with distinct fault domains, sorts candidates by cost, then searches with shared-capacity and dependency pruning. A suffix lower bound sums cheapest local workload choices while ignoring interactions. The result contains that bound as a coarse reference, not as the cost of a feasible placement.

- `optimal`: a placement exists and the bounded model was completely resolved; its cost is minimal for these inputs.
- `infeasible`: the model was fully searched, or a workload had no possible local combination. No complete placement exists under these constraints.
- `feasible_limit`: a valid assignment exists, but the node/time limit prevented an optimality conclusion.
- `unknown_limit`: no assignment was found before the limit; feasibility remains unknown.

Limits: 1–8 regions, 1–8 workloads, at most 28 dependencies, 1–3 replicas, and at most 300,000 visited search nodes. The native engine also stops after approximately two seconds of search; the Python subprocess has a five-second outer timeout. At most two solves run concurrently. A conflict explanation is not a minimal unsatisfiable core.

## Verify

```sh
./test.sh
```

Eight test cases cover the known optimum and replica accounting; capacity/latency conflicts; fault-domain and allowlist gaps; both limited-search statuses; 50 independently brute-forced randomized models; strict JSON rejection; and malformed native protocol input. Testing is local and synthetic. The output status is an algorithmic statement about supplied inputs, not evidence of real infrastructure resilience.

## Files

- `src/solver.cpp`: C++17 bounded exact search and TSV protocol checks.
- `engine.py`: strict JSON validation, native subprocess invocation and result explanation.
- `server.py`: loopback-only Python stdlib HTTP server with bounded requests and solver concurrency.
- `web/`: dependency-free HTML, CSS and JavaScript interface.
- `examples/`: original synthetic scenarios.
- `tests/test_engine.py`: independent correctness checks.

This personal prototype does not establish legal compliance and has not been validated for production deployment.

## License

MIT. See `LICENSE`.
