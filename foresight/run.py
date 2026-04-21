"""Foresight — Main Entry Point."""

from __future__ import annotations
import json
import logging
import os
import sys
import time
from typing import Optional

import click

from foresight.utils.config import load_config
from foresight.utils.logging import setup_logging
from foresight.core.directed_execution import DirectedExecutionEngine
from foresight.core.safety_predicate import SafetyPredicate
from foresight.executor.concrete_executor import ConcreteExecutor
from foresight.executor.symbolic_executor import SymbolicExecutor
from foresight.executor.constraint_solver import ConstraintSolver
from foresight.carla_interface.simulator import CarlaSimulator
from foresight.carla_interface.scenario_loader import ScenarioLoader
from foresight.carla_interface.monitor import SafetyMonitor
from foresight.queue.task_queue import RedisTaskQueue
from foresight.reporting.reporter import FailureReporter

logger = logging.getLogger("foresight")


def build_engine(config):
    sim = CarlaSimulator(host=config.carla.host, port=config.carla.port,
                         timeout=config.carla.timeout, sync_mode=config.carla.sync_mode,
                         fixed_delta=config.carla.fixed_delta, town=config.carla.town)
    mon = SafetyMonitor()
    ce = ConcreteExecutor(sim, mon, config.pipeline.binary, config.pipeline.trace_file, config.trace_dir)
    se = SymbolicExecutor(config.klee.binary, config.klee.timeout, config.klee.max_memory, config.klee.output_dir)
    cs = ConstraintSolver(timeout=config.solver.timeout*1000, backend=config.solver.backend)
    sp = SafetyPredicate(config.safety.check_collision, config.safety.check_off_road,
                         config.safety.collision_threshold, config.safety.off_road_threshold)
    rp = FailureReporter(output_dir=config.failure_dir)
    try:
        tq = RedisTaskQueue(config.redis.host, config.redis.port, config.redis.db,
                            config.redis.queue_name, config.redis.visited_set)
        tq.clear()
    except: pass
    return DirectedExecutionEngine(ce, se, cs, sp, rp, config.alpha, config.beta,
                                   config.gamma, config.timeout, config.max_iterations)


@click.command()
@click.option("--config", "config_path", default="config/default.yaml")
@click.option("--scenario", default=None)
@click.option("--timeout", default=None, type=int)
@click.option("--seed", "seed_scenario", default=None)
@click.option("--list-scenarios", is_flag=True)
def main(config_path, scenario, timeout, seed_scenario, list_scenarios):
    """Foresight: Directed Execution for Autonomous System Testing."""
    config = load_config(config_path)
    if timeout: config.timeout = timeout
    if seed_scenario: config.seed_scenario = seed_scenario
    setup_logging(config.log_level, config.log_file, config.log_console)

    loader = ScenarioLoader(seed_dir=config.seed_dir)
    if list_scenarios:
        print("Available scenarios:")
        for s in loader.list_scenarios(): print(f"  - {s}")
        sys.exit(0)

    logger.info("=" * 60)
    logger.info("FORESIGHT — Directed Execution Framework")
    logger.info("=" * 60)

    scenarios = [scenario] if scenario else list(ScenarioLoader("").list_scenarios())[:10]
    engine = build_engine(config)

    seeds = []
    for sc in scenarios:
        try: seeds.append(loader.load_safebench_scenario(sc))
        except Exception as e: logger.warning(f"Failed to load {sc}: {e}")
    if not seeds: seeds = [loader.generate_default_seed()]

    logger.info(f"Starting with {len(seeds)} seed(s), timeout={config.timeout}s")
    logger.info(f"Weights: α={config.alpha}, β={config.beta}, γ={config.gamma}")

    start = time.time()
    try: failures = engine.run(seeds)
    except KeyboardInterrupt: logger.info("Interrupted"); failures = []

    reporter = FailureReporter(output_dir=config.failure_dir)
    summary = reporter.generate_summary(failures)

    logger.info("\n" + "=" * 60)
    logger.info(f"RESULTS: {summary['total_failures']} failures in {time.time()-start:.1f}s")
    logger.info(f"Reports: {config.failure_dir}")
    logger.info("=" * 60)

    stats_path = os.path.join(config.output_dir, "stats.json")
    with open(stats_path, "w") as f: json.dump(engine.get_stats(), f, indent=2)
    return 0 if failures else 1


if __name__ == "__main__":
    sys.exit(main())
