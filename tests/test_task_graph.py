import pytest

from jarvis.automation.task_graph import TaskGraph, TaskGraphValidator, TaskNode


def node(name, deps=(), device="phone-1", capability="device.status"):
    return TaskNode(name, device, capability, tuple(deps))


def test_builds_parallel_waves_and_respects_dependencies():
    graph = TaskGraph("Prepare workspace", (
        node("a"), node("b", device="laptop-1"),
        node("c", deps=("a", "b"), capability="device.apps.list"),
        node("d", deps=("c",)),
    ))
    result = TaskGraphValidator().validate(graph)
    assert [[item.node_id for item in wave] for wave in result.waves] == [
        ["a", "b"], ["c"], ["d"]
    ]
    assert result.to_dict()["status"] == "validated_not_executed"


def test_rejects_empty_graph_and_invalid_goal():
    validator = TaskGraphValidator()
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("goal", ()))
    with pytest.raises(ValueError):
        validator.validate(TaskGraph(" ", (node("a"),)))


def test_rejects_duplicate_ids_unknown_dependencies_and_cycles():
    validator = TaskGraphValidator()
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("x", (node("a"), node("a"))))
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("x", (node("a", ("missing",)),)))
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("x", (node("a", ("b",)), node("b", ("a",)))))


def test_rejects_invalid_capability_and_dependency_duplicates():
    validator = TaskGraphValidator()
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("x", (node("a", capability="shell.exec"),)))
    with pytest.raises(ValueError):
        validator.validate(TaskGraph("x", (node("a"), node("b", ("a", "a")))))


def test_enforces_graph_size_limit():
    with pytest.raises(ValueError):
        TaskGraphValidator(max_nodes=1).validate(
            TaskGraph("x", (node("a"), node("b")))
        )


def test_confirmation_is_required_by_default_in_plan():
    result = TaskGraphValidator().validate(TaskGraph("x", (node("a"),)))
    assert result.waves[0][0].requires_confirmation is True
