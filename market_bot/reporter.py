"""Rich CLI & Markdown intelligence report renderers for Ready-to-Execute Trade Tickets and Learning Audits."""

from __future__ import annotations

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from market_bot.models import BacktestSummary, IntelligenceBrief, LearningReport, TradeTicket


def _console() -> Console:
    return Console(safe_box=True)


def _action_style(action: str) -> str:
    if action == "READY_LONG":
        return "bold green"
    if action == "READY_SHORT":
        return "bold red"
    if action == "WATCHLIST":
        return "yellow"
    return "dim"


def _render_ticket_table(title: str, tickets: list[TradeTicket], cur: str) -> Table:
    table = Table(title=title, box=box.SIMPLE_HEAVY, show_lines=True, header_style="bold cyan")
    table.add_column("Symbol", style="bold white", no_wrap=True)
    table.add_column("Action / Setup", no_wrap=True)
    table.add_column("Feas / Prob / E[R]", justify="right")
    table.add_column("Entry Zone", justify="right")
    table.add_column("Stop Loss", justify="right", style="red")
    table.add_column("T1 / T2", justify="right", style="green")
    table.add_column("Qty / Max Loss", justify="right")

    for t in tickets:
        action_txt = f"[{_action_style(t.action)}]{t.action}[/]\n[dim]{t.setup_archetype}[/]"
        metrics = f"{t.feasibility_score:.0f}% | {t.meta_probability*100:.0f}%\n{t.expected_r_net:+.2f}R"
        entry = f"{cur}{t.entry_zone[0]:,.2f}-\n{cur}{t.entry_zone[1]:,.2f}"
        stop = f"{cur}{t.stop_loss:,.2f}"
        targets = f"T1 {cur}{t.target_1:,.2f}\nT2 {cur}{t.target_2:,.2f}"
        sizing = f"{t.suggested_quantity} sh ({t.suggested_position_pct:.1f}%)\nRisk {cur}{t.max_loss_amount:,.0f}"
        table.add_row(f"{t.symbol}\n[dim]{t.sector}[/]", action_txt, metrics, entry, stop, targets, sizing)
    return table


