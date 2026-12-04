import json
from pathlib import Path

from app.protocol import (
    A2ui,
    Error,
    RunFinished,
    RunStarted,
    Step,
    Text,
    UiAction,
    UserMessage,
)

FIXTURES = json.loads(
    (Path(__file__).parent / "fixtures" / "protocol.json").read_text()
)
MODELS = {
    "user_message": UserMessage,
    "ui_action": UiAction,
    "run_started": RunStarted,
    "step": Step,
    "text": Text,
    "a2ui": A2ui,
    "run_finished": RunFinished,
    "error": Error,
}


def test_every_fixture_has_a_model():
    assert FIXTURES.keys() == MODELS.keys()


def test_fixtures_round_trip():
    for name, model in MODELS.items():
        event = model.model_validate(FIXTURES[name])
        assert event.model_dump() == FIXTURES[name]
