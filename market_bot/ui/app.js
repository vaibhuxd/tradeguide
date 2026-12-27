/* TradeGuide — Pure Plain-English Company Trade Planner
 * Zero jargon by default. Works seamlessly on GitHub Pages (100% static + pre-bundled charts),
 * Netlify, and the local Python server (`python -m market_bot serve`).
 */

const COMPANY_NAMES = {
  "^NSEI": "NIFTY 50 Index",
  "^NSEBANK": "Bank NIFTY Index",
  "NIFTYBEES.NS": "Nifty 50 Index ETF (NiftyBeES)",
  "GOLDBEES.NS": "Gold ETF (GoldBeES)",
  "TCS.NS": "Tata Consultancy Services (TCS)",
  "INFY.NS": "Infosys",
  "HCLTECH.NS": "HCL Technologies",
  "WIPRO.NS": "Wipro",
  "HDFCBANK.NS": "HDFC Bank",
  "ICICIBANK.NS": "ICICI Bank",
  "SBIN.NS": "State Bank of India (SBI)",
  "KOTAKBANK.NS": "Kotak Mahindra Bank",
  "BAJFINANCE.NS": "Bajaj Finance",
  "RELIANCE.NS": "Reliance Industries",
  "LT.NS": "Larsen & Toubro (L&T)",
  "NTPC.NS": "NTPC",
  "ONGC.NS": "ONGC",
  "TATAMOTORS.NS": "Tata Motors",
  "M&M.NS": "Mahindra & Mahindra",
  "MARUTI.NS": "Maruti Suzuki",
  "ITC.NS": "ITC",
  "HINDUNILVR.NS": "Hindustan Unilever (HUL)",
  "SUNPHARMA.NS": "Sun Pharma",
  "CIPLA.NS": "Cipla",
  "DRREDDY.NS": "Dr. Reddy's Laboratories",
  "TATASTEEL.NS": "Tata Steel",
  "HINDALCO.NS": "Hindalco Industries",
  "SPY": "S&P 500 Index ETF (SPY)",
  "QQQ": "Nasdaq 100 Tech ETF (QQQ)",
  "IWM": "US Small-Cap ETF (IWM)",
  "GLD": "Gold ETF (GLD)",
  "TLT": "US 20-Year Treasury Bond ETF",
  "NVDA": "NVIDIA",
  "MSFT": "Microsoft",
  "AAPL": "Apple",
  "GOOGL": "Google (Alphabet)",
  "META": "Meta Platforms",
  "AMZN": "Amazon",
  "JPM": "JPMorgan Chase",
  "GS": "Goldman Sachs",
  "V": "Visa",
  "XOM": "Exxon Mobil",
  "CAT": "Caterpillar",
  "GE": "GE Aerospace",
  "UNH": "UnitedHealth Group",
  "LLY": "Eli Lilly",
  "GC=F": "Gold Futures",
  "SI=F": "Silver Futures",
  "CL=F": "Crude Oil Futures",
};

const state = {
  profiles: [],
  profileDetails: {},
  profile: "india_nse",
  brief: null,
  bundledCharts: {}, // loaded from data/charts_<profile>.json for instant zero-backend GitHub Pages charts
  chartCache: {},
  executions: [],
  selectedKey: null,
  horizonMode: "longterm", // longterm | intraday | all
  filter: "ready", // ready | all
  search: "",
  isStaticCloud: false,
  closingExecId: null,
};

const $ = (id) => document.getElementById(id);

function companyName(sym) {
  return COMPANY_NAMES[sym] || sym.replace(".NS", "").replace(".BO", "");
}

function cleanTicker(sym) {
  return sym.replace(".NS", "").replace(".BO", "");
}

function cur() {
  return state.brief?.currency_symbol || state.profileDetails[state.profile]?.currency_symbol || "₹";
}

function fmtMoney(v, decimals = 2) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "N/A";
  return cur() + Number(v).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 3200);
}

function copyText(text, label = "Copied!") {
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(text).then(() => showToast(label)).catch(() => fallbackCopy(text, label));
  } else {
    fallbackCopy(text, label);
  }
}

function fallbackCopy(text, label) {
  const ta = document.createElement("textarea");
  ta.value = text;
  document.body.appendChild(ta);
  ta.select();
  document.execCommand("copy");
  ta.remove();
  showToast(label);
}

function addTradingDays(isoStr, tradingDays) {
  const d = isoStr ? new Date(isoStr) : new Date();
  let added = 0;
  while (added < tradingDays) {
    d.setDate(d.getDate() + 1);
    const day = d.getDay();
    if (day !== 0 && day !== 6) added += 1;
  }
  return d.toLocaleDateString(undefined, { day: "2-digit", month: "short", year: "numeric" });
}

function getAllTickets() {
  if (!state.brief) return [];
  const lt = state.brief.all_longterm?.length ? state.brief.all_longterm : (state.brief.longterm_tickets || []);
  const intra = state.brief.all_intraday?.length ? state.brief.all_intraday : (state.brief.intraday_tickets || []);
  return [...lt, ...intra];
}

function ticketKey(t) {
  return `${t.horizon}|${t.symbol}`;
}

function getSelectedTicket() {
  return getAllTickets().find((t) => ticketKey(t) === state.selectedKey) || null;
}

/** Calculate exact shares, money invested, profit at Target 1 & Target 2, and max loss from user's budget */
function computeSimpleSizing(t) {
  const capital = Math.max(1000, Number($("capitalInput").value) || state.brief?.capital_used || 1000000);
  const riskPct = Math.max(0.25, Math.min(3.0, Number($("riskPctInput").value) || 1.0));
  const regimeCap = (state.brief?.regime?.risk_exposure_cap_pct || 100) / 100;
  const entry = t.current_price;
  const riskUnit = Math.max(Math.abs(entry - t.stop_loss), entry * 0.002);

  const cbMult = state.brief?.learning?.adaptive_params?.circuit_breaker_active ? 0.5 : 1.0;
  const kellyScale = state.brief?.learning?.adaptive_params?.kelly_scale || 0.35;
  const blendedR = 0.5 * t.risk_reward_t1 + 0.5 * t.risk_reward_t2;
  const fullKelly = Math.max(0, t.meta_probability - (1 - t.meta_probability) / Math.max(0.5, blendedR));
  const fracKelly = fullKelly * kellyScale * cbMult;
  const maxRiskFrac = (riskPct / 100) * regimeCap;
  const effRiskFrac = t.direction === "NEUTRAL" ? 0 : Math.min(fracKelly > 0 ? fracKelly : maxRiskFrac * 0.5, maxRiskFrac);

  const qtyByRisk = Math.floor((capital * effRiskFrac) / riskUnit);
  const qtyByCap = Math.floor((capital * 0.15 * regimeCap) / Math.max(entry, 0.01));
  const qty = t.direction === "NEUTRAL" ? 0 : Math.max(0, Math.min(qtyByRisk, qtyByCap));

  const halfQty = Math.floor(qty / 2);
  const remQty = qty - halfQty;
  const capReq = qty * entry;
  const maxLoss = qty * riskUnit;
  const feeBuf = entry * (t.horizon === "intraday" ? 0.0018 : 0.0032);
  const breakevenPrice = t.direction === "SHORT" ? entry - feeBuf : entry + feeBuf;
  const profitT1Half = halfQty * Math.abs(t.target_1 - entry);
  const totalProfit = profitT1Half + remQty * Math.abs(t.target_2 - entry);
  const returnPct = capReq > 0 ? (totalProfit / capReq) * 100 : 0;

  return {
    capital,
    entry,
    riskUnit,
    qty,
    halfQty,
    remQty,
    capReq,
    posPct: (capReq / capital) * 100,
    maxLoss,
    maxLossPct: (maxLoss / capital) * 100,
    breakevenPrice,
    profitT1Half,
    totalProfit,
    returnPct,
  };
}

