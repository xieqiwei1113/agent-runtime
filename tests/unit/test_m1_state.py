from agent_runtime import Action, AgentRuntime, Task, TaskStatus


def test_missing_executor_fails_before_any_action():
    def planner(_state):
        return [Action("collect")]

    state = AgentRuntime(planner).run(Task("prepare report"))

    assert state.status is TaskStatus.FAILED
    assert state.error == "action_executor is required for M2 action plans"
    assert not state.checkpoints
    assert not state.variables
    assert all(event["event"] != "action_started" for event in state.history)


def test_first_checkpoint_preserves_history_position_and_values():
    def planner(_state):
        return [Action("first"), Action("second")]

    def executor(action, state):
        if action.name == "first":
            return {"values": [1]}
        state.variables["first"]["values"].append(2)
        return 2

    state = AgentRuntime(planner, executor).run(Task("demo"))

    assert state.status is TaskStatus.COMPLETED
    assert len(state.checkpoints) == 2
    checkpoint = state.checkpoints[0]
    assert checkpoint.step == 1
    assert checkpoint.action_index == 0
    assert checkpoint.status == "running"
    assert checkpoint.variables == {"first": {"values": [1]}}
    assert checkpoint.result == {"values": [1]}
    assert state.variables["first"] == {"values": [1, 2]}
    prefix_end = state.history[checkpoint.history_size - 1]
    assert prefix_end["event"] == "action_completed"
    assert prefix_end["action_index"] == 0
    assert state.history[checkpoint.history_size]["event"] == "checkpoint_created"


def test_planner_failure_records_history_without_an_action_checkpoint():
    def planner(_state):
        raise RuntimeError("planner failed")

    state = AgentRuntime(planner).run(Task("demo"))

    assert state.status is TaskStatus.FAILED
    assert state.error == "planner failed"
    assert state.history[-1]["event"] == "task_failed"
    assert not state.checkpoints
