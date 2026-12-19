import pytest

from reader.config import ConfigError, load_config


def write(tmp_path, text):
    path = tmp_path / "reader.toml"
    path.write_text(text)
    return path


def test_no_file_means_print_only(tmp_path):
    config = load_config(tmp_path / "missing.toml")
    assert config.relay_url is None


def test_valid_config(tmp_path):
    path = write(tmp_path, 'relay_url = "https://r.example/"\nperson = "rory"\nwriter_key = "wk-secret"\n')
    config = load_config(path)
    assert config.relay_url == "https://r.example"
    assert config.poll_seconds == 300
    assert "wk-secret" not in repr(config)


@pytest.mark.parametrize(
    "text",
    [
        'person = "bob"\n',
        'relay_url = "http://r.example"\nperson = "rory"\nwriter_key = "k"\n',
        'relay_url = "https://r.example"\nperson = "rory"\n',
        'relay_url = "https://r.example"\nperson = "rory"\nwriter_key = "paste-your-writer-key-here"\n',
        'person = "rory"\npoll_seconds = 30\n',
        "not = toml = at all",
    ],
)
def test_bad_configs(tmp_path, text):
    with pytest.raises(ConfigError):
        load_config(write(tmp_path, text))
