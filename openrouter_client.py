import json
import requests
from typing import Optional, Generator


AVAILABLE_MODELS = {
    "deepseek/v4-flash:free": {
        "name": "DeepSeek V4 Flash",
        "context": "128K",
        "price": "Free",
    },
    "qwen/qwen3-coder:free": {
        "name": "Qwen3 Coder",
        "context": "128K",
        "price": "Free",
    },
    "openai/gpt-oss-120b:free": {
        "name": "GPT-OSS 120B",
        "context": "128K",
        "price": "Free",
    },
    "openai/gpt-oss-20b:free": {
        "name": "GPT-OSS 20B",
        "context": "128K",
        "price": "Free",
    },
    "meta/llama-3.3-70b:free": {
        "name": "Llama 3.3 70B",
        "context": "128K",
        "price": "Free",
    },
    "google/gemma-4-31b:free": {
        "name": "Gemma 4 31B",
        "context": "128K",
        "price": "Free",
    },
    "nvidia/nemotron-3-ultra-550b-a55b:free": {
        "name": "Nemotron 3 Ultra 550B",
        "context": "128K",
        "price": "Free",
    },
    "nvidia/nemotron-3-super:free": {
        "name": "Nemotron 3 Super",
        "context": "128K",
        "price": "Free",
    },
    "nvidia/nemotron-nano-2-vl:free": {
        "name": "Nemotron Nano 2 VL",
        "context": "128K",
        "price": "Free",
    },
    "cohere/north-mini-code:free": {
        "name": "Cohere North Mini Code",
        "context": "128K",
        "price": "Free",
    },
    "poolside/laguna-xs-2.1:free": {
        "name": "Poolside Laguna XS 2.1",
        "context": "128K",
        "price": "Free",
    },
    "openrouter/free": {
        "name": "OpenRouter Auto (Free)",
        "context": "128K",
        "price": "Free",
    },
}


