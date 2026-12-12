from validator.settings import Settings


def test_defaults():
    s = Settings.from_env({})
    assert (s.db_host, s.db_port, s.db_name, s.db_user) == ("localhost", 5432, "medvalidator", "medvalidator")


def test_from_env_and_url_escapes_special_chars():
    env = {"DB_HOST": "h", "DB_PORT": "5433", "DB_NAME": "n", "DB_USER": "u", "DB_PASSWORD": "p@ss:word"}
    assert Settings.from_env(env).database_url == "postgresql+psycopg2://u:p%40ss%3Aword@h:5433/n"
