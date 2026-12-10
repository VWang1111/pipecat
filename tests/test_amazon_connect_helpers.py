#
# Copyright (c) 2024-2026, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

"""Tests for the helpers that build an Amazon Connect agent's pipeline."""

import pytest

from pipecat.frames.frames import InputTransportMessageFrame
from pipecat.processors.frame_processor import FrameDirection
from pipecat.serializers.amazon_connect import TEXT_INPUT_MESSAGE_TYPE, is_init_session


class TestHelpers:
    def test_history_is_converted_to_llm_messages(self):
        from pipecat.serializers.amazon_connect import history_to_messages

        history = [
            {"role": "ROLE_USER", "parts": [{"text": "hi "}, {"text": "there"}]},
            {"role": "ROLE_AGENT", "parts": [{"text": "hello"}]},
            {"role": "ROLE_AGENT", "parts": [{"data": {}}]},
        ]
        assert history_to_messages(history) == [
            {"role": "user", "content": "hi there"},
            {"role": "assistant", "content": "hello"},
        ]

    @pytest.mark.asyncio
    async def test_chat_input_adds_a_user_message_and_runs_the_llm(self):
        from pipecat.frames.frames import LLMRunFrame
        from pipecat.processors.aggregators.llm_context import LLMContext
        from pipecat.serializers.amazon_connect import ConnectA2AChatInput

        context = LLMContext()
        processor = ConnectA2AChatInput(context)
        pushed = []

        async def capture(frame, direction=FrameDirection.DOWNSTREAM):
            pushed.append(frame)

        processor.push_frame = capture
        await processor.process_frame(
            InputTransportMessageFrame(
                message={"type": TEXT_INPUT_MESSAGE_TYPE, "text": "my bill", "silence": False}
            ),
            FrameDirection.DOWNSTREAM,
        )
        assert context.messages[-1] == {"role": "user", "content": "my bill"}
        assert isinstance(pushed[0], LLMRunFrame)


class TestIsInitSession:
    EVENT = "https://docs.aws.amazon.com/connect/a2a/ext/v1/eventType"

    def message(self, parts, event="INIT_SESSION"):
        return {
            "method": "SendMessage",
            "params": {"message": {"parts": parts, "metadata": {self.EVENT: event}}},
        }

    def test_a_complete_init_session_is_recognized(self):
        parts = [{"data": {"initSession": {}}}]
        assert is_init_session(self.message(parts))

    @pytest.mark.parametrize(
        "message",
        [
            {},
            {"method": "SendMessage", "params": {}},
            {"method": "GetTask", "params": {"message": {"parts": [], "metadata": {}}}},
        ],
    )
    def test_other_messages_are_not(self, message):
        assert not is_init_session(message)

    @pytest.mark.parametrize("parts", [[], [{}], [{"data": {}}], [{"data": {"initSession": 1}}]])
    def test_an_incomplete_init_session_is_not(self, parts):
        assert not is_init_session(self.message(parts))

    def test_another_event_is_not(self):
        parts = [{"data": {"initSession": {}}}]
        assert not is_init_session(self.message(parts, event="CHANNEL_STATE"))
