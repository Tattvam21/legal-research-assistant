import tomllib

SETTINGS_PATH = "settings.toml"


def load_settings():
    with open(SETTINGS_PATH, "rb") as file:
        return tomllib.load(file)