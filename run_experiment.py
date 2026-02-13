"""実験ランナー - Simple Client vs Agent SDK の比較実験を実行"""

import argparse
import asyncio
import json
import os
import time
from datetime import datetime, timezone

from rich.console import Console
from rich.table import Table

from simple_client import call_simple
from agent_sdk_client import call_agent_sdk

console = Console()

RESULTS_DIR = os.path.join(os.path.dirname(__file__), "results")


def load_tasks(path: str) -> list[dict]:
    with open(path) as f:
        return json.load(f)


def save_results(results: list[dict], tag: str):
    os.makedirs(RESULTS_DIR, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(RESULTS_DIR, f"results_{tag}_{ts}.json")
    with open(out_path, "w") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    console.print(f"\n[green]結果を保存: {out_path}[/green]")
    return out_path


def print_comparison_table(results: list[dict]):
    """タスクごとにSimple vs Agent SDKの比較テーブルを表示"""
    # task_idごとにグルーピング
    by_task: dict[str, dict[str, list[dict]]] = {}
    for r in results:
        tid = r["task_id"]
        client = r["client"]
        by_task.setdefault(tid, {}).setdefault(client, []).append(r)

    table = Table(title="実験結果サマリー")
    table.add_column("タスク", style="cyan")
    table.add_column("クライアント", style="magenta")
    table.add_column("処理時間(ms)", justify="right")
    table.add_column("入力トークン", justify="right")
    table.add_column("出力トークン", justify="right")
    table.add_column("コスト($)", justify="right")
    table.add_column("ターン数", justify="right")
    table.add_column("エラー", style="red")

    for tid, clients in by_task.items():
        for client_name, runs in clients.items():
            # 平均を計算
            n = len(runs)
            avg_time = sum(r["wall_time_ms"] for r in runs) / n
            avg_in = sum(r["input_tokens"] for r in runs) / n
            avg_out = sum(r["output_tokens"] for r in runs) / n
            avg_cost = sum(r["cost_usd"] for r in runs) / n
            avg_turns = sum(r["num_turns"] for r in runs) / n
            errors = [r["error"] for r in runs if r.get("error")]

            table.add_row(
                tid,
                client_name,
                f"{avg_time:.0f}",
                f"{avg_in:.0f}",
                f"{avg_out:.0f}",
                f"{avg_cost:.6f}",
                f"{avg_turns:.1f}",
                errors[0][:30] if errors else "",
            )
        table.add_section()

    console.print(table)


async def run_single(task: dict, client: str, run_num: int) -> dict:
    """1タスク・1クライアント・1回分を実行"""
    prompt = task["prompt"]
    ts = datetime.now(timezone.utc).isoformat()

    if client == "simple":
        result = call_simple(prompt)
    else:
        result = await call_agent_sdk(prompt)

    return {
        "task_id": task["id"],
        "task_description": task.get("description", ""),
        "client": client,
        "run": run_num,
        "timestamp": ts,
        **result,
    }


async def main():
    parser = argparse.ArgumentParser(description="Claude Client vs Agent SDK 比較実験")
    parser.add_argument("--tasks", default="tasks.json", help="タスク定義JSONファイル")
    parser.add_argument("--repeat", type=int, default=1, help="各タスクの繰り返し回数")
    parser.add_argument("--skip-agent", action="store_true", help="Agent SDK側をスキップ")
    parser.add_argument("--skip-simple", action="store_true", help="Simple側をスキップ")
    parser.add_argument("--tag", default="exp", help="結果ファイルのタグ")
    args = parser.parse_args()

    tasks = load_tasks(args.tasks)
    clients = []
    if not args.skip_simple:
        clients.append("simple")
    if not args.skip_agent:
        clients.append("agent_sdk")

    if not clients:
        console.print("[red]少なくとも1つのクライアントを有効にしてください[/red]")
        return

    console.print(f"[bold]実験開始[/bold]: {len(tasks)}タスク x {len(clients)}クライアント x {args.repeat}回")
    console.print(f"クライアント: {', '.join(clients)}\n")

    all_results: list[dict] = []

    for task in tasks:
        console.rule(f"[cyan]{task['id']}[/cyan] - {task.get('description', '')}")
        for client in clients:
            for run_num in range(1, args.repeat + 1):
                label = f"  [{client}] run {run_num}/{args.repeat}"
                console.print(f"{label} ... ", end="")
                result = await run_single(task, client, run_num)
                all_results.append(result)

                if result.get("error"):
                    console.print(f"[red]ERROR: {result['error'][:50]}[/red]")
                else:
                    console.print(
                        f"[green]OK[/green] "
                        f"{result['wall_time_ms']:.0f}ms, "
                        f"{result['total_tokens']}tok, "
                        f"${result['cost_usd']:.6f}"
                    )

    # 結果表示・保存
    print_comparison_table(all_results)
    save_results(all_results, args.tag)


if __name__ == "__main__":
    asyncio.run(main())