def print_brief(brief: IntelligenceBrief, horizon_filter: str | None = None) -> None:
    con = _console()
    cur = brief.currency_symbol
    reg = brief.regime

    # 1. Header & Regime Panel
    vol_str = f"{reg.volatility_value:.2f}" if reg.volatility_value is not None else "N/A"
    regime_body = (
        f"[bold]{brief.profile_name}[/]  |  Provider: [cyan]{brief.provider_name}[/]  |  "
        f"Capital: [bold]{cur}{brief.capital_used:,.0f}[/]\n"
        f"Benchmark ({reg.benchmark_symbol}): [bold]{cur}{reg.benchmark_price:,.2f}[/]  |  "
        f"Trend: [bold]{reg.benchmark_trend}[/]  |  Vol: [bold]{reg.volatility_regime}[/] ({vol_str})  |  "
        f"Exposure Cap: [bold]{reg.risk_exposure_cap_pct:.0f}%[/]\n"
        f"Intraday Playbook: [cyan]{reg.recommended_intraday_style}[/]\n"
        f"Long-Term Stance: [cyan]{reg.recommended_longterm_stance}[/]\n"
        + "\n".join(f"• {line}" for line in reg.where_to_trade)
    )
    con.print(Panel(regime_body, title="MARKET REGIME & WHERE TO TRADE", border_style="cyan"))

    # 2. Sector Rotation Table
    if reg.sector_rankings:
        sec_tbl = Table(title="Sector Rotation Matrix", box=box.SIMPLE, header_style="bold magenta")
        sec_tbl.add_column("Sector")
        sec_tbl.add_column("Status")
        sec_tbl.add_column("20D Ret", justify="right")
        sec_tbl.add_column("60D Ret", justify="right")
        sec_tbl.add_column("RS vs Bench", justify="right")
        sec_tbl.add_column(">50DMA Breadth", justify="right")
        for s in reg.sector_rankings:
            style = "green" if s.trend_status == "LEADING" else ("cyan" if s.trend_status == "IMPROVING" else "yellow" if s.trend_status == "WEAKENING" else "red")
            sec_tbl.add_row(
                s.sector,
                f"[{style}]{s.trend_status}[/]",
                f"{s.avg_return_20d:+.1f}%",
                f"{s.avg_return_60d:+.1f}%",
                f"{s.relative_strength_vs_bench:+.1f}%",
                f"{s.breadth_above_50dma:.0f}%",
            )
        con.print(sec_tbl)

    # 3. Trade Tickets
    if horizon_filter in (None, "intraday") and brief.intraday_tickets:
        con.print(_render_ticket_table("INTRADAY READY-TO-EXECUTE TRADE TICKETS (15m Microstructure)", brief.intraday_tickets, cur))
        for t in brief.intraday_tickets[:3]:
            if t.action.startswith("READY_"):
                con.print(
                    Panel(
                        "\n".join(f"• {r}" for r in t.reasons)
                        + "\n[bold yellow]Execution & Invalidation Rules:[/]\n"
                        + "\n".join(f"  - {inv}" for inv in t.invalidation_rules),
                        title=f"EXECUTION CARD: {t.symbol} ({t.action} | {t.setup_archetype})",
                        border_style="green" if t.direction == "LONG" else "red",
                    )
                )

    if horizon_filter in (None, "longterm") and brief.longterm_tickets:
        con.print(_render_ticket_table("LONG-TERM READY-TO-EXECUTE POSITION TICKETS (Stage-2 / VCP / RS)", brief.longterm_tickets, cur))
        for t in brief.longterm_tickets[:3]:
            if t.action.startswith("READY_"):
                con.print(
                    Panel(
                        "\n".join(f"• {r}" for r in t.reasons)
                        + "\n[bold yellow]Execution & Invalidation Rules:[/]\n"
                        + "\n".join(f"  - {inv}" for inv in t.invalidation_rules),
                        title=f"EXECUTION CARD: {t.symbol} ({t.action} | {t.setup_archetype})",
                        border_style="green",
                    )
                )

    # 4. Emerging Future Opportunities
    if horizon_filter is None and brief.future_opportunities:
        opp_tbl = Table(title="Emerging Future Opportunities (Pre-Breakout Radar)", box=box.SIMPLE, header_style="bold yellow")
        opp_tbl.add_column("Symbol", style="bold")
        opp_tbl.add_column("Horizon")
        opp_tbl.add_column("Setup Type")
        opp_tbl.add_column("Readiness", justify="right")
        opp_tbl.add_column("Trigger", justify="right")
        opp_tbl.add_column("Dist %", justify="right")
        opp_tbl.add_column("Days", justify="right")
        opp_tbl.add_column("Thesis")
        for o in brief.future_opportunities[:8]:
            opp_tbl.add_row(
                o.symbol,
                o.horizon,
                o.setup_type,
                f"{o.readiness_score:.0f}",
                f"{cur}{o.trigger_level:,.2f}",
                f"{o.distance_to_trigger_pct:.1f}%",
                str(o.persistence_days),
                o.thesis,
            )
        con.print(opp_tbl)

    # 5. Daily Learning Summary
    if horizon_filter is None:
        print_learning_report(brief.learning)


