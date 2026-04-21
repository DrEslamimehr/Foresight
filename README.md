# Foresight

**A Directed Execution Framework for Uncovering Rare-Event Failures in Autonomous Decision Pipelines**

![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![CARLA 0.9.14](https://img.shields.io/badge/CARLA-0.9.14-orange)

Foresight is a testing framework that combines concrete execution with symbolic analysis (directed execution) to systematically explore the input space of autonomous driving pipelines and uncover safety-critical failures that traditional testing methods miss.

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌────────────────┐
│  Test Driver │────▶│  CARLA Simulator │────▶│ System Under   │
│  (Python)    │     │                  │     │ Test (C++)     │
└──────┬───────┘     └──────────────────┘     └───────┬────────┘
       │                                              │
       │         ┌──────────────────┐                 │ path.trace
       │         │  Task Queue      │                 │
       │◀────────│  (Redis)         │◀────────────────┘
       │         └──────────────────┘
       │
       ▼
┌──────────────┐     ┌────────────────┐
│  Symbolic    │────▶│ Constraint     │
│  Executor    │     │ Solver (Z3)    │
│  (KLEE)      │     └────────────────┘
└──────────────┘
```

## Quick Start

### Prerequisites

- Docker & Docker Compose
- NVIDIA GPU with drivers (for CARLA)
- At least 16GB RAM

### 1. Clone and Build

```bash
git clone https://github.com/your-org/foresight.git
cd foresight
docker-compose build
```

### 2. Start Services

```bash
docker-compose up -d carla redis
# Wait for CARLA to initialize (~30 seconds)
sleep 30
docker-compose up testdriver
```

### 3. Run Foresight

```bash
# Inside the testdriver container, or locally:
python -m foresight.run \
    --config config/default.yaml \
    --scenario pedestrian_crossing \
    --timeout 7200
```

### 4. View Results

Failure reports are saved as JSON in `output/failures/`:

```bash
ls output/failures/
cat output/failures/failure_0001.json
```

## Local Development (Without Docker)

```bash
# Create virtual environment
python3.9 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Run tests
pytest tests/ -v

# List available scenarios
python -m foresight.run --list-scenarios

# Build sample C++ pipeline (optional)
cd sample_pipeline && mkdir build && cd build && cmake .. && make -j$(nproc)
```

## Configuration

Edit `config/default.yaml`:

```yaml
foresight:
  alpha: 0.3          # Path depth weight
  beta: 0.3           # Coverage novelty weight
  gamma: 0.4          # Safety proximity weight
  timeout: 7200       # Time budget in seconds
  max_iterations: 10000

carla:
  host: localhost
  port: 2000

redis:
  host: localhost
  port: 6379

solver:
  backend: z3
  timeout: 60
```

## Project Structure

```
foresight/
├── config/                  # Configuration files
│   ├── default.yaml
│   └── seeds/               # Seed scenario files
├── docker/                  # Dockerfiles
├── foresight/               # Main Python package
│   ├── core/                # Directed execution algorithm
│   │   ├── directed_execution.py   # Algorithm 1 implementation
│   │   ├── path_constraint.py      # Path constraint representation
│   │   ├── priority_queue.py       # SELECTNEXT with α,β,γ weights
│   │   └── safety_predicate.py     # Safety predicate Φ
│   ├── executor/            # Concrete & symbolic executors
│   │   ├── concrete_executor.py    # EXECUTECONCRETE
│   │   ├── symbolic_executor.py    # KLEE wrapper
│   │   └── constraint_solver.py    # Z3 SMTSOLVE
│   ├── carla_interface/     # CARLA simulator integration
│   │   ├── simulator.py
│   │   ├── scenario_loader.py
│   │   └── monitor.py
│   ├── pipeline/            # Sample AV pipeline (Python)
│   │   ├── perception.py
│   │   ├── planner.py
│   │   ├── controller.py
│   │   └── pipeline.py
│   ├── queue/               # Redis task queue
│   ├── reporting/           # JSON failure reporting
│   └── utils/               # Configuration, logging
├── sample_pipeline/         # Sample C++ AV pipeline
│   ├── CMakeLists.txt
│   └── src/
├── scripts/                 # Shell scripts
├── tests/                   # Unit tests
└── output/                  # Generated results (gitignored)
```

## How It Works (Algorithm 1)

```
Require: Program P, safety predicate Φ, seed input I₀
1: Q ← {I₀}; V ← ∅
2: while Q ≠ ∅ do
3:     I ← SELECTNEXT(Q)           // Priority queue with α,β,γ
4:     (τ, pc) ← EXECUTECONCRETE(P, I)  // Run in CARLA
5:     if pc ∈ V then continue     // Skip visited paths
6:     V ← V ∪ {pc}
7:     if ¬Φ(τ) then return (I, τ) // Failure found!
8:     for j = 1 to |pc| do
9:         pc' ← c₁ ∧ ... ∧ c_{j-1} ∧ ¬cⱼ  // Negate constraint
10:        σ ← SMTSOLVE(pc')       // Z3 solver
11:        if σ ≠ UNSAT then
12:            I' ← GENERATEINPUT(σ)
13:            Q ← Q ∪ {I'}
14: return ∅
```

## SafeBench Scenarios

| # | Scenario | Description |
|---|----------|-------------|
| 1 | Straight Obstacle | Obstacle on straight road |
| 2 | Left Turn | Left turn at intersection |
| 3 | Right Turn | Right turn at intersection |
| 4 | Pedestrian Crossing | Pedestrian crossing the road |
| 5 | Jaywalking Pedestrian | Pedestrian from behind parked car |
| 6 | Sudden Obstacle | Obstacle appearing suddenly |
| 7 | Lane Change Cut-in | Vehicle cuts in from adjacent lane |
| 8 | Following Lead Vehicle | Lead vehicle suddenly brakes |
| 9 | Highway Merge | Merging with traffic |
| 10 | Construction Zone | Road with construction zone |

## Failure Report Format (JSON)

```json
{
  "failure_id": "failure_0001",
  "timestamp": "2025-01-15T10:30:00Z",
  "iteration": 42,
  "elapsed_time_seconds": 123.45,
  "input_data": { ... },
  "trace_summary": { ... },
  "path_constraint": { ... },
  "violations": [
    {
      "violation_type": "collision",
      "timestep": 150,
      "severity": 0.85,
      "details": { "other_actor": "walker.pedestrian.0001", "intensity": 85.0 }
    }
  ]
}
```

## Citation

```bibtex
@inproceedings{foresight2025,
  title={Foresight: A Directed Execution Framework for Uncovering
         Rare-Event Failures in Autonomous Decision Pipelines},
  year={2025}
}
```

## License

MIT License. See [LICENSE](LICENSE).
