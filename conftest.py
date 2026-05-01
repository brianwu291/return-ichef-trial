from __future__ import annotations

import json

import pytest


@pytest.fixture
def graphql_client(client, db):
    class _GraphQLClient:
        def execute(self, query: str, variables: dict | None = None) -> dict:
            response = client.post(
                "/graphql/",
                data=json.dumps({"query": query, "variables": variables or {}}),
                content_type="application/json",
            )
            return json.loads(response.content)

    return _GraphQLClient()