def print_learning_report(rep: LearningReport) -> None:
    con = _console()
    ap = rep.adaptive_params
    body = [
        f"Tickets Graded Today: [bold]{rep.graded_signals_count}[/]  |  "
        f"Cumulative Evaluated: [bold]{rep.cumulative_signals_evaluated}[/]  |  "
        f"Avg Realized R: [bold]{f'{rep.avg_realized_r:+.2f}R' if rep.avg_realized_r is not None else 'N/A'}[/]",
        f"Purged CV Intraday Meta-Model: AUC={rep.intraday_model_auc} | Brier={rep.intraday_model_brier}",
        f"Purged CV Long-Term Meta-Model: AUC={rep.longterm_model_auc} | Brier={rep.longterm_model_brier}",
        f"Feature Drift PSI: [bold]{rep.drift_psi}[/]  |  "
        f"Adapted ATR Stops: Intraday [bold]{ap.intraday_atr_stop_mult:.2f}x[/], Long-Term [bold]{ap.longterm_atr_stop_mult:.2f}x[/]  |  "
        f"RVOL Gate: [bold]{ap.min_rvol_gate:.2f}x[/]  |  Kelly Scale: [bold]{ap.kelly_scale:.2f}x[/]",
    ]
    if rep.mistake_counts:
        mc = ", ".join(f"{k}: {v}" for k, v in rep.mistake_counts.items())
        body.append(f"Mistake Taxonomy Counts: [yellow]{mc}[/]")
    if rep.drift_warning:
        body.append(f"[bold red]WARNING: {rep.drift_warning}[/]")
    body.append("[bold cyan]Daily Lessons Learned:[/]")
    body.extend(f"  • {lesson}" for lesson in rep.daily_lessons)
    con.print(Panel("\n".join(body), title="CONTINUOUS LEARNING & MISTAKE AUDIT", border_style="magenta"))


def print_backtest_summary(bt: BacktestSummary, cur: str) -> None:
    con = _console()
    body = (
        f"Profile: [bold]{bt.profile}[/]  |  Horizon: [bold]{bt.horizon}[/]  |  "
        f"Period: {bt.start_date} -> {bt.end_date}\n"
        f"Initial Capital: {cur}{bt.initial_capital:,.2f}  ->  Final Capital: [bold]{cur}{bt.final_capital:,.2f}[/]\n"
        f"Total Return: [bold]{bt.total_return_pct:+.2f}%[/]  |  CAGR: [bold]{bt.cagr_pct:+.2f}%[/]  |  "
        f"Benchmark Return: {bt.benchmark_return_pct:+.2f}%\n"
        f"Sharpe Ratio: [bold]{bt.sharpe_ratio:.2f}[/]  |  Max Drawdown: [red]{bt.max_drawdown_pct:.2f}%[/]  |  "
        f"Total Trades: {bt.total_trades}\n"
        f"Win Rate: [bold]{bt.win_rate_pct:.1f}%[/]  |  Profit Factor: [bold]{bt.profit_factor:.2f}[/]  |  "
        f"Net Expectancy: [bold]{bt.expectancy_r:+.3f}R[/]\n"
        f"Avg Winner MAE: {bt.avg_winner_mae_r:.2f}R  |  Avg Trade MFE: {bt.avg_mfe_r:.2f}R  |  "
        f"Total Friction/Costs Paid: [yellow]{cur}{bt.total_costs_paid:,.2f}[/]"
    )
    con.print(Panel(body, title="COST-AWARE WALK-FORWARD BACKTEST", border_style="green" if bt.total_return_pct >= 0 else "red"))