/** Translate every technical signal into crystal-clear everyday English */
function buildPlainEnglishPlan(t, sz) {
  const name = companyName(t.symbol);
  const ticker = cleanTicker(t.symbol);
  const isIndia = t.symbol.endsWith(".NS") || t.symbol.endsWith(".BO");
  const marketPlace = isIndia ? "Indian Stock Market (NSE)" : t.symbol.includes("=F") ? "Commodities Market" : "US Stock Market";
  const isReady = t.action.startsWith("READY_");
  const isLong = t.direction === "LONG";
  const isShort = t.direction === "SHORT";
  const isIntra = t.horizon === "intraday";
  const [ezLo, ezHi] = t.entry_zone;
  const inZone = t.current_price >= ezLo && t.current_price <= ezHi;

  // Timing strings in plain English
  const enterTime = isIntra
    ? (isIndia ? "Today between 9:30 AM and 2:15 PM IST" : "Today between 9:45 AM and 2:30 PM EST")
    : (inZone ? "Right now (price is inside the good buy zone)" : `Wait until price enters ${fmtMoney(ezLo)} – ${fmtMoney(ezHi)}`);
  const closeByShort = isIntra
    ? (isIndia ? "Today by 3:10 PM IST" : "Today by 3:45 PM EST")
    : `By ${addTradingDays(state.brief?.generated_at, 60)} (or earlier when target hits)`;
  const closeByCompact = isIntra
    ? (isIndia ? "Close by 3:10 PM today" : "Close by 3:45 PM today")
    : `Hold up to ${addTradingDays(state.brief?.generated_at, 60)}`;

  // Verdict badge & plain-English instruction paragraphs
  let verdictLabel = "SKIP FOR NOW";
  let verdictPillClass = "vp-skip";
  let heroClass = "verdict-avoid";
  let p1 = "";
  let p2 = "";
  let p3 = "";

  if (isReady && isLong) {
    verdictLabel = inZone ? "BUY RIGHT NOW" : "READY TO BUY (SET PRICE)";
    verdictPillClass = "vp-buy";
    heroClass = "";
    p1 = isIntra
      ? `<strong>When to enter:</strong> Buy <strong>${sz.qty} shares of ${name}</strong> (${ticker}) ${enterTime} while the price is between <strong>${fmtMoney(ezLo)} and ${fmtMoney(ezHi)}</strong> (total investment: <strong>${fmtMoney(sz.capReq, 0)}</strong>).`
      : `<strong>When to enter:</strong> Buy <strong>${sz.qty} shares of ${name}</strong> (${ticker}) ${inZone ? "right now" : "once it reaches the buy zone"} between <strong>${fmtMoney(ezLo)} and ${fmtMoney(ezHi)}</strong> over the next 1 to 5 market days (total investment: <strong>${fmtMoney(sz.capReq, 0)}</strong>).`;
    p2 = `<strong>When to sell &amp; book profit:</strong> Sell your first half (<strong>${sz.halfQty} shares</strong>) when the price reaches <strong>${fmtMoney(t.target_1)}</strong> to lock <strong>+${fmtMoney(sz.profitT1Half, 0)}</strong> cash profit, and immediately move your safety exit up to <strong>${fmtMoney(sz.breakevenPrice)}</strong> so the remaining shares cannot lose money. Sell the rest (<strong>${sz.remQty} shares</strong>) at <strong>${fmtMoney(t.target_2)}</strong> — or exit ${closeByShort} — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0)} (+${sz.returnPct.toFixed(1)}%)</strong>.`;
    p3 = `<strong>Safety protection:</strong> Right after buying, set an automatic safety exit at <strong>${fmtMoney(t.stop_loss)}</strong>. No stock move is ever 100% guaranteed, so if the stock drops instead of rising, this automatically caps your loss at <strong>${fmtMoney(sz.maxLoss, 0)} (${sz.maxLossPct.toFixed(2)}% of your budget)</strong>.`;
  } else if (isReady && isShort) {
    verdictLabel = "SAME-DAY DROP TRADE (SELL FIRST)";
    verdictPillClass = "vp-short";
    heroClass = "verdict-short";
    p1 = `<strong>When to enter:</strong> Open a <strong>Same-Day Drop Trade (Short Sell)</strong> on <strong>${sz.qty} shares of ${name}</strong> (${ticker}) ${enterTime} near <strong>${fmtMoney(sz.entry)}</strong> (valid range: <strong>${fmtMoney(ezLo)} – ${fmtMoney(ezHi)}</strong>). <em>This setup profits if the price falls today. If you only want regular Buy-Low-Sell-High trades, switch "Trade Timeframe" at the top to Long-Term.</em>`;
    p2 = `<strong>When to close &amp; book profit:</strong> Buy back half (<strong>${sz.halfQty} shares</strong>) if the price drops to <strong>${fmtMoney(t.target_1)}</strong> to lock <strong>+${fmtMoney(sz.profitT1Half, 0)}</strong> profit and move your safety exit down to <strong>${fmtMoney(sz.breakevenPrice)}</strong>. Close the rest at <strong>${fmtMoney(t.target_2)}</strong> — and <strong>close everything ${closeByShort}</strong> — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0)}</strong>.`;
    p3 = `<strong>Safety protection:</strong> Set an automatic safety exit at <strong>${fmtMoney(t.stop_loss)}</strong> right away. If the price goes up instead of down, your loss is strictly limited to <strong>${fmtMoney(sz.maxLoss, 0)}</strong>.`;
  } else if (t.action === "WATCHLIST" && t.direction !== "NEUTRAL") {
    verdictLabel = "WAIT — NOT QUITE READY";
    verdictPillClass = "vp-wait";
    heroClass = "verdict-avoid";
    p1 = `<strong>What to do:</strong> <strong>Wait before trading ${name}.</strong> It is showing early signs of a ${isLong ? "rise" : "drop"}, but the price or buying strength is not strong enough yet to enter safely.`;
    p2 = `<strong>What to watch for:</strong> Wait for it to move cleanly into <strong>${fmtMoney(ezLo)} – ${fmtMoney(ezHi)}</strong> with stronger activity, or pick one of the green <strong>BUY RIGHT NOW</strong> companies on the left.`;
    p3 = `<strong>Safety rule:</strong> Skipping weak or uncertain setups is the #1 way to protect your profits.`;
  } else {
    verdictLabel = "SKIP THIS COMPANY FOR NOW";
    verdictPillClass = "vp-skip";
    heroClass = "verdict-avoid";
    p1 = `<strong>What to do:</strong> <strong>Do not trade ${name} right now.</strong> The price is currently moving sideways or downward without a clear profit opportunity.`;
    p2 = `<strong>Better option:</strong> Choose one of the green <strong>BUY RIGHT NOW</strong> companies in the left list where the trend and profit potential are already in your favor.`;
    p3 = `<strong>Why we say skip:</strong> Forcing a trade on a choppy company usually leads to small losses. Wait until ${name} turns strong again.`;
  }

  // Plain-English bullet points explaining WHY
  const simpleReasons = [];
  const f = t.factor_scores || {};
  if ((f.trend_template ?? 0) >= 0.4) simpleReasons.push("The company has been in a steady, healthy upward trend over the past several months.");
  else if ((f.trend_template ?? 0) <= -0.3) simpleReasons.push("The stock has been in a downward trend recently — risky to buy right now.");
  if ((f.relative_strength ?? 0) >= 0.25) simpleReasons.push("It is performing better than the overall stock market right now.");
  if ((f.base_vcp_quality ?? 0) >= 0.5) simpleReasons.push("Price swings have calmed down near a strong launch point (often happens before a move up).");
  if ((f.orb_breakout ?? 0) >= 0.5) simpleReasons.push("Price broke above today's opening high with strong buying activity.");
  else if ((f.orb_breakout ?? 0) <= -0.5) simpleReasons.push("Price dropped below today's opening low with strong selling pressure.");
  if ((f.rvol_confirmation ?? 0) >= 0.25) simpleReasons.push("More traders than usual are actively trading this company today.");
  if ((f.liquidity_sweep ?? 0) >= 0.4) simpleReasons.push("Big institutional buyers appear to have stepped in right after a quick dip.");
  if (t.feasibility_score >= 85) simpleReasons.push(`Very clean setup quality (${t.feasibility_score}/100) with easy buying/selling and low fee drag.`);
  if ((t.catalysts || []).length) simpleReasons.push(`Recent news activity detected (${t.catalysts.map((c) => c.toLowerCase().replace("_", " ")).join(", ")}).`);
  if (!simpleReasons.length) simpleReasons.push("Mixed signals right now — no strong advantage to entering at this moment.");

  // Copyable plain-English summary
  const copySummary = [
    `TRADE PLAN FOR ${name.toUpperCase()} (${ticker}) — ${marketPlace}`,
    `VERDICT: ${verdictLabel}`,
    `WHEN TO START: ${enterTime}`,
    `BUY / ENTRY PRICE: ${fmtMoney(sz.entry)} (Valid range: ${fmtMoney(ezLo)} to ${fmtMoney(ezHi)})`,
    `HOW MANY SHARES: ${sz.qty} shares (${fmtMoney(sz.capReq, 0)} out of your ${fmtMoney(sz.capital, 0)} budget)`,
    `STEP 1 PROFIT BOOK: Close ${sz.halfQty} shares at ${fmtMoney(t.target_1)} (+${fmtMoney(sz.profitT1Half, 0)}) & move safety exit to ${fmtMoney(sz.breakevenPrice)}`,
    `STEP 2 FINAL PROFIT: Close ${sz.remQty} shares at ${fmtMoney(t.target_2)} (+${fmtMoney(sz.totalProfit, 0)} total profit)`,
    `LATEST EXIT DEADLINE: ${closeByShort}`,
    `SAFETY EXIT (MAX LOSS): Auto-exit at ${fmtMoney(t.stop_loss)} (max possible loss: ${fmtMoney(sz.maxLoss, 0)})`,
  ].join("\n");

  return {
    name,
    ticker,
    marketPlace,
    isReady,
    isLong,
    isShort,
    isIntra,
    inZone,
    enterTime,
    closeByShort,
    closeByCompact,
    verdictLabel,
    verdictPillClass,
    heroClass,
    p1,
    p2,
    p3,
    simpleReasons,
    copySummary,
  };
}

