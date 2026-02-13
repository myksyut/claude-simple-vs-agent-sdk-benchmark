# Agent SDK システムプロンプト分析

## 概要

Agent SDKは内部でClaude Code CLI (v2.1.39) をサブプロセスとして起動する。
Claude Codeは独自のシステムプロンプトを生成してAPIに送信するため、
ユーザーのプロンプトに加えて大量のシステムプロンプト+ツール定義が付加される。

## 実測データ

「1+1は？」という最小プロンプトで以下のusageが返る:

```
input_tokens:                3     ← ユーザープロンプト分（キャッシュ未ヒット）
cache_creation_input_tokens: 326   ← 新規キャッシュ作成分
cache_read_input_tokens:     18,552 ← キャッシュ読み取り分
```

合計入力トークン: **18,881** (うちユーザープロンプトは数十トークン)

→ 約 **18,500トークン** がAgent SDK/Claude Codeのシステムプロンプト+ツール定義

## システムプロンプトの構成要素（バイナリから抽出）

Claude Codeのシステムプロンプトは以下のセクションで構成される:

### 1. アイデンティティ宣言
SDK経由の場合:
```
"You are Claude Code, Anthropic's official CLI for Claude, running within the Claude Agent SDK."
```

### 2. `# System` セクション
- ツール実行のパーミッションモデル説明
- system-reminderタグの説明
- プロンプトインジェクション対策指示
- コンテキストウィンドウの自動圧縮説明

### 3. `# Doing tasks` セクション
- ソフトウェアエンジニアリングタスクへの対応方針
- コード読み取り→修正の順序
- ファイル作成の抑制方針
- セキュリティ脆弱性対策 (OWASP Top 10)
- オーバーエンジニアリング抑制

### 4. `# Executing actions with care` セクション
- 破壊的操作の確認ルール
- 可逆性とblast radiusの考慮
- git push, PR作成等の確認フロー

### 5. `# Using your tools` セクション
- Read/Edit/Write/Glob/Grep等の専用ツール使用指示
- Bashの使用制限（ファイル操作には専用ツールを使え）
- Task toolによるサブエージェント活用
- 並列ツール呼び出しの推奨

### 6. `# Tone and style` セクション
- 絵文字制限
- 簡潔な応答
- ファイルパス:行番号の参照形式

### 7. `# Environment` セクション
- プラットフォーム情報（darwin, OS版本等）
- 現在の日付
- モデル名
- 作業ディレクトリ

### 8. ツール定義（約20ツール）
SystemMessageのdataから確認:
```
tools: [
  'Task', 'TaskOutput', 'Bash', 'Glob', 'Grep',
  'ExitPlanMode', 'Read', 'Edit', 'Write', 'NotebookEdit',
  'WebFetch', 'TodoWrite', 'TaskStop', 'AskUserQuestion',
  'Skill', 'EnterPlanMode', 'TeamCreate', 'TeamDelete',
  'SendMessage', 'ToolSearch'
]
```

各ツールにJSON Schemaベースの詳細な使用方法が定義されている。
これが入力トークンの大部分を占める。

## Simple Client との比較

| 項目 | Simple Client | Agent SDK |
|------|-------------|-----------|
| システムプロンプト | なし（または任意に指定可） | 約18,500トークン（固定オーバーヘッド） |
| ツール定義 | なし | 20ツール分のJSON Schema |
| ユーザープロンプトのみ | 100% | 全入力の約1〜10% |
| プロンプトキャッシュ | なし | 有効（2回目以降は cache_read で処理） |

## コストへの影響

Haiku 4.5 Bedrock価格:
- 通常入力: $0.001/1K tokens
- キャッシュ読み取り: $0.0001/1K tokens（10分の1）
- キャッシュ書き込み: $0.00125/1K tokens（1.25倍）

初回呼び出し: 18,500 × $0.00125/1K = **$0.023** のキャッシュ書き込みコスト
2回目以降: 18,500 × $0.0001/1K = **$0.00185** のキャッシュ読み取りコスト

→ プロンプトキャッシュがあっても、ユーザープロンプトだけの Simple Client と比べて
  常に **$0.002〜0.023** の追加コストが発生する