def render_markdown_report(brief: IntelligenceBrief) -> str:
    cur = brief.currency_symbol
    reg = brief.regime
    ap = brief.learning.adaptive_params
    lines: list[str] = [
        f"# Market Intelligence & Trade Tickets — {brief.profile_name}",
        "",
        f"- **Generated (UTC):** `{brief.generated_at}`",
        f"- **Data Provider:** `{brief.provider_name}`",
        f"- **Reference Capital:** `{cur}{brief.capital_used:,.2f}`",
        f"- **Market Regime:** `{reg.benchmark_trend}` | **Volatility:** `{reg.volatility_regime}` ({reg.volatility_value}) | **Exposure Cap:** `{reg.risk_exposure_cap_pct:.0f}%`",
        f"- **Intraday Playbook:** {reg.recommended_intraday_style}",
        f"- **Long-Term Stance:** {reg.recommended_longterm_stance}",
        "",
        "## Where to Trade (Sector Rotation)",
        "",
        "| Sector | Status | 20D Ret | 60D Ret | RS vs Bench | >50DMA Breadth |",
        "| :--- | :--- | ---: | ---: | ---: | ---: |",
    ]
    for s in reg.sector_rankings:
        lines.append(
            f"| {s.sector} | **{s.trend_status}** | {s.avg_return_20d:+.1f}% | {s.avg_return_60d:+.1f}% | "
            f"{s.relative_strength_vs_bench:+.1f}% | {s.breadth_above_50dma:.0f}% |"
        )

    def _add_ticket_section(heading: str, tickets: list[TradeTicket]) -> None:
        lines.extend(
            [
                "",
                f"## {heading}",
                "",
                "| Symbol | Action | Archetype | Feas | Meta P(Win) | Net E[R] | Entry Zone | Stop Loss | T1 | T2 | Qty | Max Loss |",
                "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for t in tickets:
            lines.append(
                f"| **{t.symbol}** | `{t.action}` | {t.setup_archetype} | {t.feasibility_score:.0f}% | "
                f"{t.meta_probability*100:.0f}% | {t.expected_r_net:+.2f}R | "
                f"{cur}{t.entry_zone[0]:,.2f}–{cur}{t.entry_zone[1]:,.2f} | {cur}{t.stop_loss:,.2f} | "
                f"{cur}{t.target_1:,.2f} | {cur}{t.target_2:,.2f} | {t.suggested_quantity} | {cur}{t.max_loss_amount:,.0f} |"
            )
        for t in tickets:
            if t.action.startswith("READY_"):
                lines.extend(
                    [
                        "",
                        f"### Execution Card: `{t.symbol}` ({t.action} — {t.setup_archetype})",
                        f"- **Time Stop:** {t.time_stop}",
                        f"- **Capital Allocated:** {cur}{t.capital_required:,.2f} ({t.suggested_position_pct:.1f}%) | **Fractional Kelly:** {t.kelly_fraction_used:.3f}",
                        "- **Evidence:** " + " ; ".join(t.reasons),
                        "- **Invalidation Rules:** " + " ; ".join(t.invalidation_rules),
                    ]
                )
                if t.risks:
                    lines.append("- **Risk Notes:** " + " ; ".join(t.risks))

    _add_ticket_section("Intraday Ready-to-Execute Trade Tickets", brief.intraday_tickets)
    _add_ticket_section("Long-Term Ready-to-Execute Position Tickets", brief.longterm_tickets)

    lines.extend(
        [
            "",
            "## Emerging Future Opportunities (Pre-Breakout Radar)",
            "",
            "| Symbol | Horizon | Setup | Readiness | Trigger | Invalidation | Dist | Days | Thesis |",
            "| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |",
        ]
    )
    for o in brief.future_opportunities:
        lines.append(
            f"| **{o.symbol}** | {o.horizon} | {o.setup_type} | {o.readiness_score:.0f} | "
            f"{cur}{o.trigger_level:,.2f} | {cur}{o.invalidation_level:,.2f} | {o.distance_to_trigger_pct:.1f}% | "
            f"{o.persistence_days} | {o.thesis} |"
        )

    lines.extend(
        [
            "",
            "## Daily Learning & Mistake Audit",
            "",
            f"- **Tickets Graded Today:** {brief.learning.graded_signals_count} (Cumulative: {brief.learning.cumulative_signals_evaluated})",
            f"- **Purged CV AUC / Brier:** Intraday `{brief.learning.intraday_model_auc}` / `{brief.learning.intraday_model_brier}` | Long-Term `{brief.learning.longterm_model_auc}` / `{brief.learning.longterm_model_brier}`",
            f"- **Feature Drift PSI:** `{brief.learning.drift_psi}`",
            f"- **Adapted Controls:** Intraday ATR Stop `{ap.intraday_atr_stop_mult:.2f}x` | Long-Term ATR Stop `{ap.longterm_atr_stop_mult:.2f}x` | RVOL Gate `{ap.min_rvol_gate:.2f}x` | Kelly Scale `{ap.kelly_scale:.2f}x`",
        ]
    )
    if brief.learning.drift_warning:
        lines.append(f"- **Drift / Circuit Breaker Alert:** {brief.learning.drift_warning}")
    for lesson in brief.learning.daily_lessons:
        lines.append(f"- {lesson}")

    lines.append("")
    return "\n".join(lines)