class OpenRouterClient:
    CHAT_ENDPOINT = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(self, api_key: str, model: str = "deepseek/v4-flash:free"):
        self.api_key = api_key
        self.model = model
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/ragent",
            "X-Title": "ragent",
        }

    def set_model(self, model: str):
        self.model = model

    def get_model_info(self) -> dict:
        return AVAILABLE_MODELS.get(self.model, {"name": self.model, "context": "?", "price": "?"})

    def list_models(self) -> dict:
        return AVAILABLE_MODELS

    def _chat(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 1024) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        response = requests.post(
            self.CHAT_ENDPOINT, headers=self.headers, json=payload
        )
        response.raise_for_status()
        data = response.json()
        return data["choices"][0]["message"]["content"]

    def _chat_stream(self, messages: list[dict], temperature: float = 0.7, max_tokens: int = 1024) -> Generator[str, None, None]:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": True,
        }
        response = requests.post(
            self.CHAT_ENDPOINT, headers=self.headers, json=payload, stream=True
        )
        response.raise_for_status()

        for line in response.iter_lines():
            if line:
                line_str = line.decode("utf-8")
                if line_str.startswith("data: "):
                    data_str = line_str[6:]
                    if data_str.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(data_str)
                        delta = data.get("choices", [{}])[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        continue

    def _chat_json(self, messages: list[dict], temperature: float = 0.3) -> dict:
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": 512,
            "response_format": {"type": "json_object"},
        }
        response = requests.post(
            self.CHAT_ENDPOINT, headers=self.headers, json=payload
        )
        response.raise_for_status()
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"action": "search", "data": content}

    def decide_action(self, user_input: str, has_results: bool, has_files: bool) -> dict:
        context = f"Has previous results: {has_results}\nHas attached files: {has_files}"
        messages = [
            {
                "role": "system",
                "content": (
                    "You are an intelligent search agent. Analyze the user's input and decide the best action.\n\n"
                    "Return JSON with:\n"
                    '- "action": "search" | "followup" | "refine"\n'
                    '- "data": the refined query or question\n\n'
                    "Rules:\n"
                    "- If it's a question about previous results -> followup\n"
                    "- If it's a new topic or unclear -> search\n"
                    "- If they want to see query refinement -> refine\n"
                    "- For file-related requests, still search for relevant info"
                ),
            },
            {
                "role": "user",
                "content": f"Context:\n{context}\n\nUser input: {user_input}",
            },
        ]
        return self._chat_json(messages)

    def refine_query(self, user_input: str, attached_files: list[dict] = None) -> str:
        context = ""
        if attached_files:
            context = "\n\nAttached files for context:\n"
            for f in attached_files[:3]:
                context += f"- {f['name']}: {f['content'][:200]}\n"

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a search query optimizer. Given a user's natural language question and optional file context, "
                    "rewrite it into a concise, effective web search query (3-8 words). "
                    "Return ONLY the refined query, nothing else."
                ),
            },
            {"role": "user", "content": f"{user_input}{context}"},
        ]
        return self._chat(messages, temperature=0.3).strip().strip('"')

    def summarize_results(self, query: str, results: list[dict], extra_context: str = "") -> str:
        results_text = ""
        for r in results[:5]:
            results_text += f"- {r['title']}\n  {r['url']}\n  {r['snippet']}\n\n"

        context_block = f"\n\nAdditional context:\n{extra_context}" if extra_context else ""

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful research assistant. Analyze the search results and provide:\n"
                    "1. A clear summary answering the user's question\n"
                    "2. Key findings from the results\n"
                    "3. Any notable patterns or insights\n"
                    "4. A verdict or conclusion if applicable\n\n"
                    "Use markdown formatting. Be thorough but concise (under 400 words)."
                ),
            },
            {
                "role": "user",
                "content": f"Query: {query}\n\nSearch Results:\n{results_text}{context_block}",
            },
        ]
        return self._chat(messages, temperature=0.5)

    def summarize_results_stream(self, query: str, results: list[dict], extra_context: str = "") -> Generator[str, None, None]:
        results_text = ""
        for r in results[:5]:
            results_text += f"- {r['title']}\n  {r['url']}\n  {r['snippet']}\n\n"

        context_block = f"\n\nAdditional context:\n{extra_context}" if extra_context else ""

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful research assistant. Analyze the search results and provide:\n"
                    "1. A clear summary answering the user's question\n"
                    "2. Key findings from the results\n"
                    "3. Any notable patterns or insights\n"
                    "4. A verdict or conclusion if applicable\n\n"
                    "Use markdown formatting. Be thorough but concise (under 400 words)."
                ),
            },
            {
                "role": "user",
                "content": f"Query: {query}\n\nSearch Results:\n{results_text}{context_block}",
            },
        ]
        yield from self._chat_stream(messages, temperature=0.5)

    def answer_followup(self, question: str, last_summary: str, full_context: str) -> str:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful research assistant. The user is asking a follow-up question "
                    "based on previous search results. Use the provided context to answer.\n\n"
                    "If you need more information to answer well, suggest what to search for next."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Previous Summary:\n{last_summary}\n\n"
                    f"Full Context:\n{full_context}\n\n"
                    f"Follow-up Question: {question}"
                ),
            },
        ]
        return self._chat(messages, temperature=0.5)

    def answer_followup_stream(self, question: str, last_summary: str, full_context: str) -> Generator[str, None, None]:
        messages = [
            {
                "role": "system",
                "content": (
                    "You are a helpful research assistant. The user is asking a follow-up question "
                    "based on previous search results. Use the provided context to answer.\n\n"
                    "If you need more information to answer well, suggest what to search for next."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Previous Summary:\n{last_summary}\n\n"
                    f"Full Context:\n{full_context}\n\n"
                    f"Follow-up Question: {question}"
                ),
            },
        ]
        yield from self._chat_stream(messages, temperature=0.5)

    def edit_file(self, filename: str, content: str, instruction: str, attached_files: list[dict] = None) -> str:
        context = ""
        if attached_files:
            context = "\n\nReference files:\n"
            for f in attached_files[:3]:
                context += f"- {f['name']}:\n```\n{f['content'][:500]}\n```\n"

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a code editor. Given a file's current content and an editing instruction, "
                    "return the complete modified file content. Apply the requested changes while "
                    "preserving the rest of the file. Return ONLY the new file content, no explanation."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"File: {filename}\n\n"
                    f"Current content:\n```\n{content}\n```\n\n"
                    f"Instruction: {instruction}{context}"
                ),
            },
        ]
        return self._chat(messages, temperature=0.3, max_tokens=2048)

    def generate_report(self, query: str, results: list[dict], summary: str, attached_files: list[dict] = None) -> str:
        results_text = ""
        for r in results[:7]:
            results_text += f"{r['position']}. {r['title']}\n   URL: {r['url']}\n   {r['snippet']}\n\n"

        files_text = ""
        if attached_files:
            files_text = "\n\nAttached Files:\n"
            for f in attached_files:
                files_text += f"- {f['name']}: {f['content'][:200]}\n"

        messages = [
            {
                "role": "system",
                "content": (
                    "Generate a comprehensive research report in plain text format.\n\n"
                    "Format:\n"
                    "=" * 60 + "\n"
                    "SEARCH AGENT REPORT\n"
                    "Generated: [current time]\n"
                    "=" * 60 + "\n\n"
                    "Include sections:\n"
                    "- Executive Summary\n"
                    "- Query Details\n"
                    "- Search Results (with URLs)\n"
                    "- Analysis\n"
                    "- Key Findings\n"
                    "- Recommendations\n"
                    "- Sources\n\n"
                    "Be thorough and professional."
                ),
            },
            {
                "role": "user",
                "content": f"Query: {query}\n\nResults:\n{results_text}\n\nSummary:\n{summary}{files_text}",
            },
        ]
        return self._chat(messages, temperature=0.5, max_tokens=2048)
