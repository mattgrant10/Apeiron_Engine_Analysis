from __future__ import annotations

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "USDEMS API"
    app_env: str = "dev"


settings = Settings()
