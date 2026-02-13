"""単純なClaudeクライアント - Bedrock Converse APIに直接HTTPリクエスト（1ショット）"""

import time
import requests
from config import (
    AWS_BEARER_TOKEN, CONVERSE_URL, SIMPLE_TIMEOUT, calc_cost,
)


def call_simple(prompt: str, system: str | None = None) -> dict:
    """Bedrock Converse APIに1ショットでリクエストを送信し、結果を返す"""
    headers = {
        "Authorization": f"Bearer {AWS_BEARER_TOKEN}",
        "Content-Type": "application/json",
    }
    body: dict = {
        "messages": [{"role": "user", "content": [{"text": prompt}]}],
    }
    if system:
        body["system"] = [{"text": system}]

    start = time.perf_counter()
    try:
        resp = requests.post(
            CONVERSE_URL,
            json=body,
            headers=headers,
            timeout=SIMPLE_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "response_text": "",
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
            "wall_time_ms": elapsed,
            "api_latency_ms": 0,
            "num_turns": 0,
            "error": str(e),
        }
    elapsed = (time.perf_counter() - start) * 1000

    # レスポンスパース
    output_msg = data.get("output", {}).get("message", {})
    content_blocks = output_msg.get("content", [])
    response_text = "\n".join(b.get("text", "") for b in content_blocks if "text" in b)

    usage = data.get("usage", {})
    input_tokens = usage.get("inputTokens", 0)
    output_tokens = usage.get("outputTokens", 0)
    api_latency = data.get("metrics", {}).get("latencyMs", 0)

    return {
        "response_text": response_text,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "cost_usd": calc_cost(input_tokens, output_tokens),
        "wall_time_ms": elapsed,
        "api_latency_ms": api_latency,
        "num_turns": 1,
        "error": None,
    }


# 単体テスト用
if __name__ == "__main__":
    result = call_simple("1+1は？")
    print(f"応答: {result['response_text'][:200]}")
    print(f"入力トークン: {result['input_tokens']}")
    print(f"出力トークン: {result['output_tokens']}")
    print(f"コスト: ${result['cost_usd']:.6f}")
    print(f"処理時間: {result['wall_time_ms']:.0f}ms")
    if result["error"]:
        print(f"エラー: {result['error']}")
