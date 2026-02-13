# Claude Simple Client vs Agent SDK Benchmark

Amazon Bedrock上のClaude APIを、**直接HTTPリクエスト（Simple Client）** と **Claude Agent SDK** の2つの方式で呼び出し、タスク追従性・コスト・処理時間を比較する実験フレームワーク。

## セットアップ

### 前提条件

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Amazon Bedrock API Key（Bearer token認証）
- Claude Code CLI（Agent SDK実行に必要）

### インストール

```bash
git clone https://github.com/<your-user>/claude-simple-vs-agent-sdk-benchmark.git
cd claude-simple-vs-agent-sdk-benchmark
uv sync
```

### 環境変数

```bash
cp .env.example .env
# .env に Bedrock API Key を設定
```

| 変数名 | 説明 | デフォルト |
|--------|------|-----------|
| `AWS_BEARER_TOKEN_BEDROCK` | Bedrock API Key | (必須) |
| `AWS_BEDROCK_ENDPOINT` | Bedrockエンドポイント | `https://bedrock-runtime.us-east-1.amazonaws.com` |

## 使い方

### タスク定義

`tasks.json` を作成:

```json
[
  {
    "id": "task_01",
    "name": "タスク名",
    "system": "システムプロンプト（省略可）",
    "prompt": "ユーザープロンプト"
  }
]
```

### 実験実行

```bash
# 全タスクを3回ずつ実行
uv run python run_experiment.py --repeat 3

# Simple Clientのみ
uv run python run_experiment.py --skip-agent

# Agent SDKのみ
uv run python run_experiment.py --skip-simple

# 結果にタグ付け
uv run python run_experiment.py --tag my_experiment
```

結果は `results/` ディレクトリにJSON形式で出力される。

## プロジェクト構成

```
├── config.py              # Bedrock設定・価格定義
├── simple_client.py       # 直接HTTPクライアント（Bedrock Converse API）
├── agent_sdk_client.py    # Claude Agent SDKラッパー
├── run_experiment.py      # 実験実行スクリプト
├── tasks.json             # タスク定義（gitignore対象）
├── results/
│   ├── report.md                           # 実験レポート
│   └── agent_sdk_system_prompt_analysis.md # システムプロンプト分析
├── .env.example           # 環境変数テンプレート
└── pyproject.toml         # 依存関係
```

## モデル

- `us.anthropic.claude-haiku-4-5-20251001-v1:0`（Bedrock cross-region inference）

## ライセンス

MIT
