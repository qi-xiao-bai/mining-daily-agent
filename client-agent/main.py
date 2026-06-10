"""
Client Agent CLI 入口 — 接收自然语言参数，触发 Agent 执行，保存简报。

Usage:
    python main.py "生成 2026-06-09 的矿权日报，重点关注 Pilbara 铁矿石和金矿"

    python main.py --interactive
"""

import argparse
import asyncio
import sys
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_ROOT / "output" / "reports"


def ensure_dirs() -> None:
    REPORT_DIR.mkdir(parents=True, exist_ok=True)


async def run(prompt: str) -> str:
    """运行 Agent 并返回 Markdown 简报内容。"""
    from agent import agent

    print(f"[Agent] 开始处理: {prompt}")
    result = await agent.ainvoke({"user_prompt": prompt})
    markdown = result.get("markdown_final", "")

    if not markdown:
        print("[Agent] 警告: 未生成简报内容")
        return ""

    # 从内容中提取日期或使用今天
    target_date = result.get("target_date", date.today().isoformat())
    report_path = REPORT_DIR / f"{target_date}.md"
    report_path.write_text(markdown, encoding="utf-8")

    errors = result.get("errors", [])
    status = "（部分数据源异常）" if errors else ""
    print(f"[Agent] 简报已保存: {report_path} {status}")

    return markdown


async def interactive_loop() -> None:
    """交互模式：持续接收用户输入。"""
    print("矿权日报 Agent — 交互模式 (输入 'exit' 退出)")
    print("-" * 50)

    while True:
        try:
            user_input = input("\n>>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n再见。")
            break

        if user_input.lower() in ("exit", "quit", "q"):
            print("再见。")
            break
        if not user_input:
            continue

        markdown = await run(user_input)
        if markdown:
            print("\n" + "-" * 50)
            print(markdown[:2000])
            if len(markdown) > 2000:
                print(f"\n... (共 {len(markdown)} 字符，完整内容已保存至文件)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="矿权日报 Agent — 自然语言驱动生成矿权简报"
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        help="自然语言指令，如 '生成今天的矿权日报，关注黄金和锂矿'",
    )
    parser.add_argument(
        "-i", "--interactive",
        action="store_true",
        help="交互模式",
    )

    args = parser.parse_args()

    ensure_dirs()

    if args.interactive:
        asyncio.run(interactive_loop())
    elif args.prompt:
        markdown = asyncio.run(run(args.prompt))
        if markdown:
            print("\n" + "-" * 50)
            print(markdown[:2000])
            if len(markdown) > 2000:
                print(f"\n... (共 {len(markdown)} 字符)")
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()