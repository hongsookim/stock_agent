"""Stock Agent CLI - typer 진입점"""
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown

app = typer.Typer(
    name="stock-agent",
    help="개인 주식 투자 분석 자동화 에이전트",
    no_args_is_help=True,
)
console = Console()


@app.command()
def report_kr(
    ticker: str = typer.Argument(help="종목코드(005930) 또는 종목명(삼성전자)"),
    no_save: bool = typer.Option(False, "--no-save", help="파일 저장 안함"),
):
    """KR 종목 종합 리포트 생성"""
    from stock_agent.report.kr_report import generate_kr_report

    with console.status(f"[bold blue]{ticker} 데이터 수집 중..."):
        report = generate_kr_report(ticker, save=not no_save)

    console.print(Markdown(report))


@app.command()
def report_us(
    ticker: str = typer.Argument(help="종목 심볼 (NVDA, AAPL 등)"),
    no_save: bool = typer.Option(False, "--no-save", help="파일 저장 안함"),
):
    """US 종목 종합 리포트 생성"""
    from stock_agent.report.us_report import generate_us_report

    with console.status(f"[bold blue]{ticker} 데이터 수집 중..."):
        report = generate_us_report(ticker, save=not no_save)

    console.print(Markdown(report))


@app.command()
def init_db():
    """DB 초기화 (테이블 생성)"""
    from stock_agent.db.models import init_db as _init_db

    _init_db()
    console.print("[green]✅ DB 초기화 완료[/green]")


if __name__ == "__main__":
    app()
