import requests
from typing import Optional


class TinyFishClient:
    SEARCH_ENDPOINT = "https://api.search.tinyfish.ai"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {"X-API-Key": api_key}

    def search(
        self,
        query: str,
        location: Optional[str] = None,
        language: Optional[str] = None,
        domain_type: Optional[str] = None,
        recency_minutes: Optional[int] = None,
        page: int = 0,
    ) -> dict:
        params = {"query": query, "page": page}
        if location:
            params["location"] = location
        if language:
            params["language"] = language
        if domain_type:
            params["domain_type"] = domain_type
        if recency_minutes:
            params["recency_minutes"] = recency_minutes

        response = requests.get(
            self.SEARCH_ENDPOINT, headers=self.headers, params=params
        )
        response.raise_for_status()
        return response.json()

    def format_results(self, data: dict) -> list[dict]:
        results = []
        for item in data.get("results", []):
            results.append(
                {
                    "position": item.get("position"),
                    "title": item.get("title", ""),
                    "url": item.get("url", ""),
                    "snippet": item.get("snippet", ""),
                    "site_name": item.get("site_name", ""),
                }
            )
        return results
