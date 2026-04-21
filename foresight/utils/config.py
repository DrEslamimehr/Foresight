"""Configuration loading and validation for Foresight."""

import os
import re
import yaml
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class CarlaConfig:
    host: str = "localhost"
    port: int = 2000
    timeout: int = 30
    sync_mode: bool = True
    fixed_delta: float = 0.05
    town: str = "Town01"
    weather: str = "ClearNoon"


@dataclass
class RedisConfig:
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    queue_name: str = "foresight:inputs"
    visited_set: str = "foresight:visited"


@dataclass
class SolverConfig:
    backend: str = "z3"
    timeout: int = 60
    max_memory: int = 4096


@dataclass
class KleeConfig:
    binary: str = "klee"
    timeout: int = 120
    max_memory: int = 8192
    output_dir: str = "output/klee"


@dataclass
class PipelineConfig:
    binary: str = "sample_pipeline/build/av_pipeline"
    trace_file: str = "output/traces/path.trace"
    instrumented: bool = True


@dataclass
class SafetyConfig:
    check_collision: bool = True
    check_off_road: bool = True
    collision_threshold: float = 0.0
    off_road_threshold: float = 0.5


@dataclass
class ForesightConfig:
    """Top-level configuration for the Foresight framework."""
    alpha: float = 0.3
    beta: float = 0.3
    gamma: float = 0.4
    timeout: int = 7200
    max_iterations: int = 10000
    seed_dir: str = "config/seeds"
    seed_scenario: str = "straight_road"
    output_dir: str = "output"
    failure_dir: str = "output/failures"
    trace_dir: str = "output/traces"
    log_dir: str = "output/logs"
    carla: CarlaConfig = field(default_factory=CarlaConfig)
    redis: RedisConfig = field(default_factory=RedisConfig)
    solver: SolverConfig = field(default_factory=SolverConfig)
    klee: KleeConfig = field(default_factory=KleeConfig)
    pipeline: PipelineConfig = field(default_factory=PipelineConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    log_level: str = "INFO"
    log_file: str = "output/logs/foresight.log"
    log_console: bool = True


def _resolve_env_vars(value):
    """Resolve ${VAR:-default} patterns in config values."""
    if isinstance(value, str):
        pattern = r'\$\{([^}]+)\}'
        def replacer(match):
            expr = match.group(1)
            if ":-" in expr:
                var_name, default = expr.split(":-", 1)
                return os.environ.get(var_name, default)
            return os.environ.get(expr, match.group(0))
        return re.sub(pattern, replacer, value)
    return value


def _resolve_dict(d):
    """Recursively resolve environment variables in a dict."""
    resolved = {}
    for k, v in d.items():
        if isinstance(v, dict):
            resolved[k] = _resolve_dict(v)
        elif isinstance(v, str):
            resolved_val = _resolve_env_vars(v)
            try:
                resolved[k] = int(resolved_val)
            except (ValueError, TypeError):
                resolved[k] = resolved_val
        else:
            resolved[k] = v
    return resolved


def load_config(config_path: str) -> ForesightConfig:
    """Load configuration from a YAML file."""
    with open(config_path, "r") as f:
        raw = yaml.safe_load(f)

    raw = _resolve_dict(raw)
    fg = raw.get("foresight", {})

    config = ForesightConfig(
        alpha=fg.get("alpha", 0.3),
        beta=fg.get("beta", 0.3),
        gamma=fg.get("gamma", 0.4),
        timeout=fg.get("timeout", 7200),
        max_iterations=fg.get("max_iterations", 10000),
        seed_dir=fg.get("seed_dir", "config/seeds"),
        seed_scenario=fg.get("seed_scenario", "straight_road"),
        output_dir=fg.get("output_dir", "output"),
        failure_dir=fg.get("failure_dir", "output/failures"),
        trace_dir=fg.get("trace_dir", "output/traces"),
        log_dir=fg.get("log_dir", "output/logs"),
    )

    carla_raw = raw.get("carla", {})
    config.carla = CarlaConfig(**{k: carla_raw[k] for k in CarlaConfig.__dataclass_fields__ if k in carla_raw})

    redis_raw = raw.get("redis", {})
    config.redis = RedisConfig(**{k: redis_raw[k] for k in RedisConfig.__dataclass_fields__ if k in redis_raw})

    solver_raw = raw.get("solver", {})
    config.solver = SolverConfig(**{k: solver_raw[k] for k in SolverConfig.__dataclass_fields__ if k in solver_raw})

    klee_raw = raw.get("klee", {})
    config.klee = KleeConfig(**{k: klee_raw[k] for k in KleeConfig.__dataclass_fields__ if k in klee_raw})

    pipeline_raw = raw.get("pipeline", {})
    config.pipeline = PipelineConfig(**{k: pipeline_raw[k] for k in PipelineConfig.__dataclass_fields__ if k in pipeline_raw})

    safety_raw = raw.get("safety", {})
    config.safety = SafetyConfig(**{k: safety_raw[k] for k in SafetyConfig.__dataclass_fields__ if k in safety_raw})

    logging_raw = raw.get("logging", {})
    config.log_level = logging_raw.get("level", "INFO")
    config.log_file = logging_raw.get("file", "output/logs/foresight.log")
    config.log_console = logging_raw.get("console", True)

    for d in [config.output_dir, config.failure_dir, config.trace_dir, config.log_dir]:
        os.makedirs(d, exist_ok=True)

    return config
