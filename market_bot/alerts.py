"""Optional Telegram / Webhook trade-ticket dispatcher (activates only when env vars are configured)."""

from __future__ import annotations

import os
import requests

from market_bot.models import IntelligenceBrief


def format_alert_message(brief: IntelligenceBrief) -> str:
    c = brief.currency_symbol
    lines = [
        f"MARKET BOT BRIEF — {brief.profile_name}",
        f"Regime: {brief.regime.benchmark_trend} | Vol: {brief.regime.volatility_regime} | Exposure Cap: {brief.regime.risk_exposure_cap_pct:.0f}%",
        "",
        "READY INTRADAY TICKETS:",
    ]
    ready_intra = [t for t in brief.intraday_tickets if t.action.startswith("READY_")]
    if ready_intra:
        for t in ready_intra[:4]:
            lines.append(
                f"• {t.symbol} [{t.action} | {t.setup_archetype}] Entry {c}{t.entry_zone[0]:.2f}-{t.entry_zone[1]:.2f} "
                f"| SL {c}{t.stop_loss:.2f} | T1 {c}{t.target_1:.2f} | T2 {c}{t.target_2:.2f} "
                f"| Qty {t.suggested_quantity} (Feas {t.feasibility_score:.0f}%, E={t.expected_r_net:+.2f}R)"
            )
    else:
        lines.append("• No high-feasibility intraday tickets passed strict gates.")

    lines.append("")
    lines.append("READY LONG-TERM TICKETS:")
    ready_long = [t for t in brief.longterm_tickets if t.action.startswith("READY_")]
    if ready_long:
        for t in ready_long[:4]:
            lines.append(
                f"• {t.symbol} [{t.action} | {t.setup_archetype}] Entry {c}{t.entry_zone[0]:.2f}-{t.entry_zone[1]:.2f} "
                f"| SL {c}{t.stop_loss:.2f} | T1 {c}{t.target_1:.2f} | T2 {c}{t.target_2:.2f} "
                f"| Qty {t.suggested_quantity} (Feas {t.feasibility_score:.0f}%, E={t.expected_r_net:+.2f}R)"
            )
    else:
        lines.append("• No high-feasibility long-term tickets passed strict gates.")

    if brief.learning.drift_warning:
        lines.extend(["", f"ALERT: {brief.learning.drift_warning}"])

    return "\n".join(lines)


def dispatch_alerts(brief: IntelligenceBrief) -> list[str]:
    """Send trade-ticket brief to Telegram and/or Webhook if env vars are set. Returns list of channels sent."""
    sent: list[str] = []
    msg = format_alert_message(brief)

    tg_token = os.getenv("TELEGRAM_BOT_TOKEN")
    tg_chat = os.getenv("TELEGRAM_CHAT_ID")
    if tg_token and tg_chat:
        try:
            resp = requests.post(
                f"https://api.telegram.org/bot{tg_token}/sendMessage",
                json={"chat_id": tg_chat, "text": msg},
                timeout=10,
            )
            if resp.status_code == 200:
                sent.append("telegram")
        except Exception:
            pass

    webhook = os.getenv("ALERT_WEBHOOK_URL")
    if webhook:
        try:
            resp = requests.post(webhook, json={"content": msg, "text": msg}, timeout=10)
            if 200 <= resp.status_code < 300:
                sent.append("webhook")
        except Exception:
            pass

    return sent
