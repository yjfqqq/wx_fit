from pydantic import BaseModel, ConfigDict, Field, field_validator


class TextEstimateIn(BaseModel):
    """快速记录里的一段口述，如「午饭 一碗麻辣烫加两个鹌鹑蛋」"""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=120)

    @field_validator("text")
    @classmethod
    def _not_blank(cls, value: str) -> str:
        if not value:
            raise ValueError("text 不能为空")
        return value
