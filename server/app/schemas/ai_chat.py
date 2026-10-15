from pydantic import BaseModel, Field, field_validator


class ChatTurnIn(BaseModel):
    """历史对话中的一轮，role 只允许 user / assistant。"""

    role: str
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("role")
    @classmethod
    def _check_role(cls, v: str) -> str:
        v = v.strip().lower()
        if v not in ("user", "assistant"):
            raise ValueError("role must be user or assistant")
        return v


class AiChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    # 最近的对话轮次（旧 → 新），后端只保留末尾若干轮
    history: list[ChatTurnIn] = Field(default_factory=list, max_length=20)


class AiChatOut(BaseModel):
    reply: str
    followups: list[str] = Field(default_factory=list)
