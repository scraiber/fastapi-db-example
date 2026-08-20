from enum import StrEnum

from sqlmodel import Field, SQLModel


class ColorThemeMode(StrEnum):
    light = "light"
    dark = "dark"


class UserNames(SQLModel):
    first_name: str = Field(index=True, nullable=False)
    last_name: str = Field(index=True, nullable=False)


class UserBase(UserNames):
    color_theme: ColorThemeMode = Field(default=ColorThemeMode.light)