function moodLabel(trend) {
  if (trend === "BULLISH") return { text: "Market Mood: Positive (Good for Buying)", cls: "b-long" };
  if (trend === "BEARISH") return { text: "Market Mood: Weak (Be Extra Careful)", cls: "b-short" };
  return { text: "Market Mood: Mixed / Sideways (Be Selective)", cls: "b-watch" };
}

function industryLabel(status) {
  if (status === "LEADING") return { text: "Strong & Leading", cls: "b-long" };
  if (status === "IMPROVING") return { text: "Turning Strong", cls: "b-info" };
  if (status === "WEAKENING") return { text: "Slowing Down", cls: "b-watch" };
  return { text: "Weak — Avoid", cls: "b-short" };
}

function renderTopAndKpis() {
  const b = state.brief;
  if (!b) return;
  const r = b.regime;
  const l = b.learning;
  const all = getAllTickets().filter((t) => state.horizonMode === "all" || t.horizon === state.horizonMode);
  const ready = all.filter((t) => t.action.startsWith("READY_"));
  const mood = moodLabel(r.benchmark_trend);

  $("readyCountBadge").textContent = ready.length;
  $("radarCountBadge").textContent = (b.future_opportunities || []).length;
  $("openExecBadge").textContent = state.executions.filter((e) => e.status === "OPEN").length;
  $("lastUpdatedMeta").textContent = `Updated: ${b.generated_at.replace("T", " ").slice(0, 16)} UTC`;

  $("regimeStrip").innerHTML = `
    <span class="badge ${mood.cls}">${mood.text}</span>
    <span>${companyName(r.benchmark_symbol)}: <strong>${fmtMoney(r.benchmark_price)}</strong></span>`;

  if (l.drift_warning) {
    $("alertBanner").innerHTML = `<span><strong>Auto Safety Notice:</strong> Market behavior shifted recently, so the bot automatically reduced suggested share sizes to protect your money.</span><span class="badge b-watch">Extra Safe Sizing On</span>`;
    $("alertBanner").classList.remove("hidden");
  } else {
    $("alertBanner").classList.add("hidden");
  }

  const bestIndustries = (r.sector_rankings || []).filter((s) => s.trend_status === "LEADING").map((s) => s.sector).slice(0, 2).join(", ") || "Be Selective";
  const topPick = ready[0];
  const topPickText = topPick ? `${companyName(topPick.symbol)}` : "Wait for stronger setup";

  $("deskKpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Companies Ready Right Now</div>
      <div class="kpi-value" style="color:var(--green)">${ready.length} Ready</div>
      <div class="kpi-sub">Top Pick: <strong>${topPickText}</strong></div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Best Industries Today</div>
      <div class="kpi-value" style="font-size:14.5px;margin-top:6px">${bestIndustries}</div>
      <div class="kpi-sub">${r.breadth_above_50dma}% of tracked companies are trending up</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Simple Profit-Lock Rule</div>
      <div class="kpi-value" style="font-size:15px;margin-top:6px">Book Half → Protect Rest</div>
      <div class="kpi-sub">Lock cash at Target 1, then move Safety Stop to entry</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Automatic Risk Guardrail</div>
      <div class="kpi-value" style="font-size:15px;margin-top:6px">Max ${$("riskPctInput").value}% Loss / Trade</div>
      <div class="kpi-sub">Bot tracks mistakes daily &amp; adjusts safety stops</div>
    </div>`;
}

function renderQueue() {
  const all = getAllTickets().filter((t) => state.horizonMode === "all" || t.horizon === state.horizonMode);
  const q = state.search.trim().toLowerCase();
  const filtered = all.filter((t) => {
    const cname = companyName(t.symbol).toLowerCase();
    if (q && !cname.includes(q) && !t.symbol.toLowerCase().includes(q) && !t.sector.toLowerCase().includes(q)) {
      return false;
    }
    if (state.filter === "ready") return t.action.startsWith("READY_");
    return true;
  });

  filtered.sort((a, b) => {
    const ta = a.action.startsWith("READY_") ? 2 : a.action === "WATCHLIST" ? 1 : 0;
    const tb = b.action.startsWith("READY_") ? 2 : b.action === "WATCHLIST" ? 1 : 0;
    if (tb !== ta) return tb - ta;
    return b.expected_r_net - a.expected_r_net;
  });

  const container = $("ticketQueue");
  if (!filtered.length) {
    container.innerHTML = `<div class="empty-state" style="padding:24px">No companies match this filter. Click <strong>"All Companies"</strong> above to inspect any stock.</div>`;
    return;
  }

  if (!state.selectedKey || !filtered.some((t) => ticketKey(t) === state.selectedKey)) {
    state.selectedKey = ticketKey(filtered[0]);
  }

  container.innerHTML = filtered
    .map((t) => {
      const sz = computeSimpleSizing(t);
      const plan = buildPlainEnglishPlan(t, sz);
      const isSel = ticketKey(t) === state.selectedKey;
      const shortBadge = t.action === "READY_LONG"
        ? `<span class="badge b-long">BUY NOW</span>`
        : t.action === "READY_SHORT"
          ? `<span class="badge b-short">DROP TRADE</span>`
          : t.action === "WATCHLIST"
            ? `<span class="badge b-watch">WAIT</span>`
            : `<span class="badge b-muted">SKIP</span>`;

      return `
        <div class="ticket-item ${isSel ? "selected" : ""}" data-key="${ticketKey(t)}">
          <div class="ti-top">
            <div class="ti-sym">${plan.name}</div>
            ${shortBadge}
          </div>
          <div class="ti-meta">${plan.ticker} • ${t.sector} • ${plan.isIntra ? "Same-Day" : "Long-Term"}</div>
          <div class="ti-grid">
            <div class="ti-cell"><span>Current Price</span><strong>${fmtMoney(t.current_price)}</strong></div>
            <div class="ti-cell"><span>Target Profit</span><strong class="${plan.isReady ? "pos" : "muted"}">${plan.isReady ? "+" + fmtMoney(sz.totalProfit, 0) : "Wait"}</strong></div>
            <div class="ti-cell"><span>Safety Stop</span><strong class="neg">${fmtMoney(t.stop_loss)}</strong></div>
          </div>
          <div class="ti-until">
            <span>${plan.closeByCompact}</span>
            <span>Quality: <strong>${t.feasibility_score}/100</strong></span>
          </div>
        </div>`;
    })
    .join("");

  container.querySelectorAll(".ticket-item").forEach((el) => {
    el.onclick = () => {
      state.selectedKey = el.dataset.key;
      renderQueue();
      renderWorkbench();
    };
  });
}

async function renderWorkbench() {
  const t = getSelectedTicket();
  const pane = $("workbenchPane");
  if (!t) {
    pane.innerHTML = `<div class="empty-state">Select a company on the left to get its plain-English trade plan.</div>`;
    return;
  }

  const sz = computeSimpleSizing(t);
  const plan = buildPlainEnglishPlan(t, sz);
  const sideWord = plan.isShort ? "Short Sell" : "Buy";
  const exitWord = plan.isShort ? "Buy Back" : "Sell";

  pane.innerHTML = `
    <!-- HERO PLAIN-ENGLISH ACTION CARD -->
    <div class="hero-plan ${plan.heroClass}">
      <div class="hero-verdict-row">
        <div>
          <div class="hero-company">${plan.name}</div>
          <div class="hero-ticker-sub">${plan.ticker} • ${plan.marketPlace} • ${t.sector} • ${plan.isIntra ? "Same-Day Trade (Close Today)" : "Long-Term Trade (Weeks to Months)"}</div>
        </div>
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <div class="wb-price">${fmtMoney(t.current_price)}</div>
          <span class="verdict-pill ${plan.verdictPillClass}">${plan.verdictLabel}</span>
        </div>
      </div>

      <div class="plain-brief">
        <p>${plan.p1}</p>
        <p>${plan.p2}</p>
        <p>${plan.p3}</p>
      </div>

      <div class="simple-tiles">
        <div class="simple-tile t-when">
          <div class="st-label">1. When to Enter</div>
          <div class="st-val" style="color:var(--cyan)">${plan.isReady ? (plan.inZone ? "Right Now" : "At Buy Zone") : "Wait / Skip"}</div>
          <div class="st-detail">${plan.enterTime}</div>
        </div>
        <div class="simple-tile t-size">
          <div class="st-label">2. How Much to Put In</div>
          <div class="st-val">${sz.qty} Shares</div>
          <div class="st-detail">${fmtMoney(sz.capReq, 0)} (${sz.posPct.toFixed(1)}% of your ${fmtMoney(sz.capital, 0)})</div>
        </div>
        <div class="simple-tile t-profit">
          <div class="st-label">3. When to Sell &amp; Profit</div>
          <div class="st-val pos">+${fmtMoney(sz.totalProfit, 0)}</div>
          <div class="st-detail">Half @ ${fmtMoney(t.target_1)} (+${fmtMoney(sz.profitT1Half, 0)}) • Rest @ ${fmtMoney(t.target_2)} • Latest: ${plan.closeByShort}</div>
        </div>
        <div class="simple-tile t-safety">
          <div class="st-label">4. Safety Stop (Max Loss)</div>
          <div class="st-val neg">${fmtMoney(t.stop_loss)}</div>
          <div class="st-detail">Auto-exit so max loss stays under ${fmtMoney(sz.maxLoss, 0)} (${sz.maxLossPct.toFixed(2)}%)</div>
        </div>
      </div>
    </div>

    <!-- CLEAN PRICE CHART WITH PLAIN-ENGLISH LABELS -->
    <div class="card">
      <div class="card-head" style="margin-bottom:8px">
        <div>
          <h3>Visual Price Map for ${plan.name}</h3>
          <p class="muted">Blue = Where to Enter • Green = Profit Targets • Red = Automatic Safety Stop</p>
        </div>
        <span class="badge b-info">${plan.isIntra ? "Recent 15-Min Price Moves" : "Last 6 Months Daily Price"}</span>
      </div>
      <canvas id="priceChartCanvas" width="960" height="300" class="chart-canvas"></canvas>
    </div>

    <!-- STEP-BY-STEP BROKER GUIDE + PLAIN REASONS -->
    <div class="order-workbench">
      <div class="card">
        <div class="card-head" style="margin-bottom:6px">
          <div>
            <h3>Step-by-Step: Exactly What to Click in Your Broker App</h3>
            <p class="muted">Follow these 4 steps in order — works on Zerodha, Groww, Upstox, Dhan, Robinhood, or any broker.</p>
          </div>
        </div>

        <div class="step-card-list">
          <div class="step-item">
            <div class="step-left">
              <div class="step-badge">1</div>
              <div class="step-text">
                <strong>${sideWord} ${sz.qty} shares of ${plan.name} (${plan.ticker}) near ${fmtMoney(sz.entry)}</strong>
                <span>Valid price range: ${fmtMoney(t.entry_zone[0])} to ${fmtMoney(t.entry_zone[1])} • Use ${plan.isIntra ? "Intraday" : "Delivery / Regular"} order.</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep1">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--red-soft);color:var(--red)">2</div>
              <div class="step-text">
                <strong>Immediately set a Stop-Loss ${exitWord} for all ${sz.qty} shares at ${fmtMoney(t.stop_loss)}</strong>
                <span>This is your safety net. If the stock moves against you, it exits automatically (max loss ${fmtMoney(sz.maxLoss, 0)}).</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep2">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--green-soft);color:var(--green)">3</div>
              <div class="step-text">
                <strong>Lock Half Your Profit: ${exitWord} ${sz.halfQty} shares at ${fmtMoney(t.target_1)} (+${fmtMoney(sz.profitT1Half, 0)})</strong>
                <span>As soon as that completes, move your Stop-Loss on the remaining ${sz.remQty} shares to <strong>${fmtMoney(sz.breakevenPrice)}</strong> so you cannot lose money on the trade.</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep3">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--green-soft);color:var(--green)">4</div>
              <div class="step-text">
                <strong>Book Final Profit: ${exitWord} remaining ${sz.remQty} shares at ${fmtMoney(t.target_2)}</strong>
                <span>Total target profit: <strong>+${fmtMoney(sz.totalProfit, 0)}</strong>. If neither target nor stop is hit, close everything <strong>${plan.closeByShort}</strong>.</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep4">Copy</button>
          </div>
        </div>

        <div class="action-bar">
          <button id="copyFullTicketBtn" class="btn btn-primary">Copy Full Plain-English Plan</button>
          <button id="logExecBtn" class="btn btn-success" ${sz.qty <= 0 ? "disabled" : ""}>I Took This Trade (Track Profit)</button>
        </div>
      </div>

      <div class="card">
        <div class="card-head" style="margin-bottom:6px">
          <h3>Why the Bot Says "${plan.verdictLabel}"</h3>
          <span class="badge ${plan.isReady ? "b-long" : "b-watch"}">Setup Quality: ${t.feasibility_score}/100</span>
        </div>
        <ul class="bullet-list">${plan.simpleReasons.map((r) => `<li>${r}</li>`).join("")}</ul>

        <h3 style="font-size:13.5px;margin-top:14px">When to Cancel This Plan</h3>
        <ul class="bullet-list warn">
          <li>Skip the trade if the stock opens far outside <strong>${fmtMoney(t.entry_zone[0])} – ${fmtMoney(t.entry_zone[1])}</strong> (don't chase high prices).</li>
          <li>Never remove or lower your safety exit at <strong>${fmtMoney(t.stop_loss)}</strong>.</li>
          <li>Always respect the latest exit deadline: <strong>${plan.closeByShort}</strong>.</li>
        </ul>
      </div>
    </div>

    <!-- Optional Collapsible Technical Numbers (Hidden by Default for Simplicity) -->
    <details class="pro-details">
      <summary>Show Technical / Pro Details (Optional)</summary>
      <div class="muted" style="margin-bottom:8px">Setup Type: <strong>${t.setup_archetype}</strong> • Model Win Probability: <strong>${(t.meta_probability * 100).toFixed(0)}%</strong> • Net Expectancy: <strong>${t.expected_r_net >= 0 ? "+" : ""}${t.expected_r_net}R</strong> • Reward-to-Risk: <strong>${t.risk_reward_t1} / ${t.risk_reward_t2}</strong></div>
      <ul class="bullet-list">${(t.reasons || []).map((r) => `<li>${r}</li>`).join("")}</ul>
    </details>`;

  $("copyStep1").onclick = () => copyText(`${sideWord} ${sz.qty} ${plan.ticker} around ${sz.entry.toFixed(2)}`, "Copied Step 1");
  $("copyStep2").onclick = () => copyText(`Stop-Loss ${exitWord} ${sz.qty} ${plan.ticker} at ${t.stop_loss.toFixed(2)}`, "Copied Step 2 (Safety Stop)");
  $("copyStep3").onclick = () => copyText(`${exitWord} ${sz.halfQty} ${plan.ticker} at ${t.target_1.toFixed(2)} then move Stop-Loss to ${sz.breakevenPrice.toFixed(2)}`, "Copied Step 3 (Profit Lock)");
  $("copyStep4").onclick = () => copyText(`${exitWord} ${sz.remQty} ${plan.ticker} at ${t.target_2.toFixed(2)} (latest exit: ${plan.closeByShort})`, "Copied Step 4 (Final Target)");
  $("copyFullTicketBtn").onclick = () => copyText(plan.copySummary, "Copied full plain-English trade plan!");

  $("logExecBtn").onclick = async () => {
    const btn = $("logExecBtn");
    btn.disabled = true;
    try {
      await saveExecution({
        profile: state.profile,
        symbol: t.symbol,
        horizon: t.horizon,
        direction: t.direction,
        setup_archetype: t.setup_archetype,
        order_type: "LIMIT",
        entry_price: sz.entry,
        stop_loss: t.stop_loss,
        target_1: t.target_1,
        target_2: t.target_2,
        quantity: sz.qty,
        notes: `${plan.name} | Exit deadline: ${plan.closeByShort}`,
      });
      showToast(`Tracking your ${plan.name} trade in "My Trades"!`);
      renderTopAndKpis();
      renderJournal();
    } finally {
      btn.disabled = false;
    }
  };

  await loadAndDrawPriceChart(t, sz.entry);
}

async function loadAndDrawPriceChart(ticket, entryPrice) {
  const key = `${ticket.horizon}|${ticket.symbol}`;
  let data = state.chartCache[key] || state.bundledCharts[key];

  if (!data && !state.isStaticCloud) {
    try {
      const res = await fetch(`api/chart?profile=${encodeURIComponent(state.profile)}&symbol=${encodeURIComponent(ticket.symbol)}&horizon=${encodeURIComponent(ticket.horizon)}`);
      if (res.ok) {
        data = await res.json();
        state.chartCache[key] = data;
      }
    } catch {
      // ignore
    }
  }
  const canvas = $("priceChartCanvas");
  if (!canvas || !data || !data.candles || !data.candles.length) return;
  drawCandlestickChart(canvas, data, ticket, entryPrice);
}

function drawCandlestickChart(canvas, data, ticket, entryPrice) {
  const dpr = window.devicePixelRatio || 1;
  const cssW = canvas.clientWidth || 920;
  const cssH = 300;
  canvas.width = cssW * dpr;
  canvas.height = cssH * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const candles = data.candles;
  const overlays = data.overlays || {};
  const pad = { l: 14, r: 108, t: 18, b: 26 };
  const plotW = cssW - pad.l - pad.r;
  const plotH = cssH - pad.t - pad.b;

  let minP = Math.min(...candles.map((c) => c.l), ticket.stop_loss, entryPrice, ticket.target_1);
  let maxP = Math.max(...candles.map((c) => c.h), ticket.stop_loss, entryPrice, ticket.target_1);
  if (Math.abs(ticket.target_2 - entryPrice) < (maxP - minP) * 1.4) {
    minP = Math.min(minP, ticket.target_2);
    maxP = Math.max(maxP, ticket.target_2);
  }
  const span = Math.max(maxP - minP, entryPrice * 0.01);
  minP -= span * 0.08;
  maxP += span * 0.08;

  const yOf = (p) => pad.t + ((maxP - p) / (maxP - minP)) * plotH;
  const xStep = plotW / Math.max(1, candles.length);
  const xOf = (i) => pad.l + i * xStep + xStep * 0.5;

  ctx.clearRect(0, 0, cssW, cssH);

  const rawLevels = [
    { price: ticket.stop_loss, color: "#f43f5e", label: "Stop", dash: [] },
    { price: entryPrice, color: "#38bdf8", label: "Enter", dash: [5, 3] },
    { price: ticket.target_1, color: "#10b981", label: "Half", dash: [4, 3] },
    { price: ticket.target_2, color: "#34d399", label: "Profit", dash: [] },
  ].filter((lv) => {
    const y = yOf(lv.price);
    return y >= pad.t - 4 && y <= pad.t + plotH + 4;
  });
  const levelYs = rawLevels.map((lv) => yOf(lv.price));

  ctx.strokeStyle = "rgba(148,163,184,0.09)";
  ctx.lineWidth = 1;
  ctx.font = "10.5px ui-monospace, monospace";
  ctx.fillStyle = "#8fa3c7";
  for (let g = 0; g <= 4; g++) {
    const p = minP + ((maxP - minP) * g) / 4;
    const y = yOf(p);
    ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(cssW - pad.r, y); ctx.stroke();
    if (!levelYs.some((ly) => Math.abs(ly - y) < 18)) {
      ctx.fillText(p.toFixed(1), cssW - pad.r + 6, y + 3);
    }
  }

  // Shaded Profit & Safety zones on right side
  const zoneX = pad.l + plotW * 0.62;
  const zoneW = cssW - pad.r - zoneX;
  const yEntry = yOf(entryPrice);
  const yStop = yOf(ticket.stop_loss);
  const yT2 = yOf(ticket.target_2);
  ctx.fillStyle = "rgba(244,63,94,0.11)";
  ctx.fillRect(zoneX, Math.min(yEntry, yStop), zoneW, Math.abs(yStop - yEntry));
  ctx.fillStyle = "rgba(16,185,129,0.11)";
  ctx.fillRect(zoneX, Math.min(yEntry, yT2), zoneW, Math.abs(yT2 - yEntry));

  // Candlesticks
  const bodyW = Math.max(2, Math.min(9, xStep * 0.65));
  candles.forEach((c, i) => {
    const x = xOf(i);
    const up = c.c >= c.o;
    ctx.strokeStyle = up ? "#10b981" : "#f43f5e";
    ctx.fillStyle = up ? "#10b981" : "#f43f5e";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, yOf(c.h)); ctx.lineTo(x, yOf(c.l)); ctx.stroke();
    const yO = yOf(c.o), yC = yOf(c.c);
    ctx.fillRect(x - bodyW / 2, Math.min(yO, yC), bodyW, Math.max(1.5, Math.abs(yC - yO)));
  });

  // Simple trend line overlay (either VWAP or 50-day trend)
  const trendArr = overlays.vwap || overlays.sma50;
  if (trendArr && trendArr.length) {
    ctx.save();
    ctx.strokeStyle = "#f59e0b";
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    let started = false;
    trendArr.forEach((v, i) => {
      if (v === null || v === undefined) return;
      const x = xOf(i), y = yOf(v);
      if (!started) { ctx.moveTo(x, y); started = true; } else ctx.lineTo(x, y);
    });
    ctx.stroke();
    ctx.restore();
  }

  // Right-axis plain-English pills (anti-overlap)
  const placedYs = [];
  rawLevels
    .sort((a, b) => yOf(a.price) - yOf(b.price))
    .forEach((lv) => {
      const y = yOf(lv.price);
      ctx.save();
      ctx.strokeStyle = lv.color;
      ctx.lineWidth = 1.4;
      ctx.setLineDash(lv.dash);
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(cssW - pad.r, y); ctx.stroke();
      ctx.restore();

      let py = y;
      for (const prev of placedYs) {
        if (Math.abs(py - prev) < 18) py = prev + 18;
      }
      py = Math.max(pad.t + 6, Math.min(pad.t + plotH - 6, py));
      placedYs.push(py);

      ctx.fillStyle = lv.color;
      ctx.fillRect(cssW - pad.r + 3, py - 8, pad.r - 6, 16);
      ctx.fillStyle = "#060b14";
      ctx.font = "bold 10px ui-monospace, monospace";
      ctx.fillText(`${lv.label} ${lv.price.toFixed(1)}`, cssW - pad.r + 6, py + 3);
    });

  ctx.fillStyle = "#63769a";
  ctx.font = "10px ui-monospace, monospace";
  [0, Math.floor(candles.length * 0.33), Math.floor(candles.length * 0.66), candles.length - 1].forEach((idx) => {
    if (candles[idx]) ctx.fillText(candles[idx].t, Math.max(pad.l, xOf(idx) - 24), cssH - 8);
  });
}

function renderSectors() {
  const b = state.brief;
  if (!b) return;
  const r = b.regime;
  const sectors = r.sector_rankings || [];
  const mood = moodLabel(r.benchmark_trend);

  $("regimePlaybookBody").innerHTML = `
    <div style="margin-bottom:10px"><span class="badge ${mood.cls}" style="font-size:12px;padding:4px 12px">${mood.text}</span></div>
    <div class="kpi-row" style="grid-template-columns:1fr 1fr">
      <div class="kpi-card"><div class="kpi-label">Companies Trending Up (Short)</div><div class="kpi-value">${r.breadth_above_50dma}%</div></div>
      <div class="kpi-card"><div class="kpi-label">Companies Trending Up (Long)</div><div class="kpi-value">${r.breadth_above_200dma}%</div></div>
    </div>
    <p style="margin:10px 0 4px"><strong>Simple Advice for Today:</strong></p>
    <ul class="bullet-list">
      <li>Keep up to <strong>${r.risk_exposure_cap_pct}%</strong> of your trading budget active based on today's market health.</li>
      <li>Focus buying on companies inside <strong>Strong &amp; Leading</strong> industries below.</li>
      <li>Avoid buying companies inside <strong>Weak — Avoid</strong> industries until they turn upward.</li>
    </ul>`;

  $("sectorTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Industry</th><th>Status</th><th class="num">Last 1 Month</th><th class="num">Last 3 Months</th><th>Companies</th></tr></thead>
      <tbody>
        ${sectors.map((s) => {
          const st = industryLabel(s.trend_status);
          return `
            <tr>
              <td><strong>${s.sector}</strong></td>
              <td><span class="badge ${st.cls}">${st.text}</span></td>
              <td class="num ${s.avg_return_20d >= 0 ? "pos" : "neg"}">${s.avg_return_20d >= 0 ? "+" : ""}${s.avg_return_20d}%</td>
              <td class="num ${s.avg_return_60d >= 0 ? "pos" : "neg"}">${s.avg_return_60d >= 0 ? "+" : ""}${s.avg_return_60d}%</td>
              <td class="muted">${(s.symbols || []).map(companyName).join(", ")}</td>
            </tr>`;
        }).join("")}
      </tbody>
    </table>`;

  drawRRGChart($("rrgCanvas"), sectors);
}

function drawRRGChart(canvas, sectors) {
  if (!canvas || !sectors.length) return;
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth || 620;
  const h = 360;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const pad = 38;
  const cx = w / 2;
  const cy = h / 2;

  ctx.fillStyle = "rgba(16,185,129,0.08)"; ctx.fillRect(cx, pad, w - pad - cx, cy - pad);
  ctx.fillStyle = "rgba(56,189,248,0.07)"; ctx.fillRect(pad, pad, cx - pad, cy - pad);
  ctx.fillStyle = "rgba(245,158,11,0.07)"; ctx.fillRect(cx, cy, w - pad - cx, h - pad - cy);
  ctx.fillStyle = "rgba(244,63,94,0.08)";  ctx.fillRect(pad, cy, cx - pad, h - pad - cy);

  ctx.strokeStyle = "rgba(148,163,184,0.35)";
  ctx.beginPath(); ctx.moveTo(pad, cy); ctx.lineTo(w - pad, cy); ctx.moveTo(cx, pad); ctx.lineTo(cx, h - pad); ctx.stroke();

  ctx.font = "bold 11px Inter, sans-serif";
  ctx.fillStyle = "#10b981"; ctx.fillText("STRONG & LEADING", w - pad - 125, pad + 18);
  ctx.fillStyle = "#38bdf8"; ctx.fillText("TURNING STRONG", pad + 10, pad + 18);
  ctx.fillStyle = "#f59e0b"; ctx.fillText("SLOWING DOWN", w - pad - 108, h - pad - 10);
  ctx.fillStyle = "#f43f5e"; ctx.fillText("WEAK — AVOID", pad + 10, h - pad - 10);

  const bench20 = sectors.reduce((a, s) => a + s.avg_return_20d, 0) / Math.max(1, sectors.length);
  const bench60 = sectors.reduce((a, s) => a + s.avg_return_60d, 0) / Math.max(1, sectors.length);
  const pts = sectors.map((s) => {
    let rx = s.avg_return_60d - bench60;
    let ry = s.avg_return_20d - bench20;
    if (s.trend_status === "LEADING") { rx = Math.max(1.2, Math.abs(rx) + 0.5); ry = Math.max(0.8, Math.abs(ry) + 0.4); }
    else if (s.trend_status === "IMPROVING") { rx = -Math.max(1.2, Math.abs(rx) + 0.5); ry = Math.max(0.8, Math.abs(ry) + 0.4); }
    else if (s.trend_status === "WEAKENING") { rx = Math.max(1.2, Math.abs(rx) + 0.5); ry = -Math.max(0.8, Math.abs(ry) + 0.4); }
    else { rx = -Math.max(1.2, Math.abs(rx) + 0.5); ry = -Math.max(0.8, Math.abs(ry) + 0.4); }
    return { s, rx, ry };
  });
  const maxX = Math.max(8, ...pts.map((p) => Math.abs(p.rx)));
  const maxY = Math.max(5, ...pts.map((p) => Math.abs(p.ry)));

  pts.forEach(({ s, rx, ry }) => {
    const x = cx + (rx / maxX) * ((w - 2 * pad) * 0.41);
    const y = cy - (ry / maxY) * ((h - 2 * pad) * 0.41);
    const col = s.trend_status === "LEADING" ? "#10b981" : s.trend_status === "IMPROVING" ? "#38bdf8" : s.trend_status === "WEAKENING" ? "#f59e0b" : "#f43f5e";
    ctx.beginPath(); ctx.arc(x, y, 7, 0, Math.PI * 2); ctx.fillStyle = col; ctx.fill();
    ctx.strokeStyle = "#070b14"; ctx.lineWidth = 2; ctx.stroke();
    ctx.fillStyle = "#edf2ff"; ctx.font = "600 11px Inter, sans-serif";
    ctx.fillText(s.sector.split("&")[0].trim(), x + 10, y + 4);
  });
}

function renderRadar() {
  const opps = state.brief?.future_opportunities || [];
  if (!opps.length) {
    $("radarTableWrap").innerHTML = `<div class="empty-state">No upcoming setups right now.</div>`;
    return;
  }
  const setupHuman = {
    VCP_BASE_BREAKOUT: "Coiling Near High — Breakout Soon",
    VOLATILITY_SQUEEZE: "Calm Before Big Move",
    TREND_PULLBACK: "Healthy Dip in Strong Uptrend",
    LIQUIDITY_SWEEP_WATCH: "Sharp Dip & Quick Rebound",
  };
  $("radarTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Company</th><th>Timeframe</th><th>What's Happening</th><th class="num">Current Price</th><th class="num">Buy Above Price</th><th class="num">Distance</th><th></th></tr></thead>
      <tbody>
        ${opps.map((o) => `
          <tr>
            <td><strong>${companyName(o.symbol)}</strong><div class="muted">${cleanTicker(o.symbol)} • ${o.sector}</div></td>
            <td><span class="badge b-muted">${o.horizon === "intraday" ? "Same-Day" : "Long-Term"}</span></td>
            <td><span class="badge b-info">${setupHuman[o.setup_type] || "Developing Setup"}</span></td>
            <td class="num">${fmtMoney(o.current_price)}</td>
            <td class="num pos">${fmtMoney(o.trigger_level)}</td>
            <td class="num">${o.distance_to_trigger_pct}% away</td>
            <td><button class="btn btn-secondary btn-sm radar-open" data-sym="${o.symbol}" data-hor="${o.horizon}">View Plan</button></td>
          </tr>`).join("")}
      </tbody>
    </table>`;

  $("radarTableWrap").querySelectorAll(".radar-open").forEach((btn) => {
    btn.onclick = () => {
      const sym = btn.dataset.sym;
      const hor = btn.dataset.hor;
      const match = getAllTickets().find((t) => t.symbol === sym && t.horizon === hor) || getAllTickets().find((t) => t.symbol === sym);
      if (match) {
        state.horizonMode = "all";
        $("horizonToggle").value = "all";
        state.filter = "all";
        state.selectedKey = ticketKey(match);
        document.querySelectorAll("#queueFilters .pill").forEach((p) => p.classList.toggle("active", p.dataset.filter === "all"));
        switchTab("desk");
        renderQueue();
        renderWorkbench();
      }
    };
  });
}

function lsExecKey() {
  return `tradeguide_executions_${state.profile}`;
}

async function loadExecutions() {
  if (!state.isStaticCloud) {
    try {
      const res = await fetch(`api/executions?profile=${encodeURIComponent(state.profile)}`);
      if (res.ok) {
        const d = await res.json();
        state.executions = d.executions || [];
        return;
      }
    } catch { /* fallback */ }
  }
  try { state.executions = JSON.parse(localStorage.getItem(lsExecKey()) || "[]"); }
  catch { state.executions = []; }
}

async function saveExecution(payload) {
  if (!state.isStaticCloud) {
    try {
      const res = await fetch("api/executions", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      if (res.ok) { await loadExecutions(); return; }
    } catch { /* fallback */ }
  }
  state.executions.unshift({
    id: Date.now(),
    created_at: new Date().toISOString(),
    closed_at: null,
    status: "OPEN",
    exit_price: null,
    realized_pnl: null,
    realized_r: null,
    ...payload,
  });
  localStorage.setItem(lsExecKey(), JSON.stringify(state.executions));
}

async function closeExecution(execId, exitPrice, notes) {
  if (!state.isStaticCloud) {
    try {
      const res = await fetch("api/executions/close", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: execId, exit_price: exitPrice, notes }),
      });
      if (res.ok) { await loadExecutions(); return; }
    } catch { /* fallback */ }
  }
  state.executions = state.executions.map((e) => {
    if (e.id !== execId) return e;
    const riskUnit = Math.max(Math.abs(e.entry_price - e.stop_loss), e.entry_price * 0.002);
    const pnl = e.direction === "SHORT" ? (e.entry_price - exitPrice) * e.quantity : (exitPrice - e.entry_price) * e.quantity;
    const rVal = e.direction === "SHORT" ? (e.entry_price - exitPrice) / riskUnit : (exitPrice - e.entry_price) / riskUnit;
    return {
      ...e,
      status: "CLOSED",
      closed_at: new Date().toISOString(),
      exit_price: Number(exitPrice.toFixed(2)),
      realized_pnl: Number(pnl.toFixed(2)),
      realized_r: Number(rVal.toFixed(2)),
      notes: notes || e.notes,
    };
  });
  localStorage.setItem(lsExecKey(), JSON.stringify(state.executions));
}

function renderJournal() {
  const execs = state.executions || [];
  if (!execs.length) {
    $("executionsWrap").innerHTML = `<div class="empty-state" style="padding:26px">You haven't logged any trades yet. Pick a company on the first tab and click <strong>"I Took This Trade"</strong> when you buy it.</div>`;
  } else {
    $("executionsWrap").innerHTML = `
      <table>
        <thead><tr><th>Company</th><th class="num">Shares</th><th class="num">Entry / Safety Stop</th><th class="num">Profit Targets</th><th>Result</th><th></th></tr></thead>
        <tbody>
          ${execs.map((e) => `
            <tr>
              <td><strong>${companyName(e.symbol)}</strong><div class="muted">${(e.created_at || "").slice(0, 10)}</div></td>
              <td class="num">${e.quantity}</td>
              <td class="num">${fmtMoney(e.entry_price)}<div class="neg">${fmtMoney(e.stop_loss)}</div></td>
              <td class="num pos">${fmtMoney(e.target_1)} / ${fmtMoney(e.target_2)}</td>
              <td>${e.status === "OPEN"
                ? `<span class="badge b-watch">OPEN</span>`
                : `<span class="badge ${e.realized_pnl >= 0 ? "b-long" : "b-short"}">${e.realized_pnl >= 0 ? "+" : ""}${fmtMoney(e.realized_pnl, 0)}</span>`}
              </td>
              <td>${e.status === "OPEN" ? `<button class="btn btn-secondary btn-sm close-exec-btn" data-id="${e.id}" data-sym="${e.symbol}" data-px="${e.entry_price}">Record Exit</button>` : ""}</td>
            </tr>`).join("")}
        </tbody>
      </table>`;

    $("executionsWrap").querySelectorAll(".close-exec-btn").forEach((btn) => {
      btn.onclick = () => {
        state.closingExecId = Number(btn.dataset.id);
        $("closeModalTitle").textContent = `Enter the price where you closed ${companyName(btn.dataset.sym)} (Entered at ${fmtMoney(btn.dataset.px)})`;
        $("closeExitPrice").value = btn.dataset.px;
        $("closeNotes").value = "";
        $("closeModal").classList.remove("hidden");
      };
    });
  }

  const l = state.brief?.learning;
  if (!l) return;
  const ap = l.adaptive_params;
  $("learningAuditWrap").innerHTML = `
    <div class="kpi-row" style="grid-template-columns:repeat(3,1fr)">
      <div class="kpi-card"><div class="kpi-label">Past Calls Checked</div><div class="kpi-value">${l.cumulative_signals_evaluated}</div><div class="kpi-sub">Checked today: ${l.graded_signals_count}</div></div>
      <div class="kpi-card"><div class="kpi-label">Safety Stop Buffer</div><div class="kpi-value">${ap.longterm_atr_stop_mult}x</div><div class="kpi-sub">Auto-tuned from past price swings</div></div>
      <div class="kpi-card"><div class="kpi-label">Risk Guard Status</div><div class="kpi-value ${l.drift_warning ? "neg" : "pos"}" style="font-size:15px;margin-top:6px">${l.drift_warning ? "Extra Cautious" : "Normal"}</div><div class="kpi-sub">Adapts automatically to market shifts</div></div>
    </div>
    <h4 style="font-size:13px;margin-top:8px">What the Bot Learned Recently</h4>
    <ul class="bullet-list">${(l.daily_lessons || []).map((x) => `<li>${x}</li>`).join("")}</ul>`;
}

function drawEquityCurve(canvas, curve, initialCapital) {
  if (!canvas || !curve || !curve.length) return;
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth || 1100;
  const h = 300;
  canvas.width = w * dpr;
  canvas.height = h * dpr;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);

  const pad = { l: 16, r: 92, t: 20, b: 28 };
  const plotW = w - pad.l - pad.r;
  const plotH = h - pad.t - pad.b;
  const vals = curve.map((p) => p.equity);
  const minV = Math.min(...vals, initialCapital) * 0.99;
  const maxV = Math.max(...vals, initialCapital) * 1.01;
  const xOf = (i) => pad.l + (i / Math.max(1, curve.length - 1)) * plotW;
  const yOf = (v) => pad.t + ((maxV - v) / Math.max(1, maxV - minV)) * plotH;

  ctx.clearRect(0, 0, w, h);
  const yBase = yOf(initialCapital);
  ctx.strokeStyle = "rgba(148,163,184,0.35)";
  ctx.setLineDash([5, 4]);
  ctx.beginPath(); ctx.moveTo(pad.l, yBase); ctx.lineTo(w - pad.r, yBase); ctx.stroke();
  ctx.setLineDash([]);

  const isPos = vals[vals.length - 1] >= initialCapital;
  const col = isPos ? "#10b981" : "#f43f5e";
  const grad = ctx.createLinearGradient(0, pad.t, 0, h - pad.b);
  grad.addColorStop(0, isPos ? "rgba(16,185,129,0.26)" : "rgba(244,63,94,0.26)");
  grad.addColorStop(1, "rgba(16,185,129,0.0)");

  ctx.beginPath();
  curve.forEach((p, i) => {
    const x = xOf(i), y = yOf(p.equity);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.strokeStyle = col;
  ctx.lineWidth = 2.2;
  ctx.stroke();
  ctx.lineTo(xOf(curve.length - 1), h - pad.b);
  ctx.lineTo(xOf(0), h - pad.b);
  ctx.closePath();
  ctx.fillStyle = grad;
  ctx.fill();

  ctx.fillStyle = "#8fa3c7";
  ctx.font = "10.5px ui-monospace, monospace";
  ctx.fillText(fmtMoney(maxV, 0), w - pad.r + 6, pad.t + 8);
  ctx.fillText(fmtMoney(initialCapital, 0), w - pad.r + 6, yBase + 3);
  ctx.fillText(fmtMoney(minV, 0), w - pad.r + 6, h - pad.b);
  ctx.fillText(curve[0].date, pad.l, h - 8);
  ctx.fillText(curve[curve.length - 1].date, w - pad.r - 68, h - 8);
}

async function runBacktest() {
  const btn = $("runBacktestBtn");
  btn.disabled = true;
  btn.textContent = "Loading...";
  try {
    const horizon = $("btHorizonSelect").value;
    const cap = Number($("capitalInput").value) || 1000000;
    let bt = null;
    if (!state.isStaticCloud) {
      const res = await fetch(`api/backtest?profile=${encodeURIComponent(state.profile)}&horizon=${horizon}&capital=${cap}`);
      if (res.ok) bt = await res.json();
    }
    if (!bt) {
      const res = await fetch(`data/backtest_${encodeURIComponent(state.profile)}_${horizon}.json`);
      if (res.ok) {
        const raw = await res.json();
        const scale = cap / Math.max(1, raw.initial_capital);
        bt = {
          ...raw,
          initial_capital: cap,
          final_capital: Number((raw.final_capital * scale).toFixed(2)),
          total_costs_paid: Number((raw.total_costs_paid * scale).toFixed(2)),
          equity_curve: (raw.equity_curve || []).map((p) => ({ date: p.date, equity: Number((p.equity * scale).toFixed(2)) })),
        };
      }
    }
    if (!bt) { showToast("Historical proof unavailable."); return; }

    const netProfit = bt.final_capital - bt.initial_capital;
    $("backtestKpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Net Profit After All Fees</div><div class="kpi-value ${netProfit >= 0 ? "pos" : "neg"}">${netProfit >= 0 ? "+" : ""}${fmtMoney(netProfit, 0)} (${bt.total_return_pct >= 0 ? "+" : ""}${bt.total_return_pct}%)</div><div class="kpi-sub">Overall market did ${bt.benchmark_return_pct >= 0 ? "+" : ""}${bt.benchmark_return_pct}% over same dates</div></div>
      <div class="kpi-card"><div class="kpi-label">Starting → Ending Money</div><div class="kpi-value">${fmtMoney(bt.final_capital, 0)}</div><div class="kpi-sub">Started with ${fmtMoney(bt.initial_capital, 0)} across ${bt.total_trades} trades</div></div>
      <div class="kpi-card"><div class="kpi-label">Worst Temporary Dip</div><div class="kpi-value neg">${bt.max_drawdown_pct}%</div><div class="kpi-sub">Safety stops kept losses controlled</div></div>
      <div class="kpi-card"><div class="kpi-label">Total Fees &amp; Taxes Deducted</div><div class="kpi-value">${fmtMoney(bt.total_costs_paid, 0)}</div><div class="kpi-sub">Already subtracted from profit above</div></div>`;
    drawEquityCurve($("equityCanvas"), bt.equity_curve, bt.initial_capital);
  } finally {
    btn.disabled = false;
    btn.textContent = "Show Results";
  }
}

function switchTab(tabName) {
  document.querySelectorAll(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === tabName));
  document.querySelectorAll(".tab-panel").forEach((p) => p.classList.toggle("active", p.id === `tab-${tabName}`));
  if (tabName === "sectors") renderSectors();
  if (tabName === "backtest" && !$("backtestKpis").innerHTML.trim()) runBacktest();
}

async function loadBrief() {
  state.bundledCharts = {};
  let res = null;
  if (!state.isStaticCloud) {
    res = await fetch(`api/latest?profile=${encodeURIComponent(state.profile)}`);
  }
  if (!res || !res.ok) {
    res = await fetch(`data/latest_${encodeURIComponent(state.profile)}.json`);
  }
  if (!res || !res.ok) {
    state.brief = null;
    $("ticketQueue").innerHTML = `<div class="empty-state">No data loaded for ${state.profile}.</div>`;
    return;
  }
  state.brief = await res.json();
  state.selectedKey = null;

  // Load pre-bundled chart snapshots in static cloud mode (GitHub Pages / Netlify)
  if (state.isStaticCloud) {
    try {
      const cRes = await fetch(`data/charts_${encodeURIComponent(state.profile)}.json`);
      if (cRes.ok) state.bundledCharts = await cRes.json();
    } catch { /* fallback */ }
  }

  renderAll();
}

function renderAll() {
  renderTopAndKpis();
  renderQueue();
  renderWorkbench();
  renderSectors();
  renderRadar();
  renderJournal();
}

async function init() {
  let data = null;
  try {
    const rApi = await fetch("api/profiles");
    if (rApi.ok && (rApi.headers.get("content-type") || "").includes("json")) {
      data = await rApi.json();
      state.isStaticCloud = false;
    }
  } catch { /* static fallback */ }

  if (!data) {
    const rStatic = await fetch("data/profiles.json");
    data = await rStatic.json();
    state.isStaticCloud = true;
  }

  state.profiles = data.profiles || [];
  (data.details || []).forEach((d) => (state.profileDetails[d.key] = d));
  state.profile = data.default_profile || state.profiles[0];

  const friendlyProfileNames = {
    india_nse: "India Stocks (₹)",
    us_markets: "US Stocks ($)",
    global_multi_asset: "Global Mix (₹)",
  };
  const sel = $("profileSelect");
  sel.innerHTML = (data.details || [])
    .map((d) => `<option value="${d.key}">${friendlyProfileNames[d.key] || d.name}</option>`)
    .join("");
  sel.value = state.profile;
  $("capitalInput").value = state.profileDetails[state.profile]?.default_capital || 1000000;

  if (state.isStaticCloud) {
    $("refreshBtn").classList.add("hidden");
  }

  sel.onchange = async () => {
    state.profile = sel.value;
    state.chartCache = {};
    $("backtestKpis").innerHTML = "";
    $("capitalInput").value = state.profileDetails[state.profile]?.default_capital || 1000000;
    await loadExecutions();
    await loadBrief();
  };

  const onInputChange = () => { renderTopAndKpis(); renderQueue(); renderWorkbench(); };
  $("capitalInput").oninput = onInputChange;
  $("riskPctInput").onchange = onInputChange;
  $("horizonToggle").onchange = (e) => {
    state.horizonMode = e.target.value;
    state.selectedKey = null;
    onInputChange();
  };

  $("symbolSearch").oninput = (e) => { state.search = e.target.value; renderQueue(); };

  document.querySelectorAll("#queueFilters .pill").forEach((p) => {
    p.onclick = () => {
      document.querySelectorAll("#queueFilters .pill").forEach((x) => x.classList.remove("active"));
      p.classList.add("active");
      state.filter = p.dataset.filter;
      renderQueue();
      renderWorkbench();
    };
  });

  document.querySelectorAll(".tab").forEach((t) => {
    t.onclick = () => switchTab(t.dataset.tab);
  });

  $("refreshBtn").onclick = async () => {
    const btn = $("refreshBtn");
    btn.disabled = true;
    btn.textContent = "Updating...";
    try {
      const cap = Number($("capitalInput").value) || 1000000;
      const r = await fetch("api/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: state.profile, capital: cap, enable_news: true }),
      });
      if (r.ok) {
        state.brief = await r.json();
        state.chartCache = {};
        showToast("Updated with fresh market data!");
        renderAll();
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<span class="btn-dot"></span> Refresh Data`;
    }
  };

  $("learnNowBtn").onclick = async () => {
    if (state.isStaticCloud) {
      showToast("Daily learning runs automatically via GitHub Actions or locally with `python -m market_bot learn`.");
      return;
    }
    const btn = $("learnNowBtn");
    btn.disabled = true;
    btn.textContent = "Checking...";
    try {
      const r = await fetch("api/learn", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: state.profile }),
      });
      if (r.ok && state.brief) {
        state.brief.learning = await r.json();
        showToast("Daily mistake check & safety update complete!");
        renderTopAndKpis();
        renderJournal();
      }
    } finally {
      btn.disabled = false;
      btn.textContent = "Run Daily Check";
    }
  };

  $("runBacktestBtn").onclick = runBacktest;
  $("closeCancelBtn").onclick = () => $("closeModal").classList.add("hidden");
  $("closeConfirmBtn").onclick = async () => {
    const exitPx = Number($("closeExitPrice").value);
    if (!exitPx || exitPx <= 0) return;
    await closeExecution(state.closingExecId, exitPx, $("closeNotes").value);
    $("closeModal").classList.add("hidden");
    showToast("Saved your trade result!");
    renderTopAndKpis();
    renderJournal();
  };

  await loadExecutions();
  await loadBrief();
}

init();
