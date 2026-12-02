from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.client import AuthenticationError, ModelClient


def test_unauthorized_request_fails_without_retrying():
    client = ModelClient(SimpleNamespace(
        api_base_url="https://api.example.com/v1",
        api_key="invalid",
        temperature=0,
        max_tokens=700
    ))
    response = Mock(status_code=401)
    client.session.post = Mock(return_value=response)

    with pytest.raises(
        AuthenticationError,
        match="HTTP 401.*API_KEY and API_BASE_URL"
    ):
        client.generate("test-model", "test prompt")

    client.session.post.assert_called_once()
    response.raise_for_status.assert_not_called()
