"""Validated dependency graphs for multi-device JARVIS tasks.

This layer plans execution order only. It never invokes devices or executes code.
"""
from dataclasses import asdict, dataclass, field
import re


_CAPABILITY = re.compile(r"^[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+$")
_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")


@dataclass(frozen=True)
class TaskNode:
    """One declared operation in a task graph."""
    node_id: str
    device_id: str
    capability: str
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    parameters: dict = field(default_factory=dict)
    requires_confirmation: bool = True

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class TaskGraph:
    goal: str
    nodes: tuple[TaskNode, ...]

    def to_dict(self) -> dict:
        return {"goal": self.goal, "nodes": [node.to_dict() for node in self.nodes]}


@dataclass(frozen=True)
class ValidatedTaskGraph:
    """A graph represented as deterministic, dependency-safe execution waves."""
    goal: str
    waves: tuple[tuple[TaskNode, ...], ...]

    def to_dict(self) -> dict:
        return {
            "goal": self.goal,
            "status": "validated_not_executed",
            "waves": [[node.to_dict() for node in wave] for wave in self.waves],
            "node_count": sum(len(wave) for wave in self.waves),
        }


class TaskGraphValidator:
    """Validate graph structure and derive parallelizable dependency waves."""

    def __init__(self, max_nodes: int = 64, max_dependencies_per_node: int = 16):
        if max_nodes < 1 or max_dependencies_per_node < 0:
            raise ValueError("Graph limits are invalid")
        self.max_nodes = max_nodes
        self.max_dependencies_per_node = max_dependencies_per_node

    def validate(self, graph: TaskGraph) -> ValidatedTaskGraph:
        if not isinstance(graph.goal, str) or not graph.goal.strip():
            raise ValueError("A non-empty task goal is required")
        if not graph.nodes or len(graph.nodes) > self.max_nodes:
            raise ValueError(f"Provide between 1 and {self.max_nodes} task nodes")

        by_id = {}
        for node in graph.nodes:
            if not _ID.fullmatch(node.node_id) or node.node_id in by_id:
                raise ValueError("Node identifiers must be valid and unique")
            if not _ID.fullmatch(node.device_id):
                raise ValueError(f"Invalid device identifier: {node.node_id}")
            if (not _CAPABILITY.fullmatch(node.capability)
                    or node.capability.split(".", 1)[0] in {"shell", "exec"}):
                raise ValueError(f"Invalid or unrestricted capability: {node.node_id}")
            if not isinstance(node.parameters, dict):
                raise ValueError(f"Node parameters must be an object: {node.node_id}")
            if len(node.depends_on) > self.max_dependencies_per_node:
                raise ValueError(f"Too many dependencies: {node.node_id}")
            if node.node_id in node.depends_on or len(set(node.depends_on)) != len(node.depends_on):
                raise ValueError(f"Self or duplicate dependency: {node.node_id}")
            by_id[node.node_id] = node

        indegree = {node_id: 0 for node_id in by_id}
        dependents = {node_id: [] for node_id in by_id}
        for node in graph.nodes:
            for dependency in node.depends_on:
                if dependency not in by_id:
                    raise ValueError(f"Unknown dependency '{dependency}' for {node.node_id}")
                indegree[node.node_id] += 1
                dependents[dependency].append(node.node_id)

        ready = sorted(node_id for node_id, degree in indegree.items() if degree == 0)
        waves = []
        visited = 0
        while ready:
            current = ready
            waves.append(tuple(by_id[node_id] for node_id in current))
            visited += len(current)
            next_ready = []
            for node_id in current:
                for dependent in dependents[node_id]:
                    indegree[dependent] -= 1
                    if indegree[dependent] == 0:
                        next_ready.append(dependent)
            ready = sorted(next_ready)

        if visited != len(by_id):
            raise ValueError("Task graph contains a dependency cycle")
        return ValidatedTaskGraph(graph.goal.strip(), tuple(waves))
