#
# Copyright (c) 2024-2026, Daily
#
# SPDX-License-Identifier: BSD 2-Clause License
#

import pytest
from pydantic import ValidationError

from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams


def test_audio_is_paced_at_realtime_by_default():
    assert FastAPIWebsocketParams().audio_out_pacing_factor == 1.0


def test_pacing_factor_must_be_positive():
    with pytest.raises(ValidationError):
        FastAPIWebsocketParams(audio_out_pacing_factor=0)
