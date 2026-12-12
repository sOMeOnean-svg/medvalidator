"""Настройки из переменных окружения. Остальной код получает Settings аргументом."""
import os
from dataclasses import dataclass
from urllib.parse import quote_plus


@dataclass(frozen=True)
class Settings:
    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "medvalidator"
    db_user: str = "medvalidator"
    db_password: str = ""

    @classmethod
    def from_env(cls, env=None):
        env = os.environ if env is None else env
        return cls(
            db_host=env.get("DB_HOST", cls.db_host),
            db_port=int(env.get("DB_PORT", cls.db_port)),
            db_name=env.get("DB_NAME", cls.db_name),
            db_user=env.get("DB_USER", cls.db_user),
            db_password=env.get("DB_PASSWORD", cls.db_password),
        )

    @property
    def database_url(self):
        """Адрес подключения для SQLAlchemy; спецсимволы в логине и пароле экранируются."""
        return "postgresql+psycopg2://%s:%s@%s:%s/%s" % (
            quote_plus(self.db_user), quote_plus(self.db_password), self.db_host, self.db_port, self.db_name)
