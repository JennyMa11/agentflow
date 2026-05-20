"""Tests for agentflow.workflow_engine — workflow parsing and conditions."""

from agentflow.workflow_engine import (
    StepStatus,
    Workflow,
    WorkflowEngine,
    WorkflowParser,
    WorkflowStep,
)


class TestWorkflowStep:
    def test_create_step(self):
        step = WorkflowStep(id="plan", agent="brain")
        assert step.id == "plan"
        assert step.agent == "brain"
        assert step.action == "execute"
        assert step.status == StepStatus.PENDING

    def test_step_to_dict(self):
        step = WorkflowStep(id="test", agent="tester", action="run")
        d = step.to_dict()
        assert d["id"] == "test"
        assert d["agent"] == "tester"
        assert d["status"] == "pending"


class TestWorkflow:
    def test_create_workflow(self):
        wf = Workflow(name="Test Flow", description="A test")
        assert wf.name == "Test Flow"
        assert wf.steps == []
        assert wf.pattern == "pipeline"

    def test_workflow_to_dict(self):
        wf = Workflow(name="Flow", agents=["brain", "coder"])
        d = wf.to_dict()
        assert d["name"] == "Flow"
        assert "brain" in d["agents"]


class TestWorkflowParser:
    def test_parse_basic_workflow(self):
        content = """name: Test Flow
description: A test workflow
version: 1.0.0
pattern: pipeline
"""
        parser = WorkflowParser()
        wf = parser.parse(content)
        assert wf.name == "Test Flow"
        assert wf.version == "1.0.0"
        assert wf.pattern == "pipeline"

    def test_parse_empty_content(self):
        parser = WorkflowParser()
        wf = parser.parse("")
        assert wf.name == ""


class TestWorkflowEngineConditions:
    """Test _evaluate_condition without needing LLM calls."""

    def _make_engine(self):
        """Create a WorkflowEngine with mock agents."""
        return WorkflowEngine(agents={}, workspace=None)

    def test_condition_true(self):
        engine = self._make_engine()
        assert engine._evaluate_condition("true") is True

    def test_condition_false(self):
        engine = self._make_engine()
        assert engine._evaluate_condition("false") is False

    def test_condition_empty(self):
        engine = self._make_engine()
        assert engine._evaluate_condition("") is True

    def test_condition_negation(self):
        engine = self._make_engine()
        assert engine._evaluate_condition("!false") is True
        assert engine._evaluate_condition("!true") is False

    def test_condition_contains_match(self):
        engine = self._make_engine()
        engine._step_results = {"review": "Found issues in line 5"}
        assert engine._evaluate_condition("review.contains(issues)") is True

    def test_condition_contains_no_match(self):
        engine = self._make_engine()
        engine._step_results = {"review": "All good, LGTM"}
        assert engine._evaluate_condition("review.contains(issues)") is False

    def test_condition_has_issues(self):
        engine = self._make_engine()
        engine._step_results = {"result": "Found 3 issues and 2 errors"}
        assert engine._evaluate_condition("result.has_issues") is True

    def test_condition_has_issues_false(self):
        engine = self._make_engine()
        engine._step_results = {"result": "All tests passed"}
        assert engine._evaluate_condition("result.has_issues") is False

    def test_condition_approved(self):
        engine = self._make_engine()
        engine._step_results = {"review": "LGTM, looks good to me"}
        assert engine._evaluate_condition("result.approved") is True

    def test_condition_approved_chinese(self):
        engine = self._make_engine()
        engine._step_results = {"review": "代码审查通过"}
        assert engine._evaluate_condition("result.approved") is True

    def test_condition_step_result_truthy(self):
        engine = self._make_engine()
        engine._step_results = {"code": "def hello(): pass"}
        assert engine._evaluate_condition("code") is True

    def test_condition_step_result_falsy(self):
        engine = self._make_engine()
        engine._step_results = {"code": ""}
        assert engine._evaluate_condition("code") is False
