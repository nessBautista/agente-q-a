from typing import Annotated, Literal

from pydantic import BaseModel, Field


# Client to server
class UserMessage(BaseModel):
    type: Literal["user_message"] = "user_message"
    thread_id: str
    text: str


class UiAction(BaseModel):
    type: Literal["ui_action"] = "ui_action"
    thread_id: str
    name: str
    message: str


ClientEvent = Annotated[UserMessage | UiAction, Field(discriminator="type")]


# Server to client
class RunStarted(BaseModel):
    type: Literal["run_started"] = "run_started"
    run_id: str


class Step(BaseModel):
    type: Literal["step"] = "step"
    run_id: str
    node: str
    summary: str


class Text(BaseModel):
    type: Literal["text"] = "text"
    run_id: str
    text: str


class A2ui(BaseModel):
    type: Literal["a2ui"] = "a2ui"
    run_id: str
    messages: list[dict]


class RunFinished(BaseModel):
    type: Literal["run_finished"] = "run_finished"
    run_id: str


class Error(BaseModel):
    type: Literal["error"] = "error"
    run_id: str | None = None
    message: str


ServerEvent = RunStarted | Step | Text | A2ui | RunFinished | Error
