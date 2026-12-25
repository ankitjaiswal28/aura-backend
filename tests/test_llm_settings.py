import pytest

from app.services.llm import create_llm
from app.services.llm.claude import ClaudeLLM


def test_default_is_claude_haiku():
    llm = create_llm({"ANTHROPIC_API_KEY": "k"})
    assert isinstance(llm, ClaudeLLM) and llm.model == "claude-haiku-5-5"


@pytest.mark.parametrize("env, word", [
    ({}, "ANTHROPIC_API_KEY"),
    ({"ANTHROPIC_API_KEY": "your-api-key-here"}, "ANTHROPIC_API_KEY"),
    ({"LLM_PROVIDER": "llama"}, "LLM_PROVIDER"),
    ({"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "k"}, "LLM_MODEL"),
])
def test_bad_settings_are_named(env, word):
    with pytest.raises(ValueError, match=word):
        create_llm(env)


@pytest.mark.parametrize("env", [
    {"ANTHROPIC_API_KEY": "k"},
    {"LLM_PROVIDER": "openai", "OPENAI_API_KEY": "k", "LLM_MODEL": "gpt-6-luna"},
], ids=["claude", "openai"])
def test_retries_fit_inside_the_phones_wait(env):
    client = create_llm(env)._client
    assert client.timeout * (client.max_retries + 1) < 60
