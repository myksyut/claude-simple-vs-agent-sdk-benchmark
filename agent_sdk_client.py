"""Claude Agent SDKクライアント - マルチターン推論"""

import asyncio
import os
import time
from config import (
    AWS_BEARER_TOKEN, AWS_BEDROCK_ENDPOINT, MODEL_ID, AGENT_SDK_TIMEOUT, calc_cost,
)

# Agent SDKがBedrockを使うための環境変数を設定
os.environ["CLAUDE_CODE_USE_BEDROCK"] = "1"
os.environ["AWS_BEARER_TOKEN_BEDROCK"] = AWS_BEARER_TOKEN
os.environ["AWS_BEDROCK_ENDPOINT"] = AWS_BEDROCK_ENDPOINT
os.environ["ANTHROPIC_MODEL"] = MODEL_ID


async def call_agent_sdk(prompt: str) -> dict:
    """Agent SDKでマルチターン推論を実行し、結果を返す"""
    # 遅延importでenv設定後に読み込む
    from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, ResultMessage

    options = ClaudeAgentOptions(
        model=MODEL_ID,
        permission_mode="bypassPermissions",
        max_turns=10,
    )

    response_parts: list[str] = []
    result_info: dict = {}
    start = time.perf_counter()

    try:
        async with asyncio.timeout(AGENT_SDK_TIMEOUT):
            async for message in query(prompt=prompt, options=options):
                if isinstance(message, AssistantMessage):
                    for block in message.content:
                        if hasattr(block, "text"):
                            response_parts.append(block.text)
                elif isinstance(message, ResultMessage):
                    result_info = {
                        "subtype": getattr(message, "subtype", ""),
                        "cost_usd": getattr(message, "total_cost_usd", 0.0),
                        "duration_ms": getattr(message, "duration_ms", 0),
                        "duration_api_ms": getattr(message, "duration_api_ms", 0),
                        "num_turns": getattr(message, "num_turns", 0),
                        "usage": getattr(message, "usage", {}),
                    }
    except TimeoutError:
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "response_text": "\n".join(response_parts),
            "input_tokens": 0,
            "output_tokens": 0,
            "total_tokens": 0,
            "cost_usd": 0.0,
            "wall_time_ms": elapsed,
            "api_latency_ms": 0,
            "num_turns": 0,
            "error": f"Timeout after {AGENT_SDK_TIMEOUT}s",
        }
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "response_text": "\n".join(response_parts),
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
    response_text = "\n".join(response_parts)

    # usageの取得
    # input_tokensはキャッシュ未ヒット分のみ。実際の入力トークン総数は
    # input_tokens + cache_creation_input_tokens + cache_read_input_tokens
    usage = result_info.get("usage", {})
    if not isinstance(usage, dict):
        usage = {}
    raw_input = usage.get("input_tokens", 0)
    cache_creation = usage.get("cache_creation_input_tokens", 0)
    cache_read = usage.get("cache_read_input_tokens", 0)
    input_tokens = raw_input + cache_creation + cache_read
    output_tokens = usage.get("output_tokens", 0)

    # コスト: Agent SDKが提供する値を優先、なければ計算
    cost = result_info.get("cost_usd", 0.0)
    if not cost and (input_tokens or output_tokens):
        cost = calc_cost(input_tokens, output_tokens)

    return {
        "response_text": response_text,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "cost_usd": cost,
        "wall_time_ms": elapsed,
        "api_latency_ms": result_info.get("duration_api_ms", 0),
        "num_turns": result_info.get("num_turns", 1),
        "error": None,
    }


# 単体テスト用
if __name__ == "__main__":
    async def main():
        result = await call_agent_sdk("1+1は？")
        print(f"応答: {result['response_text'][:200]}")
        print(f"入力トークン: {result['input_tokens']}")
        print(f"出力トークン: {result['output_tokens']}")
        print(f"コスト: ${result['cost_usd']:.6f}")
        print(f"処理時間: {result['wall_time_ms']:.0f}ms")
        print(f"ターン数: {result['num_turns']}")
        if result["error"]:
            print(f"エラー: {result['error']}")

    asyncio.run(main())
