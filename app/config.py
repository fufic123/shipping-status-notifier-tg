from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    BOT_TOKEN: str
    BOT_USERNAME: str = "carsnotifubot"
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/bot.db"
    TIMEZONE: str = "Europe/Kiev"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
