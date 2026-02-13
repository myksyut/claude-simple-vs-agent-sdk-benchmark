import os
from dotenv import load_dotenv

load_dotenv()

# Bedrock設定
AWS_BEARER_TOKEN = os.getenv("AWS_BEARER_TOKEN_BEDROCK", "")
AWS_BEDROCK_ENDPOINT = os.getenv(
    "AWS_BEDROCK_ENDPOINT", "https://bedrock-runtime.us-east-1.amazonaws.com"
)
MODEL_ID = "us.anthropic.claude-haiku-4-5-20251001-v1:0"

# Converse APIエンドポイント
CONVERSE_URL = f"{AWS_BEDROCK_ENDPOINT}/model/{MODEL_ID}/converse"

# Haiku 4.5 Bedrock価格 (USD per 1K tokens)
# https://aws.amazon.com/bedrock/pricing/
PRICE_INPUT_PER_1K = 0.001
PRICE_OUTPUT_PER_1K = 0.005

# タイムアウト（秒）
SIMPLE_TIMEOUT = 60
AGENT_SDK_TIMEOUT = 120


def calc_cost(input_tokens: int, output_tokens: int) -> float:
    """トークン数からコスト(USD)を計算"""
    return (input_tokens / 1000 * PRICE_INPUT_PER_1K
            + output_tokens / 1000 * PRICE_OUTPUT_PER_1K)
