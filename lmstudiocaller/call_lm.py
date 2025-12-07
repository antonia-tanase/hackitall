import json

import requests


def call_lm_studio(
    messages: list[dict],
    model: str = "mistralai/ministral-3-14b-reasoning",
    temperature: float = 0.7,
    max_tokens: int = -1,
    base_url: str = "http://localhost:1234",
) -> str:
    """Call the LM Studio local server and return the response content."""
    url = f"{base_url}/v1/chat/completions"

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": False,
    }

    response = requests.post(url, json=payload)
    response.raise_for_status()

    data = response.json()
    return data["choices"][0]["message"]["content"]


def call_lm_studio_stream(
    messages: list[dict],
    model: str = "mistralai/ministral-3-14b-reasoning",
    temperature: float = 0.7,
    max_tokens: int = -1,
    base_url: str = "http://localhost:1234",
) -> str:
    """Call the LM Studio local server with streaming, printing tokens as they arrive."""
    url = f"{base_url}/v1/chat/completions"

    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }

    response = requests.post(url, json=payload, stream=True)
    response.raise_for_status()

    full_response = ""
    for line in response.iter_lines():
        if not line:
            continue

        line = line.decode("utf-8")
        if not line.startswith("data: "):
            continue

        data = line[6:]  # Remove "data: " prefix
        if data == "[DONE]":
            break

        chunk = json.loads(data)
        delta = chunk["choices"][0].get("delta", {})
        content = delta.get("content", "")

        if content:
            print(content, end="", flush=True)
            full_response += content

    print()  # Newline at the end
    return full_response


if __name__ == "__main__":
    messages = [
        {"role": "system", "content": "Always answer in rhymes. Today is Thursday"},
        {"role": "user", "content": "What day is it today?"},
    ]

    # Non-streaming example
    # result = call_lm_studio(messages)
    # print(result)

    # Streaming example
    print("Streaming response:")
    result = call_lm_studio_stream(messages)

