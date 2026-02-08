import os
import tempfile
import pytest
from src.config import load_config

def test_load_config_from_yaml():
    yaml_content = """
feishu:
  webhook_url: "https://example.com/webhook"
llm:
  provider: "anthropic"
  api_key: "test-key"
"""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        f.write(yaml_content)
        f.flush()

        config = load_config(f.name)
        assert config["feishu"]["webhook_url"] == "https://example.com/webhook"
        assert config["llm"]["api_key"] == "test-key"

    os.unlink(f.name)
