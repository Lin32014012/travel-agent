from unittest.mock import patch

import pytest
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from agent import travel_agent

COMPLETE_PLAN = (
    "## 行程概览\n"
    + "这是基于现有实时资料整理的完整旅行方案。" * 30
    + "\n## 每日安排\n第一天和第二天均包含上午、下午和晚间安排。"
    + "\n## 费用估算\n住宿、餐饮、交通和门票均已列出。"
)


def tool_calls(prefix: str, count: int = 3):
    return [
        {
            "name": "get_weather",
            "args": {"city": "北京"},
            "id": f"{prefix}-{index}",
            "type": "tool_call",
        }
        for index in range(count)
    ]


class FakeLLM:
    def __init__(self, bound_responses, final_responses=()):
        self._bound_responses = iter(bound_responses)
        self._final_responses = iter(final_responses)
        self.bound_messages = []
        self.final_messages = []

    def bind_tools(self, _tools):
        parent = self

        class BoundLLM:
            def invoke(self, messages):
                parent.bound_messages.append(list(messages))
                response = next(parent._bound_responses)
                if isinstance(response, Exception):
                    raise response
                return response

        return BoundLLM()

    def invoke(self, messages):
        self.final_messages.append(list(messages))
        return next(self._final_responses)


def test_tool_limit_forces_complete_final_answer():
    llm = FakeLLM(
        [
            AIMessage(content="", tool_calls=tool_calls("round1")),
            AIMessage(content="", tool_calls=tool_calls("round2")),
        ],
        [AIMessage(content=COMPLETE_PLAN)],
    )

    with (
        patch("agent.travel_agent._create_llm", return_value=llm),
        patch("agent.travel_agent._execute_tool", return_value="{}") as execute,
    ):
        result = travel_agent.run_travel_agent("请规划北京旅行")

    assert result == COMPLETE_PLAN
    assert execute.call_count == 6
    assert len(llm.final_messages) == 1
    tool_messages = [m for m in llm.final_messages[0] if isinstance(m, ToolMessage)]
    assert len(tool_messages) == 6


def test_extra_tool_calls_receive_limit_messages():
    llm = FakeLLM(
        [
            AIMessage(content="", tool_calls=tool_calls("round1", 4)),
            AIMessage(content=COMPLETE_PLAN),
        ]
    )

    with (
        patch("agent.travel_agent._create_llm", return_value=llm),
        patch("agent.travel_agent._execute_tool", return_value="{}") as execute,
    ):
        result = travel_agent.run_travel_agent("请规划北京旅行")

    assert result == COMPLETE_PLAN
    assert execute.call_count == 3
    second_round = llm.bound_messages[1]
    tool_ids = {m.tool_call_id for m in second_round if isinstance(m, ToolMessage)}
    assert tool_ids == {"round1-0", "round1-1", "round1-2", "round1-3"}


def test_filter_retry_keeps_original_human_request():
    llm = FakeLLM([RuntimeError("Content Exists Risk"), AIMessage(content=COMPLETE_PLAN)])

    with patch("agent.travel_agent._create_llm", return_value=llm):
        result = travel_agent.run_travel_agent("原始北京需求")

    assert result == COMPLETE_PLAN
    retry_messages = llm.bound_messages[1]
    assert any(
        isinstance(message, HumanMessage) and message.content == "原始北京需求"
        for message in retry_messages
    )


def test_short_answer_is_repaired_once_and_then_rejected():
    llm = FakeLLM(
        [AIMessage(content="让我再查询一些信息。")],
        [AIMessage(content="仍然太短")],
    )
    incomplete_error = getattr(travel_agent, "IncompletePlanError", RuntimeError)

    with patch("agent.travel_agent._create_llm", return_value=llm):
        with pytest.raises(incomplete_error):
            travel_agent.run_travel_agent("请规划北京旅行")

    assert len(llm.final_messages) == 1
