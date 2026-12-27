/* TradeGuide — Worldwide 100% Plain-English Company Trade Planner
 * Covers 8 major global regions (18+ countries, 140+ top companies, crypto, commodities & forex)
 * out of the box on GitHub Pages, plus live worldwide search & on-demand analysis for ANY of the
 * 50,000+ public stocks, ETFs, crypto, and commodities on Earth via the local server.
 */

const COMPANY_NAMES = {
  // India
  "^NSEI": "NIFTY 50 (India Market Index)",
  "^NSEBANK": "Bank NIFTY Index",
  "NIFTYBEES.NS": "Nifty 50 Index Fund (NiftyBeES)",
  "GOLDBEES.NS": "Gold Fund (GoldBeES)",
  "TCS.NS": "Tata Consultancy Services (TCS)",
  "INFY.NS": "Infosys",
  "HCLTECH.NS": "HCL Technologies",
  "WIPRO.NS": "Wipro",
  "BHARTIARTL.NS": "Bharti Airtel",
  "HDFCBANK.NS": "HDFC Bank",
  "ICICIBANK.NS": "ICICI Bank",
  "SBIN.NS": "State Bank of India (SBI)",
  "KOTAKBANK.NS": "Kotak Mahindra Bank",
  "AXISBANK.NS": "Axis Bank",
  "BAJFINANCE.NS": "Bajaj Finance",
  "RELIANCE.NS": "Reliance Industries",
  "LT.NS": "Larsen & Toubro (L&T)",
  "NTPC.NS": "NTPC",
  "ONGC.NS": "ONGC",
  "ADANIENT.NS": "Adani Enterprises",
  "M&M.NS": "Mahindra & Mahindra",
  "MARUTI.NS": "Maruti Suzuki",
  "ITC.NS": "ITC",
  "HINDUNILVR.NS": "Hindustan Unilever (HUL)",
  "TITAN.NS": "Titan Company",
  "TRENT.NS": "Trent (Westside / Zudio)",
  "ETERNAL.NS": "Eternal (Zomato / Blinkit)",
  "SUNPHARMA.NS": "Sun Pharma",
  "CIPLA.NS": "Cipla",
  "DRREDDY.NS": "Dr. Reddy's Laboratories",
  "TATASTEEL.NS": "Tata Steel",
  "HINDALCO.NS": "Hindalco Industries",
  // United States
  "SPY": "S&P 500 Index Fund (SPY)",
  "QQQ": "Nasdaq 100 Tech Fund (QQQ)",
  "IWM": "US Small Companies Fund (IWM)",
  "GLD": "Gold Fund (GLD)",
  "TLT": "US Treasury Bond Fund (TLT)",
  "NVDA": "NVIDIA",
  "MSFT": "Microsoft",
  "AAPL": "Apple",
  "GOOGL": "Google (Alphabet)",
  "META": "Meta Platforms",
  "AMZN": "Amazon",
  "TSLA": "Tesla",
  "AMD": "AMD",
  "PLTR": "Palantir Technologies",
  "NFLX": "Netflix",
  "JPM": "JPMorgan Chase",
  "GS": "Goldman Sachs",
  "V": "Visa",
  "BRK-B": "Berkshire Hathaway",
  "WMT": "Walmart",
  "COST": "Costco",
  "KO": "Coca-Cola",
  "DIS": "Walt Disney",
  "XOM": "Exxon Mobil",
  "CAT": "Caterpillar",
  "GE": "GE Aerospace",
  "UNH": "UnitedHealth Group",
  "LLY": "Eli Lilly",
  "JNJ": "Johnson & Johnson",
  // United Kingdom
  "^FTSE": "FTSE 100 (UK Market Index)",
  "ISF.L": "FTSE 100 Index Fund (UK)",
  "AZN.L": "AstraZeneca (UK)",
  "SHEL.L": "Shell (UK)",
  "BP.L": "BP (UK)",
  "RIO.L": "Rio Tinto (UK)",
  "HSBA.L": "HSBC Holdings (UK)",
  "BARC.L": "Barclays (UK)",
  "LLOY.L": "Lloyds Banking Group (UK)",
  "GSK.L": "GSK Pharma (UK)",
  "RR.L": "Rolls-Royce (UK)",
  "ULVR.L": "Unilever (UK)",
  "DGE.L": "Diageo (UK)",
  "VOD.L": "Vodafone (UK)",
  // Europe
  "^GDAXI": "DAX (Germany Market Index)",
  "ASML.AS": "ASML (Netherlands)",
  "SAP.DE": "SAP (Germany)",
  "SIE.DE": "Siemens (Germany)",
  "ALV.DE": "Allianz (Germany)",
  "MC.PA": "LVMH Luxury (France)",
  "AIR.PA": "Airbus (France)",
  "OR.PA": "L'Oreal (France)",
  "TTE.PA": "TotalEnergies (France)",
  "NOVO-B.CO": "Novo Nordisk (Denmark)",
  "NESN.SW": "Nestle (Switzerland)",
  "NOVN.SW": "Novartis (Switzerland)",
  "RACE.MI": "Ferrari (Italy)",
  "SAN.MC": "Banco Santander (Spain)",
  "ITX.MC": "Inditex / Zara (Spain)",
  // Japan
  "^N225": "Nikkei 225 (Japan Market Index)",
  "7203.T": "Toyota Motor (Japan)",
  "7267.T": "Honda Motor (Japan)",
  "6501.T": "Hitachi (Japan)",
  "6758.T": "Sony Group (Japan)",
  "7974.T": "Nintendo (Japan)",
  "8035.T": "Tokyo Electron (Japan)",
  "6861.T": "Keyence (Japan)",
  "9984.T": "SoftBank Group (Japan)",
  "8306.T": "Mitsubishi UFJ Bank (Japan)",
  "9983.T": "Fast Retailing / Uniqlo (Japan)",
  // China & Hong Kong
  "^HSI": "Hang Seng (Hong Kong Index)",
  "2800.HK": "Hang Seng Index Fund (HK)",
  "0700.HK": "Tencent (China / HK)",
  "9988.HK": "Alibaba (China / HK)",
  "1211.HK": "BYD Electric Vehicles (China / HK)",
  "3690.HK": "Meituan (China / HK)",
  "1810.HK": "Xiaomi (China / HK)",
  "9618.HK": "JD.com (China / HK)",
  "0005.HK": "HSBC Hong Kong",
  "2318.HK": "Ping An Insurance (China / HK)",
  "0941.HK": "China Mobile (China / HK)",
  // Asia-Pacific, Canada, LatAm & Middle East
  "005930.KS": "Samsung Electronics (South Korea)",
  "000660.KS": "SK Hynix (South Korea)",
  "2330.TW": "TSMC Semiconductors (Taiwan)",
  "BHP.AX": "BHP Group (Australia)",
  "CBA.AX": "Commonwealth Bank (Australia)",
  "CSL.AX": "CSL Biotech (Australia)",
  "D05.SI": "DBS Bank (Singapore)",
  "SHOP.TO": "Shopify (Canada)",
  "RY.TO": "Royal Bank of Canada",
  "PETR4.SA": "Petrobras (Brazil)",
  "VALE3.SA": "Vale Mining (Brazil)",
  "MELI": "MercadoLibre (Latin America)",
  "2222.SR": "Saudi Aramco (Saudi Arabia)",
  // Crypto, Commodities & Forex
  "BTC-USD": "Bitcoin (BTC)",
  "ETH-USD": "Ethereum (ETH)",
  "SOL-USD": "Solana (SOL)",
  "XRP-USD": "XRP (Ripple)",
  "BNB-USD": "BNB (Binance Coin)",
  "DOGE-USD": "Dogecoin (DOGE)",
  "GC=F": "Gold (Global Futures)",
  "SI=F": "Silver (Global Futures)",
  "CL=F": "Crude Oil (WTI)",
  "NG=F": "Natural Gas",
  "HG=F": "Copper",
  "EURUSD=X": "Euro / US Dollar (EUR/USD)",
  "GBPUSD=X": "British Pound / US Dollar (GBP/USD)",
  "USDJPY=X": "US Dollar / Japanese Yen (USD/JPY)",
  "USDINR=X": "US Dollar / Indian Rupee (USD/INR)",
};

const PROFILE_DEFAULTS = {
  india_nse: { label: "India (NSE — ₹)", budget: 100000 },
  us_markets: { label: "United States (NYSE / NASDAQ — $)", budget: 10000 },
  uk_lse: { label: "United Kingdom (London LSE — £ / p)", budget: 10000 },
  europe: { label: "Europe (DE / FR / NL / CH / DK / IT / ES — €)", budget: 10000 },
  japan: { label: "Japan (Tokyo TSE — ¥)", budget: 1000000 },
  china_hk: { label: "China & Hong Kong (HKEX — HK$)", budget: 100000 },
  apac_americas_mena: { label: "Korea, Taiwan, Australia, Canada, Brazil & Saudi", budget: 10000 },
  crypto_commodities_fx: { label: "Crypto, Gold, Oil & Currencies ($)", budget: 10000 },
};

const state = {
  profiles: [],
  profileDetails: {},
  profile: "india_nse",
  brief: null,
  globalIndex: [],
  worldDirectory: [], // [symbol, name, exchange_or_country, cik] across 13,000+ global public companies
  insiderFeed: { filings: [], news: [], verified_sources: [] },
  insiderCache: {},
  insiderFilter: "all",
  insiderSearch: "",
  bundledCharts: {},
  chartCache: {},
  customMeta: {},
  onDemandTicket: null,
  directoryInspect: null, // live SEC/directory view for any of the 13,000+ companies on static GitHub Pages
  executions: [],
  selectedKey: null,
  horizonMode: "longterm",
  filter: "ready",
  search: "",
  isStaticCloud: false,
  closingExecId: null,
};

const $ = (id) => document.getElementById(id);

function companyName(sym) {
  return state.customMeta[sym]?.name || COMPANY_NAMES[sym] || sym.replace(/\.(NS|BO|L|DE|PA|AS|SW|CO|MI|MC|T|HK|KS|TW|AX|SI|TO|SA|SR)$/, "");
}

function cleanTicker(sym) {
  return sym.replace(/\.(NS|BO)$/, "");
}

/** Exact per-company native currency symbol (handles multi-country markets cleanly!) */
function currencyForSymbol(sym) {
  if (!sym) return state.brief?.currency_symbol || "$";
  if (state.customMeta[sym]?.currency_symbol) return state.customMeta[sym].currency_symbol;
  if (sym.endsWith(".NS") || sym.endsWith(".BO") || sym === "^NSEI" || sym === "^NSEBANK") return "₹";
  if (sym.endsWith(".L")) return "p"; // London LSE stocks quote in GBp pence
  if (sym === "^FTSE") return "£";
  if (sym.endsWith(".DE") || sym.endsWith(".PA") || sym.endsWith(".AS") || sym.endsWith(".MI") || sym.endsWith(".MC") || sym === "^GDAXI") return "€";
  if (sym.endsWith(".SW")) return "CHF ";
  if (sym.endsWith(".CO")) return "kr ";
  if (sym.endsWith(".T") || sym === "^N225") return "¥";
  if (sym.endsWith(".HK") || sym === "^HSI") return "HK$";
  if (sym.endsWith(".KS")) return "₩";
  if (sym.endsWith(".TW")) return "NT$";
  if (sym.endsWith(".AX")) return "A$";
  if (sym.endsWith(".SI")) return "S$";
  if (sym.endsWith(".TO")) return "C$";
  if (sym.endsWith(".SA")) return "R$";
  if (sym.endsWith(".SR")) return "SAR ";
  if (sym.endsWith("=X")) return "";
  return "$";
}

function marketPlaceForSymbol(sym) {
  if (state.customMeta[sym]?.exchange) return state.customMeta[sym].exchange;
  if (sym.endsWith(".NS") || sym.endsWith(".BO")) return "India Stock Market (NSE)";
  if (sym.endsWith(".L")) return "United Kingdom (London LSE — prices in pence)";
  if (sym.endsWith(".DE")) return "Germany (Frankfurt / XETRA)";
  if (sym.endsWith(".PA")) return "France (Euronext Paris)";
  if (sym.endsWith(".AS")) return "Netherlands (Euronext Amsterdam)";
  if (sym.endsWith(".SW")) return "Switzerland (SIX Exchange)";
  if (sym.endsWith(".CO")) return "Denmark (Nasdaq Copenhagen)";
  if (sym.endsWith(".MI")) return "Italy (Borsa Italiana)";
  if (sym.endsWith(".MC")) return "Spain (Bolsa de Madrid)";
  if (sym.endsWith(".T")) return "Japan (Tokyo Stock Exchange)";
  if (sym.endsWith(".HK")) return "China / Hong Kong (HKEX)";
  if (sym.endsWith(".KS")) return "South Korea (KRX)";
  if (sym.endsWith(".TW")) return "Taiwan (TWSE)";
  if (sym.endsWith(".AX")) return "Australia (ASX)";
  if (sym.endsWith(".SI")) return "Singapore (SGX)";
  if (sym.endsWith(".TO")) return "Canada (Toronto TSX)";
  if (sym.endsWith(".SA")) return "Brazil (B3 Sao Paulo)";
  if (sym.endsWith(".SR")) return "Saudi Arabia (Tadawul)";
  if (sym.endsWith("-USD")) return "Global 24/7 Crypto Market";
  if (sym.endsWith("=F")) return "Global Commodities Market";
  if (sym.endsWith("=X")) return "Global Currency (Forex) Market";
  return "United States (NYSE / NASDAQ)";
}

function cur(sym = null) {
  if (sym) return currencyForSymbol(sym);
  return state.brief?.currency_symbol || state.profileDetails[state.profile]?.currency_symbol || "$";
}

function fmtMoney(v, decimals = 2, sym = null) {
  if (v === null || v === undefined || Number.isNaN(Number(v))) return "N/A";
  const prefix = cur(sym);
  const numStr = Number(v).toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
  return prefix === "p" ? `${numStr}p` : `${prefix}${numStr}`;
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.remove("hidden");
  clearTimeout(showToast._t);
  showToast._t = setTimeout(() => el.classList.add("hidden"), 3400);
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

function confidenceLabel(score) {
  if (score >= 90) return `Very Strong (${Math.round(score)}%)`;
  if (score >= 80) return `Strong (${Math.round(score)}%)`;
  if (score >= 70) return `Good (${Math.round(score)}%)`;
  return `Low (${Math.round(score)}%)`;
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
  if (state.onDemandTicket && ticketKey(state.onDemandTicket) === state.selectedKey) {
    return state.onDemandTicket;
  }
  return getAllTickets().find((t) => ticketKey(t) === state.selectedKey) || null;
}

/** Smart sizing that works cleanly for EVERY budget & EVERY global currency */
function computeSimpleSizing(t) {
  const rawInput = Number($("capitalInput").value);
  const capital = rawInput > 0 ? rawInput : (PROFILE_DEFAULTS[state.profile]?.budget || 100000);
  const riskPct = Math.max(0.25, Math.min(3.0, Number($("riskPctInput").value) || 1.0));
  const regimeCap = (state.brief?.regime?.risk_exposure_cap_pct || 100) / 100;
  const entry = t.current_price;
  const riskUnit = Math.max(Math.abs(entry - t.stop_loss), entry * 0.002);

  const cbMult = state.brief?.learning?.adaptive_params?.circuit_breaker_active ? 0.5 : 1.0;
  const scaleFactor = state.brief?.learning?.adaptive_params?.kelly_scale || 0.35;
  const blendedR = 0.5 * t.risk_reward_t1 + 0.5 * t.risk_reward_t2;
  const edgeScore = Math.max(0, t.meta_probability - (1 - t.meta_probability) / Math.max(0.5, blendedR));
  const scaledEdge = edgeScore * scaleFactor * cbMult;
  const maxRiskFrac = (riskPct / 100) * regimeCap;
  const effRiskFrac = t.direction === "NEUTRAL" ? 0 : Math.min(scaledEdge > 0 ? scaledEdge : maxRiskFrac * 0.5, maxRiskFrac);

  const isCrypto = t.symbol.endsWith("-USD");
  const qtyByRisk = (capital * effRiskFrac) / riskUnit;
  const qtyByCap = (capital * 0.15 * regimeCap) / Math.max(entry, 0.0001);
  let rawQty = t.direction === "NEUTRAL" ? 0 : Math.max(0, Math.min(qtyByRisk, qtyByCap));

  let qty = isCrypto ? Number(rawQty.toFixed(4)) : Math.floor(rawQty);
  let minShareMode = false;
  let unaffordable = false;

  if (t.direction !== "NEUTRAL") {
    if (isCrypto) {
      // Crypto supports fractional buying (e.g., 0.015 BTC) for any budget!
      if (qty <= 0) qty = Number(Math.min((capital * 0.1) / entry, capital / entry).toFixed(4));
    } else if (capital < entry) {
      qty = 0;
      unaffordable = true;
    } else if (qty === 0) {
      qty = 1;
      minShareMode = true;
    }
  }

  const isSingleShare = !isCrypto && qty === 1;
  const halfQty = isCrypto ? Number((qty / 2).toFixed(4)) : (qty >= 2 ? Math.floor(qty / 2) : 0);
  const remQty = isCrypto ? Number((qty - halfQty).toFixed(4)) : (qty - halfQty);
  const capReq = qty * entry;
  const maxLoss = qty * riskUnit;
  const feeBuf = entry * (t.horizon === "intraday" ? 0.0018 : 0.0032);
  const breakevenPrice = t.direction === "SHORT" ? entry - feeBuf : entry + feeBuf;

  const profitT1Half = isSingleShare ? Math.abs(t.target_1 - entry) : halfQty * Math.abs(t.target_1 - entry);
  const totalProfit = isSingleShare
    ? Math.abs(t.target_2 - entry)
    : halfQty * Math.abs(t.target_1 - entry) + remQty * Math.abs(t.target_2 - entry);
  const returnPct = capReq > 0 ? (totalProfit / capReq) * 100 : 0;
  const t1Pct = entry > 0 ? (Math.abs(t.target_1 - entry) / entry) * 100 : 0;
  const t2Pct = entry > 0 ? (Math.abs(t.target_2 - entry) / entry) * 100 : 0;
  const riskPricePct = entry > 0 ? (riskUnit / entry) * 100 : 0;

  return {
    capital,
    riskPct,
    entry,
    riskUnit,
    qty,
    isCrypto,
    isSingleShare,
    minShareMode,
    unaffordable,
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
    t1Pct,
    t2Pct,
    riskPricePct,
  };
}

function buildPlainEnglishPlan(t, sz) {
  const sym = t.symbol;
  const name = companyName(sym);
  const ticker = cleanTicker(sym);
  const marketPlace = marketPlaceForSymbol(sym);
  const isReady = t.action.startsWith("READY_");
  const isLong = t.direction === "LONG";
  const isShort = t.direction === "SHORT";
  const isIntra = t.horizon === "intraday";
  const isIndia = sym.endsWith(".NS") || sym.endsWith(".BO");
  const isCrypto = sym.endsWith("-USD");
  const [ezLo, ezHi] = t.entry_zone;
  const inZone = t.current_price >= ezLo && t.current_price <= ezHi;

  const unitWord = sz.isCrypto ? `${sz.qty} ${ticker.replace("-USD", "")}` : (sz.qty === 1 ? "1 share" : `${sz.qty} shares`);
  const halfWord = sz.isCrypto ? `${sz.halfQty} ${ticker.replace("-USD", "")}` : `${sz.halfQty} shares`;
  const remWord = sz.isCrypto ? `${sz.remQty} ${ticker.replace("-USD", "")}` : (sz.remQty === 1 ? "1 share" : `${sz.remQty} shares`);

  const enterTime = isCrypto
    ? (inZone ? "right now (crypto trades 24/7)" : `when price enters ${fmtMoney(ezLo, 2, sym)} – ${fmtMoney(ezHi, 2, sym)}`)
    : isIntra
      ? (isIndia ? "today between 9:30 AM and 2:15 PM IST" : "during active local market hours today (avoid first & last 15 min)")
      : (inZone ? "right now (price is inside the good buy range)" : `once the price enters ${fmtMoney(ezLo, 2, sym)} – ${fmtMoney(ezHi, 2, sym)}`);

  const exitDeadlineDate = addTradingDays(state.brief?.generated_at, 60);
  const closeByShort = isIntra
    ? (isIndia ? "today by 3:10 PM IST" : isCrypto ? "within 24 hours" : "15 minutes before today's market close")
    : `by ${exitDeadlineDate} (or earlier when the profit goal hits)`;
  const closeByCompact = isIntra
    ? (isIndia ? "Close by 3:10 PM today" : isCrypto ? "Close within 24h" : "Close before market close")
    : `Hold up to ${exitDeadlineDate}`;

  let verdictLabel = "SKIP FOR NOW";
  let verdictPillClass = "vp-skip";
  let heroClass = "verdict-avoid";
  let p1 = "";
  let p2 = "";
  let p3 = "";

  if (isReady && sz.unaffordable) {
    verdictLabel = "BUDGET TOO SMALL FOR 1 SHARE";
    verdictPillClass = "vp-wait";
    heroClass = "verdict-avoid";
    p1 = `<strong>Budget note:</strong> 1 share of <strong>${name}</strong> costs <strong>${fmtMoney(sz.entry, 2, sym)}</strong>, which is above your current budget of <strong>${fmtMoney(sz.capital, 0, sym)}</strong>.`;
    p2 = `<strong>What to do:</strong> Raise "My Total Budget" above <strong>${fmtMoney(Math.ceil(sz.entry), 0, sym)}</strong> or pick a lower-priced company from the grid above.`;
    p3 = `<strong>Setup levels if you adjust budget:</strong> Good buy range <strong>${fmtMoney(ezLo, 2, sym)} – ${fmtMoney(ezHi, 2, sym)}</strong>, profit goal <strong>${fmtMoney(t.target_2, 2, sym)} (+${sz.t2Pct.toFixed(1)}%)</strong>, safety exit <strong>${fmtMoney(t.stop_loss, 2, sym)}</strong>.`;
  } else if (isReady && isLong) {
    verdictLabel = inZone ? "BUY RIGHT NOW" : "READY TO BUY";
    verdictPillClass = "vp-buy";
    heroClass = "";
    const minNote = sz.minShareMode ? ` <em>(1 share is the smallest amount you can buy with your current budget.)</em>` : "";
    p1 = `<strong>When to start:</strong> Buy <strong>${unitWord} of ${name}</strong> ${enterTime} while the price is between <strong>${fmtMoney(ezLo, 2, sym)} and ${fmtMoney(ezHi, 2, sym)}</strong> (cost: <strong>${fmtMoney(sz.capReq, 0, sym)}</strong>).${minNote}`;
    if (sz.isSingleShare) {
      p2 = `<strong>When to sell &amp; book profit:</strong> When the price rises to <strong>${fmtMoney(t.target_1, 2, sym)}</strong> (+${sz.t1Pct.toFixed(1)}%), move your safety exit up to <strong>${fmtMoney(sz.breakevenPrice, 2, sym)}</strong> so you cannot lose money on your share. Sell your <strong>1 share</strong> at <strong>${fmtMoney(t.target_2, 2, sym)}</strong> — or exit ${closeByShort} — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0, sym)} (+${sz.returnPct.toFixed(1)}%)</strong>.`;
    } else {
      p2 = `<strong>When to sell &amp; book profit:</strong> Sell your first half (<strong>${halfWord}</strong>) when the price reaches <strong>${fmtMoney(t.target_1, 2, sym)}</strong> to lock <strong>+${fmtMoney(sz.profitT1Half, 0, sym)}</strong> cash profit, and immediately move your safety exit up to <strong>${fmtMoney(sz.breakevenPrice, 2, sym)}</strong> so the rest cannot lose money. Sell the remaining <strong>${remWord}</strong> at <strong>${fmtMoney(t.target_2, 2, sym)}</strong> — or exit ${closeByShort} — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0, sym)} (+${sz.returnPct.toFixed(1)}%)</strong>.`;
    }
    p3 = `<strong>Safety protection:</strong> Right after buying, set an automatic exit at <strong>${fmtMoney(t.stop_loss, 2, sym)}</strong>. No price move is ever 100% certain, so if it drops instead of rising, your loss stops at <strong>${fmtMoney(sz.maxLoss, 0, sym)} (${sz.maxLossPct.toFixed(2)}% of your budget)</strong>.`;
  } else if (isReady && isShort) {
    verdictLabel = "SAME-DAY DROP TRADE";
    verdictPillClass = "vp-short";
    heroClass = "verdict-short";
    p1 = `<strong>When to start:</strong> Open a <strong>Same-Day Drop Trade</strong> (sell first, buy back lower) on <strong>${unitWord} of ${name}</strong> ${enterTime} near <strong>${fmtMoney(sz.entry, 2, sym)}</strong> (valid range: <strong>${fmtMoney(ezLo, 2, sym)} – ${fmtMoney(ezHi, 2, sym)}</strong>). <em>If you only want regular Buy-Low-Sell-High trades, switch "Trade Style" to Long-Term.</em>`;
    p2 = sz.isSingleShare
      ? `<strong>When to close &amp; book profit:</strong> If the price drops to <strong>${fmtMoney(t.target_1, 2, sym)}</strong>, move your safety exit down to <strong>${fmtMoney(sz.breakevenPrice, 2, sym)}</strong>. Buy back at <strong>${fmtMoney(t.target_2, 2, sym)}</strong> — and <strong>always close ${closeByShort}</strong> — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0, sym)}</strong>.`
      : `<strong>When to close &amp; book profit:</strong> Buy back half (<strong>${halfWord}</strong>) at <strong>${fmtMoney(t.target_1, 2, sym)}</strong> to lock <strong>+${fmtMoney(sz.profitT1Half, 0, sym)}</strong> profit and move your safety exit to <strong>${fmtMoney(sz.breakevenPrice, 2, sym)}</strong>. Close the rest at <strong>${fmtMoney(t.target_2, 2, sym)}</strong> — and <strong>close everything ${closeByShort}</strong> — for a target profit of <strong>+${fmtMoney(sz.totalProfit, 0, sym)}</strong>.`;
    p3 = `<strong>Safety protection:</strong> Set an automatic exit at <strong>${fmtMoney(t.stop_loss, 2, sym)}</strong> right away. If the price goes up instead of down, your loss stops at <strong>${fmtMoney(sz.maxLoss, 0, sym)}</strong>.`;
  } else if (t.action === "WATCHLIST" && t.direction !== "NEUTRAL") {
    verdictLabel = "WAIT — NOT READY YET";
    verdictPillClass = "vp-wait";
    heroClass = "verdict-avoid";
    p1 = `<strong>What to do:</strong> <strong>Wait before trading ${name}.</strong> It is showing early movement, but the price or buying strength is not strong enough yet for a clean trade.`;
    p2 = `<strong>What to watch for:</strong> Wait until it moves cleanly into <strong>${fmtMoney(ezLo, 2, sym)} – ${fmtMoney(ezHi, 2, sym)}</strong>, or pick one of the green <strong>BUY NOW</strong> companies above.`;
    p3 = `<strong>Why wait:</strong> Skipping uncertain trades is the simplest way to keep your money growing smoothly.`;
  } else {
    verdictLabel = "SKIP FOR NOW";
    verdictPillClass = "vp-skip";
    heroClass = "verdict-avoid";
    p1 = `<strong>What to do:</strong> <strong>Do not trade ${name} right now.</strong> The price is moving sideways or downward without a clear profit setup.`;
    p2 = `<strong>Better choice:</strong> Pick one of the green <strong>BUY NOW</strong> companies above (or switch Country / Market at the top to explore other countries).`;
    p3 = `<strong>Why skip:</strong> Forcing a trade when there is no clear upward trend leads to avoidable losses.`;
  }

  const simpleReasons = [];
  const f = t.factor_scores || {};
  if ((f.trend_template ?? 0) >= 0.4) simpleReasons.push("The price has been climbing steadily over the past several months.");
  else if ((f.trend_template ?? 0) <= -0.3) simpleReasons.push("The price has been falling recently — risky to buy right now.");
  if ((f.relative_strength ?? 0) >= 0.25) simpleReasons.push("It is performing better than the overall market right now.");
  if ((f.base_vcp_quality ?? 0) >= 0.5) simpleReasons.push("Price swings have calmed down near a strong launch point.");
  if ((f.orb_breakout ?? 0) >= 0.5) simpleReasons.push("Price broke above today's early high with strong buying activity.");
  else if ((f.orb_breakout ?? 0) <= -0.5) simpleReasons.push("Price broke below today's early low with strong selling pressure.");
  if ((f.rvol_confirmation ?? 0) >= 0.25) simpleReasons.push("More people than usual are actively trading this today.");
  if ((f.liquidity_sweep ?? 0) >= 0.4) simpleReasons.push("Strong buyers stepped in right after a brief dip.");
  if (t.feasibility_score >= 85) simpleReasons.push(`High confidence setup (${Math.round(t.feasibility_score)}%) with easy buying/selling and low fees.`);
  if (!simpleReasons.length) simpleReasons.push("Signals are mixed right now — no strong advantage to entering yet.");

  const copySummary = [
    `SIMPLE TRADE PLAN: ${name.toUpperCase()} (Search: ${ticker}) — ${marketPlace}`,
    `RECOMMENDATION: ${verdictLabel}`,
    `WHEN TO START: ${enterTime}`,
    `ENTRY PRICE: ${fmtMoney(sz.entry, 2, sym)} (Valid range: ${fmtMoney(ezLo, 2, sym)} to ${fmtMoney(ezHi, 2, sym)})`,
    `AMOUNT: ${unitWord} (${fmtMoney(sz.capReq, 0, sym)})`,
    `FIRST PROFIT CHECKPOINT: ${fmtMoney(t.target_1, 2, sym)} -> move safety exit to ${fmtMoney(sz.breakevenPrice, 2, sym)}`,
    `FINAL PROFIT GOAL: ${fmtMoney(t.target_2, 2, sym)} (+${fmtMoney(sz.totalProfit, 0, sym)} target profit)`,
    `LATEST EXIT TIME: ${closeByShort}`,
    `SAFETY EXIT (MAX LOSS): ${fmtMoney(t.stop_loss, 2, sym)} (max loss ${fmtMoney(sz.maxLoss, 0, sym)})`,
  ].join("\n");

  return {
    sym,
    name,
    ticker,
    marketPlace,
    unitWord,
    halfWord,
    remWord,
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

function buildPlainLearningLessons(l) {
  const lessons = [];
  if (l.drift_warning) {
    lessons.push("Recent market movement changed pace, so the bot automatically lowered suggested trade sizes to stay extra careful.");
  }
  if (l.graded_signals_count > 0) {
    lessons.push(`Checked ${l.graded_signals_count} completed past calls against real market prices today and logged any lessons.`);
  } else if (l.cumulative_signals_evaluated === 0) {
    lessons.push("Today's global picks are saved. After the next trading session, the bot automatically checks every call against real prices and learns from mistakes.");
  } else {
    lessons.push(`The bot has reviewed ${l.cumulative_signals_evaluated} past calls so far and continuously adjusts its rules from real results.`);
  }
  lessons.push("Safety exit spacing is automatically tuned from past winning price swings so good trades aren't closed too early.");
  return lessons;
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
  $("insiderCountBadge").textContent = (state.insiderFeed?.filings?.length || 0) + (state.insiderFeed?.news?.length || 0);
  $("radarCountBadge").textContent = (b.future_opportunities || []).length;
  $("openExecBadge").textContent = state.executions.filter((e) => e.status === "OPEN").length;
  $("lastUpdatedMeta").textContent = `Updated: ${b.generated_at.replace("T", " ").slice(0, 16)} UTC`;

  $("regimeStrip").innerHTML = `
    <span class="badge ${mood.cls}">${mood.text}</span>
    <span>${companyName(r.benchmark_symbol)}: <strong>${fmtMoney(r.benchmark_price, 2, r.benchmark_symbol)}</strong></span>`;

  if (l.drift_warning) {
    $("alertBanner").innerHTML = `<span><strong>Auto Safety Notice:</strong> Market behavior shifted recently, so the bot automatically reduced suggested trade sizes to protect your money.</span><span class="badge b-watch">Extra Safe Sizing On</span>`;
    $("alertBanner").classList.remove("hidden");
  } else {
    $("alertBanner").classList.add("hidden");
  }

  const bestIndustries = (r.sector_rankings || []).filter((s) => s.trend_status === "LEADING").map((s) => s.sector).slice(0, 2).join(", ") || "Be Selective";
  const topPick = ready[0];
  const topPickText = topPick ? `${companyName(topPick.symbol)}` : "Wait for stronger setup";

  $("deskKpis").innerHTML = `
    <div class="kpi-card">
      <div class="kpi-label">Ready Picks in This Market</div>
      <div class="kpi-value" style="color:var(--green)">${ready.length} Ready</div>
      <div class="kpi-sub">Top Pick: <strong>${topPickText}</strong></div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Worldwide Companies Directory</div>
      <div class="kpi-value" style="font-size:15px;margin-top:6px">${state.worldDirectory.length ? state.worldDirectory.length.toLocaleString() + "+ Companies" : state.profiles.length + " Global Regions"}</div>
      <div class="kpi-sub">${state.isStaticCloud ? "Official SEC + NSE Global Directory + 8 Live Regions" : "All 50,000+ global stocks & live SEC Form 4 filings"}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Best Industries Here</div>
      <div class="kpi-value" style="font-size:14px;margin-top:6px">${bestIndustries}</div>
      <div class="kpi-sub">${r.breadth_above_50dma}% of tracked companies moving up</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">How Profit Is Protected</div>
      <div class="kpi-value" style="font-size:15px;margin-top:6px">Lock Profit Early</div>
      <div class="kpi-sub">Max ${$("riskPctInput").value}% loss limit • Break-even shift at Goal 1</div>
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
    container.innerHTML = `<div class="empty-state" style="padding:20px">No matches in this region's active filter — check the <strong>Worldwide Search Dropdown</strong> above, or click <strong>"All in This Market"</strong>.</div>`;
    return;
  }

  if (!state.onDemandTicket && (!state.selectedKey || !filtered.some((t) => ticketKey(t) === state.selectedKey))) {
    state.selectedKey = ticketKey(filtered[0]);
  }

  container.innerHTML = filtered
    .map((t) => {
      const sz = computeSimpleSizing(t);
      const plan = buildPlainEnglishPlan(t, sz);
      const isSel = ticketKey(t) === state.selectedKey;
      const sym = t.symbol;
      const shortBadge = t.action === "READY_LONG"
        ? (sz.unaffordable ? `<span class="badge b-watch">NEEDS ${fmtMoney(Math.ceil(sz.entry), 0, sym)}+</span>` : `<span class="badge b-long">BUY NOW</span>`)
        : t.action === "READY_SHORT"
          ? `<span class="badge b-short">DROP TRADE</span>`
          : t.action === "WATCHLIST"
            ? `<span class="badge b-watch">WAIT</span>`
            : `<span class="badge b-muted">SKIP</span>`;

      const rightStat = !plan.isReady
        ? `<strong class="muted">Wait</strong>`
        : sz.unaffordable
          ? `<strong class="muted">+${sz.t2Pct.toFixed(1)}% goal</strong>`
          : `<strong class="pos">Profit +${fmtMoney(sz.totalProfit, 0, sym)}</strong>`;

      return `
        <div class="ticket-item ${isSel ? "selected" : ""}" data-key="${ticketKey(t)}">
          <div class="ti-top">
            <div class="ti-sym" title="${plan.name}">${plan.name}</div>
            ${shortBadge}
          </div>
          <div class="ti-meta">${plan.ticker} • ${plan.closeByCompact}</div>
          <div class="ti-compact-stats">
            <span>${fmtMoney(t.current_price, 2, sym)}</span>
            ${rightStat}
          </div>
        </div>`;
    })
    .join("");

  container.querySelectorAll(".ticket-item").forEach((el) => {
    el.onclick = () => {
      state.onDemandTicket = null;
      state.directoryInspect = null;
      state.selectedKey = el.dataset.key;
      renderQueue();
      renderWorkbench();
      $("workbenchPane")?.scrollIntoView({ behavior: "smooth", block: "start" });
    };
  });
}

/** Render live SEC EDGAR filings + directory profile when inspecting any of the 13,000+ companies on static GitHub Pages */
function renderDirectoryInspectCard(info) {
  const pane = $("workbenchPane");
  const filingRows = (info.secFilings || []).map((f) => `
    <tr>
      <td><span class="badge ${f.form === "4" ? "b-long" : "b-info"}">Form ${f.form}</span></td>
      <td>${f.description || f.form}</td>
      <td class="num">${f.filingDate}</td>
      <td class="num"><a class="ext-link" href="${f.url}" target="_blank" rel="noopener">Verify on SEC.gov ↗</a></td>
    </tr>`).join("");

  pane.innerHTML = `
    <div class="hero-plan">
      <div class="hero-verdict-row">
        <div>
          <div class="hero-company">${info.name}</div>
          <div class="hero-ticker-sub">Broker search code: <strong>${info.symbol}</strong> • ${info.market} ${info.cik ? `• Official SEC CIK: ${info.cik}` : ""}</div>
        </div>
        <span class="verdict-pill vp-buy">VERIFIED GLOBAL LISTING</span>
      </div>

      <div class="plain-brief">
        <p><strong>Proven Data Guarantee:</strong> TradeGuide never guesses or invents trade numbers. ${info.symbol} is verified in our official global directory (${state.worldDirectory.length.toLocaleString()}+ companies), and full real-time price-action analysis is available instantly on your local TradeGuide server.</p>
        <p><strong>To run a live chart &amp; profit plan for ${info.name}:</strong> Open TradeGuide locally (<code>python -m market_bot serve</code>) and search <strong>${info.symbol}</strong> — it pulls 2 years of live exchange prices and calculates exact entry, profit targets, and safety stop in ~1 second.</p>
      </div>

      ${filingRows ? `
        <h3 style="font-size:14.5px;margin:10px 0 8px">Live Official SEC EDGAR Filings (Fetched Directly From SEC.gov)</h3>
        <table>
          <thead><tr><th>Filing</th><th>Type</th><th class="num">Date</th><th class="num">Official Source</th></tr></thead>
          <tbody>${filingRows}</tbody>
        </table>` : `<p class="muted">${info.secMessage || "No U.S. SEC EDGAR filings found for this non-US exchange ticker."}</p>`}

      <div class="proven-strip">
        <span>Data Source: Official SEC EDGAR &amp; NSE India Public Registries • Zero Demo or Guessed Data</span>
        <button class="btn btn-secondary btn-sm" id="copyLocalCmdBtn">Copy Local Launch Command</button>
      </div>
    </div>`;

  $("copyLocalCmdBtn").onclick = () => copyText("python -m market_bot serve --profile india_nse --port 8765", "Copied local server command!");
}

async function renderWorkbench() {
  if (state.directoryInspect) {
    renderDirectoryInspectCard(state.directoryInspect);
    return;
  }
  const t = getSelectedTicket();
  const pane = $("workbenchPane");
  if (!t) {
    pane.innerHTML = `<div class="empty-state">Select any company above or search any global company to see its plain-English trade plan.</div>`;
    return;
  }

  const sym = t.symbol;
  const sz = computeSimpleSizing(t);
  const plan = buildPlainEnglishPlan(t, sz);
  const sideWord = plan.isShort ? "Short Sell" : "Buy";
  const exitWord = plan.isShort ? "Buy Back" : "Sell";

  const step3Title = sz.isSingleShare
    ? `Protect Your Gain: When price reaches ${fmtMoney(t.target_1, 2, sym)}, move your Safety Exit to ${fmtMoney(sz.breakevenPrice, 2, sym)}`
    : `Lock Half Your Profit: ${exitWord} ${plan.halfWord} at ${fmtMoney(t.target_1, 2, sym)} (+${fmtMoney(sz.profitT1Half, 0, sym)})`;
  const step3Sub = sz.isSingleShare
    ? `Because you hold 1 share, moving your safety exit up to ${fmtMoney(sz.breakevenPrice, 2, sym)} protects your share so it cannot turn into a loss.`
    : `Right after that completes, move your safety exit on the remaining ${plan.remWord} to <strong>${fmtMoney(sz.breakevenPrice, 2, sym)}</strong> so you cannot lose money on the trade.`;

  const step4Title = sz.isSingleShare
    ? `Book Your Profit: ${exitWord} your 1 share at ${fmtMoney(t.target_2, 2, sym)} (+${fmtMoney(sz.totalProfit, 0, sym)})`
    : `Book Final Profit: ${exitWord} remaining ${plan.remWord} at ${fmtMoney(t.target_2, 2, sym)}`;

  const profitTileDetail = sz.unaffordable
    ? `Target price ${fmtMoney(t.target_2, 2, sym)} (+${sz.t2Pct.toFixed(1)}%) • Raise budget to ${fmtMoney(Math.ceil(sz.entry), 0, sym)}+`
    : sz.isSingleShare
      ? `Protect at ${fmtMoney(t.target_1, 2, sym)} • Sell at ${fmtMoney(t.target_2, 2, sym)} • Latest: ${plan.closeByShort}`
      : `Half @ ${fmtMoney(t.target_1, 2, sym)} (+${fmtMoney(sz.profitT1Half, 0, sym)}) • Rest @ ${fmtMoney(t.target_2, 2, sym)} • Latest: ${plan.closeByShort}`;

  pane.innerHTML = `
    <!-- HERO PLAIN-ENGLISH ACTION CARD -->
    <div class="hero-plan ${plan.heroClass}">
      <div class="hero-verdict-row">
        <div>
          <div class="hero-company">${plan.name}</div>
          <div class="hero-ticker-sub">Broker search code: <strong>${plan.ticker}</strong> • ${plan.marketPlace} • ${t.sector} • ${plan.isIntra ? "Same-Day Trade (Close Today)" : "Long-Term Trade (Weeks to Months)"}</div>
        </div>
        <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap">
          <div class="wb-price">${fmtMoney(t.current_price, 2, sym)}</div>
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
          <div class="st-label">1. When to Start</div>
          <div class="st-val" style="color:var(--cyan)">${plan.isReady && !sz.unaffordable ? (plan.inZone ? "Right Now" : "At Buy Zone") : "Wait / Adjust"}</div>
          <div class="st-detail">${plan.enterTime}</div>
        </div>
        <div class="simple-tile t-size">
          <div class="st-label">2. How Much to Put In</div>
          <div class="st-val">${sz.unaffordable ? "Budget Low" : plan.unitWord}</div>
          <div class="st-detail">${sz.unaffordable ? `1 share costs ${fmtMoney(sz.entry, 2, sym)} (above your ${fmtMoney(sz.capital, 0, sym)} budget)` : `${fmtMoney(sz.capReq, 0, sym)} (${sz.posPct.toFixed(1)}% of your ${fmtMoney(sz.capital, 0, sym)})`}</div>
        </div>
        <div class="simple-tile t-profit">
          <div class="st-label">3. Profit Goal &amp; Exit Time</div>
          <div class="st-val pos">${sz.unaffordable ? `+${sz.t2Pct.toFixed(1)}%` : `+${fmtMoney(sz.totalProfit, 0, sym)}`}</div>
          <div class="st-detail">${profitTileDetail}</div>
        </div>
        <div class="simple-tile t-safety">
          <div class="st-label">4. Safety Exit (Max Loss)</div>
          <div class="st-val neg">${fmtMoney(t.stop_loss, 2, sym)}</div>
          <div class="st-detail">${sz.unaffordable ? `Protects downside at -${sz.riskPricePct.toFixed(1)}% per share` : `Auto-exit so max loss stays at ${fmtMoney(sz.maxLoss, 0, sym)} (${sz.maxLossPct.toFixed(2)}%)`}</div>
        </div>
      </div>

      <div class="proven-strip">
        <span><strong>Verified Analysis:</strong> Computed from 2 years of real exchange prices + 15-min bars — never demo or guessed.</span>
        <span>Data Verified: ${(state.brief?.generated_at || "").replace("T", " ").slice(0, 16)} UTC</span>
      </div>
    </div>

    <!-- CLEAN PRICE CHART WITH PLAIN-ENGLISH LABELS -->
    <div class="card">
      <div class="card-head" style="margin-bottom:8px">
        <div>
          <h3>Visual Price Map for ${plan.name}</h3>
          <p class="muted">Yellow Line = Average Trend • Blue = Enter Here • Green = Profit Goals • Red = Safety Exit</p>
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
            <h3>Step-by-Step: Exactly What to Do in Your Broker App</h3>
            <p class="muted">Follow these 4 steps in order — works on Zerodha, Groww, Upstox, Robinhood, Interactive Brokers, Trading 212, Binance, or any broker.</p>
          </div>
        </div>

        ${sz.unaffordable ? `<div class="empty-state" style="padding:22px">Raise <strong>My Total Budget</strong> above <strong>${fmtMoney(Math.ceil(sz.entry), 0, sym)}</strong> at the top to generate exact share steps for ${plan.name}, or pick a lower-priced company above.</div>` : `
        <div class="step-card-list">
          <div class="step-item">
            <div class="step-left">
              <div class="step-badge">1</div>
              <div class="step-text">
                <strong>${sideWord} ${plan.unitWord} of ${plan.name} (${plan.ticker}) near ${fmtMoney(sz.entry, 2, sym)}</strong>
                <span>Good price range: ${fmtMoney(t.entry_zone[0], 2, sym)} to ${fmtMoney(t.entry_zone[1], 2, sym)} • Choose ${plan.isIntra ? "Intraday (Same-Day)" : "Delivery / Regular"} order.</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep1">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--red-soft);color:var(--red)">2</div>
              <div class="step-text">
                <strong>Immediately set an automatic Safety Exit (${exitWord}) for ${plan.unitWord} at ${fmtMoney(t.stop_loss, 2, sym)}</strong>
                <span>Protects your money automatically if the price moves against you (max loss ${fmtMoney(sz.maxLoss, 0, sym)}).</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep2">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--green-soft);color:var(--green)">3</div>
              <div class="step-text">
                <strong>${step3Title}</strong>
                <span>${step3Sub}</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep3">Copy</button>
          </div>

          <div class="step-item">
            <div class="step-left">
              <div class="step-badge" style="background:var(--green-soft);color:var(--green)">4</div>
              <div class="step-text">
                <strong>${step4Title}</strong>
                <span>Total target profit: <strong>+${fmtMoney(sz.totalProfit, 0, sym)}</strong>. If neither profit goal nor safety exit hits, close everything <strong>${plan.closeByShort}</strong>.</span>
              </div>
            </div>
            <button class="btn btn-secondary btn-sm" id="copyStep4">Copy</button>
          </div>
        </div>

        <div class="action-bar">
          <button id="copyFullTicketBtn" class="btn btn-primary">Copy Full Plain-English Plan</button>
          <button id="logExecBtn" class="btn btn-success" ${sz.qty <= 0 ? "disabled" : ""}>I Took This Trade (Track Profit)</button>
        </div>`}
      </div>

      <div class="card">
        <div class="card-head" style="margin-bottom:6px">
          <h3>Why the Bot Says "${plan.verdictLabel}"</h3>
          <span class="badge ${plan.isReady ? "b-long" : "b-watch"}">Confidence: ${confidenceLabel(t.feasibility_score)}</span>
        </div>
        <ul class="bullet-list">${plan.simpleReasons.map((r) => `<li>${r}</li>`).join("")}</ul>

        <h3 style="font-size:13.5px;margin-top:14px">When to Cancel This Plan</h3>
        <ul class="bullet-list warn">
          <li>Skip the trade if the price jumps far outside <strong>${fmtMoney(t.entry_zone[0], 2, sym)} – ${fmtMoney(t.entry_zone[1], 2, sym)}</strong> (never chase a runaway price).</li>
          <li>Never remove your automatic safety exit at <strong>${fmtMoney(t.stop_loss, 2, sym)}</strong>.</li>
          <li>Always respect the latest exit deadline: <strong>${plan.closeByShort}</strong>.</li>
        </ul>
      </div>
    </div>

    <!-- Per-Company Verified Insider Activity & Real News -->
    <div class="card" id="companyInsiderCard">
      <div class="card-head" style="margin-bottom:6px">
        <div>
          <h3>Verified Insider Activity &amp; Corporate News — ${plan.name}</h3>
          <p class="muted">Official SEC Form 4 executive buy/sell filings and verified publisher disclosures (every link opens the primary source).</p>
        </div>
        <span class="badge b-info" id="companyInsiderBadge">Checking verified filings...</span>
      </div>
      <div id="companyInsiderBody" class="muted">Loading verified public disclosures...</div>
    </div>

    <!-- Plain-English Quick Price Summary -->
    <details class="pro-details">
      <summary>Quick Price &amp; Profit Summary (Plain Numbers)</summary>
      <ul class="bullet-list">
        <li><strong>Current Price:</strong> ${fmtMoney(t.current_price, 2, sym)} (Good buy range: ${fmtMoney(t.entry_zone[0], 2, sym)} – ${fmtMoney(t.entry_zone[1], 2, sym)})</li>
        <li><strong>First Profit Checkpoint:</strong> ${fmtMoney(t.target_1, 2, sym)} (+${sz.t1Pct.toFixed(1)}% move) → move safety stop to ${fmtMoney(sz.breakevenPrice, 2, sym)}</li>
        <li><strong>Final Profit Goal:</strong> ${fmtMoney(t.target_2, 2, sym)} (+${sz.t2Pct.toFixed(1)}% move)</li>
        <li><strong>Safety Exit Price:</strong> ${fmtMoney(t.stop_loss, 2, sym)} (-${sz.riskPricePct.toFixed(1)}% max drop)</li>
        <li><strong>Profit vs. Risk Balance:</strong> Target gain is roughly <strong>${t.risk_reward_t2}x larger</strong> than the maximum safety-stop loss.</li>
      </ul>
    </details>`;

  if (!sz.unaffordable && sz.qty > 0) {
    $("copyStep1").onclick = () => copyText(`${sideWord} ${plan.unitWord} of ${plan.ticker} around ${sz.entry.toFixed(2)}`, "Copied Step 1");
    $("copyStep2").onclick = () => copyText(`Safety Exit ${exitWord} ${plan.unitWord} of ${plan.ticker} at ${t.stop_loss.toFixed(2)}`, "Copied Step 2");
    $("copyStep3").onclick = () => copyText(sz.isSingleShare
      ? `When ${plan.ticker} hits ${t.target_1.toFixed(2)}, move safety exit to ${sz.breakevenPrice.toFixed(2)}`
      : `${exitWord} ${plan.halfWord} of ${plan.ticker} at ${t.target_1.toFixed(2)} then move safety exit to ${sz.breakevenPrice.toFixed(2)}`, "Copied Step 3");
    $("copyStep4").onclick = () => copyText(`${exitWord} ${plan.remWord} of ${plan.ticker} at ${t.target_2.toFixed(2)} (latest exit: ${plan.closeByShort})`, "Copied Step 4");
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
          quantity: Math.max(1, Math.round(sz.qty)),
          notes: `${plan.name} | Latest exit: ${plan.closeByShort}`,
        });
        showToast(`Tracking your ${plan.name} trade in "My Trades"!`);
        renderTopAndKpis();
        renderJournal();
      } finally {
        btn.disabled = false;
      }
    };
  }

  await loadAndDrawPriceChart(t, sz.entry);
  await loadCompanyInsiderSection(t.symbol, plan.name);
}

/** Populate the per-company Verified Insider Filings & News card using real local API, pre-bundled SEC feed, or direct CORS SEC.gov API */
async function loadCompanyInsiderSection(symbol, label) {
  const badge = $("companyInsiderBadge");
  const body = $("companyInsiderBody");
  if (!badge || !body) return;

  let intel = state.insiderCache[symbol];
  if (!intel && !state.isStaticCloud) {
    try {
      const r = await fetch(`api/insider?symbol=${encodeURIComponent(symbol)}&name=${encodeURIComponent(label)}`);
      if (r.ok) {
        intel = await r.json();
        state.insiderCache[symbol] = intel;
      }
    } catch { /* fallback below */ }
  }

  if (!intel) {
    const matchedFilings = (state.insiderFeed?.filings || []).filter((f) => f.symbol === symbol);
    const matchedNews = (state.insiderFeed?.news || []).filter((n) => n.symbol === symbol);
    let liveSecDocs = [];
    if (!matchedFilings.length && state.isStaticCloud) {
      const dirEntry = (state.worldDirectory || []).find((r) => r[0] === symbol && r[3]);
      if (dirEntry) {
        try {
          const cik = dirEntry[3];
          const sr = await fetch(`https://data.sec.gov/submissions/CIK${cik}.json`);
          if (sr.ok) {
            const sd = await sr.json();
            const rec = sd?.filings?.recent || {};
            const cikInt = String(parseInt(cik, 10));
            for (let i = 0; i < (rec.form || []).length && liveSecDocs.length < 6; i++) {
              const fm = rec.form[i];
              if (!["4", "10-K", "10-Q", "8-K", "6-K", "20-F"].includes(fm)) continue;
              const acc = rec.accessionNumber[i];
              const accClean = acc.replaceAll("-", "");
              liveSecDocs.push({
                form: fm,
                description: fm === "4" ? "Executive Insider Buy / Sell (Form 4)" : (rec.primaryDocDescription?.[i] || `SEC Form ${fm}`),
                filingDate: rec.filingDate[i],
                url: `https://www.sec.gov/Archives/edgar/data/${cikInt}/${accClean}/${acc}-index.htm`,
              });
            }
          }
        } catch { /* ignore */ }
      }
    }
    let summary = "";
    let signal = "VERIFIED_UPDATES";
    if (matchedFilings.length) {
      const buys = matchedFilings.filter((f) => f.transaction_kind === "OPEN_MARKET_BUY").length;
      const sells = matchedFilings.filter((f) => f.transaction_kind === "OPEN_MARKET_SELL").length;
      signal = buys > sells ? "INSIDER_BUYING" : (sells > 0 ? "INSIDER_SELLING" : "MIXED_OR_ROUTINE");
      summary = `Showing ${matchedFilings.length} verified official SEC Form 4 executive filing(s) (${buys} open-market buy, ${sells} open-market sale).`;
    } else if (liveSecDocs.length) {
      signal = "MIXED_OR_ROUTINE";
      summary = `Fetched ${liveSecDocs.length} live official SEC EDGAR filings directly from SEC.gov below (click any link to verify the original filing).`;
    } else if (matchedNews.length) {
      summary = `Showing ${matchedNews.length} verified corporate, promoter, and market-moving news item(s) with direct publisher links.`;
    } else {
      summary = "No recent SEC Form 4 filings or breaking corporate announcements cached for this company today — check the Insider News & Filings tab for global updates.";
      signal = "NO_RECENT_FILINGS";
    }
    intel = { symbol, insider_signal: signal, plain_summary: summary, filings: matchedFilings, news: matchedNews, liveSecDocs };
    state.insiderCache[symbol] = intel;
  }

  // Guard against stale async response if user already switched to another company
  if (getSelectedTicket()?.symbol !== symbol) return;

  const sigLabels = {
    INSIDER_BUYING: { text: "Executives Bought Shares", cls: "b-long" },
    INSIDER_SELLING: { text: "Recent Executive Sales", cls: "b-watch" },
    POSITIVE_CATALYSTS: { text: "Positive Corporate News", cls: "b-long" },
    CAUTION_NEWS: { text: "Risk News Spotted", cls: "b-short" },
    MIXED_OR_ROUTINE: { text: "Verified Filings Found", cls: "b-info" },
    VERIFIED_UPDATES: { text: "Verified Corporate News", cls: "b-info" },
    NO_RECENT_FILINGS: { text: "Quiet — No Major Filings", cls: "b-muted" },
  };
  const sb = sigLabels[intel.insider_signal] || sigLabels.VERIFIED_UPDATES;
  badge.textContent = sb.text;
  badge.className = `badge ${sb.cls}`;

  const filingsHtml = (intel.filings || []).length
    ? `<table style="margin-top:8px"><thead><tr><th>Executive &amp; Role</th><th>Action</th><th class="num">Shares &amp; Price</th><th class="num">Total Value</th><th class="num">Date</th><th class="num">Source</th></tr></thead><tbody>${intel.filings.map((f) => `
        <tr>
          <td><strong>${f.insider_name}</strong><div class="muted">${f.role}</div></td>
          <td><span class="badge ${f.transaction_kind === "OPEN_MARKET_BUY" ? "b-long" : f.transaction_kind === "OPEN_MARKET_SELL" ? "b-short" : "b-info"}">${f.plain_action}</span></td>
          <td class="num">${Number(f.shares).toLocaleString()} ${f.price ? `@ $${Number(f.price).toFixed(2)}` : ""}</td>
          <td class="num"><strong>${f.total_value ? "$" + Number(f.total_value).toLocaleString(undefined, { maximumFractionDigits: 0 }) : "Award/Grant"}</strong></td>
          <td class="num">${f.filing_date}</td>
          <td class="num"><a class="ext-link" href="${f.source_url}" target="_blank" rel="noopener">SEC.gov ↗</a></td>
        </tr>`).join("")}</tbody></table>`
    : "";

  const newsHtml = (intel.news || []).length
    ? `<div class="news-grid" style="margin-top:10px">${intel.news.slice(0, 4).map((n) => `
        <div class="news-card">
          <div>
            <span class="badge ${n.impact === "Positive News" ? "b-long" : n.impact === "Risk / Caution" ? "b-short" : "b-muted"}">${n.impact}</span>
            <div class="news-card-title" style="margin-top:6px">${n.title}</div>
          </div>
          <div class="news-card-foot">
            <span>${n.publisher} • ${(n.published || "").slice(0, 16)}</span>
            <a class="ext-link" href="${n.source_url}" target="_blank" rel="noopener">Read Source ↗</a>
          </div>
        </div>`).join("")}</div>`
    : "";

  const liveDocsHtml = (!filingsHtml && (intel.liveSecDocs || []).length)
    ? `<table style="margin-top:8px"><thead><tr><th>Official Filing</th><th>Description</th><th class="num">Date</th><th class="num">Verify</th></tr></thead><tbody>${intel.liveSecDocs.map((d) => `
        <tr>
          <td><span class="badge ${d.form === "4" ? "b-long" : "b-info"}">Form ${d.form}</span></td>
          <td>${d.description}</td>
          <td class="num">${d.filingDate}</td>
          <td class="num"><a class="ext-link" href="${d.url}" target="_blank" rel="noopener">SEC.gov ↗</a></td>
        </tr>`).join("")}</tbody></table>`
    : "";

  body.innerHTML = `<p style="color:var(--text);font-size:13px">${intel.plain_summary}</p>${filingsHtml}${liveDocsHtml}${newsHtml}`;
}

function renderInsiderTab() {
  const feed = state.insiderFeed || { filings: [], news: [] };
  const q = (state.insiderSearch || "").trim().toLowerCase();
  const filt = state.insiderFilter || "all";

  const filings = (feed.filings || []).filter((f) => {
    if (filt !== "all" && f.transaction_kind !== filt) return false;
    if (q) {
      const hay = `${f.symbol} ${f.company_name} ${f.insider_name} ${f.role} ${f.plain_action}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const news = (feed.news || []).filter((n) => {
    if (!q) return true;
    const hay = `${n.symbol} ${n.company_name} ${n.title} ${n.publisher}`.toLowerCase();
    return hay.includes(q);
  });

  const fWrap = $("insiderFilingsWrap");
  if (!filings.length) {
    fWrap.innerHTML = `<div class="empty-state" style="padding:20px">No official SEC Form 4 filings match this filter.</div>`;
  } else {
    fWrap.innerHTML = `
      <table>
        <thead><tr><th>Company</th><th>Executive &amp; Role</th><th>Action</th><th class="num">Shares &amp; Price</th><th class="num">Total Value</th><th class="num">Filed</th><th class="num">Verify</th></tr></thead>
        <tbody>
          ${filings.map((f) => `
            <tr>
              <td><strong>${companyName(f.symbol)}</strong><div class="muted">${f.symbol}</div></td>
              <td><strong>${f.insider_name}</strong><div class="muted">${f.role}</div></td>
              <td><span class="badge ${f.transaction_kind === "OPEN_MARKET_BUY" ? "b-long" : f.transaction_kind === "OPEN_MARKET_SELL" ? "b-short" : "b-info"}">${f.plain_action}</span></td>
              <td class="num">${Number(f.shares).toLocaleString()} ${f.price ? `@ $${Number(f.price).toFixed(2)}` : ""}</td>
              <td class="num"><strong>${f.total_value ? "$" + Number(f.total_value).toLocaleString(undefined, { maximumFractionDigits: 0 }) : "Stock Award"}</strong></td>
              <td class="num">${f.filing_date}</td>
              <td class="num"><a class="ext-link" href="${f.source_url}" target="_blank" rel="noopener">SEC.gov ↗</a></td>
            </tr>`).join("")}
        </tbody>
      </table>`;
  }

  const nWrap = $("insiderNewsWrap");
  if (!news.length) {
    nWrap.innerHTML = `<div class="empty-state" style="padding:20px">No verified corporate news items match this search.</div>`;
  } else {
    nWrap.innerHTML = `<div class="news-grid">${news.map((n) => `
      <div class="news-card">
        <div>
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px">
            <strong style="font-size:12px;color:var(--cyan)">${companyName(n.symbol)} (${cleanTicker(n.symbol)})</strong>
            <span class="badge ${n.impact === "Positive News" ? "b-long" : n.impact === "Risk / Caution" ? "b-short" : "b-muted"}">${n.impact}</span>
          </div>
          <div class="news-card-title">${n.title}</div>
        </div>
        <div class="news-card-foot">
          <span>${n.publisher} • ${(n.published || "").slice(0, 16)}</span>
          <a class="ext-link" href="${n.source_url}" target="_blank" rel="noopener">Read Source ↗</a>
        </div>
      </div>`).join("")}</div>`;
  }
}

/** Universal Worldwide Search Dropdown (searches all 8 regions instantly + live 50,000+ worldwide tickers locally!) */
let _searchTimer = null;
async function updateGlobalSearchDropdown(rawQuery) {
  const dd = $("globalSearchDropdown");
  const q = rawQuery.trim();
  if (q.length < 2) {
    dd.classList.add("hidden");
    dd.innerHTML = "";
    return;
  }

  const ql = q.toLowerCase();
  // 1. Instant cross-country matches across all 8 pre-analyzed global regions (133 leaders)
  const localMatches = (state.globalIndex || [])
    .filter((item) => {
      const nm = companyName(item.symbol).toLowerCase();
      return nm.includes(ql) || item.symbol.toLowerCase().includes(ql) || item.sector.toLowerCase().includes(ql) || item.profile_name.toLowerCase().includes(ql);
    })
    .slice(0, 6);
  const localSyms = new Set(localMatches.map((m) => m.symbol));

  // 2. All 13,000+ public companies worldwide (Official SEC EDGAR + Official NSE India directory)
  const dirMatches = (state.worldDirectory || [])
    .filter((row) => !localSyms.has(row[0]) && (row[0].toLowerCase().includes(ql) || row[1].toLowerCase().includes(ql) || row[2].toLowerCase().includes(ql)))
    .slice(0, 8);

  let liveMatches = [];
  if (!state.isStaticCloud) {
    try {
      const r = await fetch(`api/search?q=${encodeURIComponent(q)}`);
      if (r.ok) {
        const d = await r.json();
        const used = new Set([...localSyms, ...dirMatches.map((r) => r[0])]);
        liveMatches = (d.results || []).filter((m) => !used.has(m.symbol)).slice(0, 6);
      }
    } catch { /* ignore */ }
  }

  if (!localMatches.length && !dirMatches.length && !liveMatches.length) {
    dd.innerHTML = `<div class="gd-row"><div class="gd-sub">No public company found for "${q}". Try the company name or broker ticker symbol.</div></div>`;
    dd.classList.remove("hidden");
    return;
  }

  let html = "";
  if (localMatches.length) {
    html += `<div class="gd-section">Instant Full Trade Plan &amp; Chart (8 Global Regions)</div>`;
    html += localMatches.map((m) => `
      <div class="gd-row gd-local" data-profile="${m.profile}" data-symbol="${m.symbol}">
        <div>
          <div class="gd-name">${companyName(m.symbol)} <span class="muted">(${cleanTicker(m.symbol)})</span></div>
          <div class="gd-sub">${m.profile_name} • ${m.sector}</div>
        </div>
        <span class="badge ${m.action.startsWith("READY_") ? "b-long" : "b-muted"}">${m.action.startsWith("READY_") ? "BUY NOW" : fmtMoney(m.price, 2, m.symbol)}</span>
      </div>`).join("");
  }

  if (dirMatches.length) {
    html += `<div class="gd-section">Worldwide Public Directory (${state.worldDirectory.length.toLocaleString()}+ Official SEC &amp; NSE Companies)</div>`;
    html += dirMatches.map((row) => `
      <div class="gd-row gd-dir" data-symbol="${row[0]}" data-name="${row[1].replace(/"/g, "&quot;")}" data-market="${row[2].replace(/"/g, "&quot;")}" data-cik="${row[3] || ""}">
        <div>
          <div class="gd-name">${row[1]} <span class="muted">(${row[0]})</span></div>
          <div class="gd-sub">${row[2]}</div>
        </div>
        <span class="badge b-info">${state.isStaticCloud ? (row[3] ? "Live SEC Filings" : "Directory Info") : "Analyze Live"}</span>
      </div>`).join("");
  }

  if (liveMatches.length) {
    html += `<div class="gd-section">Live Worldwide Exchanges (50,000+ Symbols)</div>`;
    html += liveMatches.map((m) => `
      <div class="gd-row gd-live" data-symbol="${m.symbol}" data-name="${m.name.replace(/"/g, "&quot;")}">
        <div>
          <div class="gd-name">${m.name} <span class="muted">(${m.symbol})</span></div>
          <div class="gd-sub">${m.exchange} • ${m.type}</div>
        </div>
        <span class="badge b-info">Analyze Live</span>
      </div>`).join("");
  }

  dd.innerHTML = html;
  dd.classList.remove("hidden");

  dd.querySelectorAll(".gd-local").forEach((row) => {
    row.onclick = async () => {
      const targetProfile = row.dataset.profile;
      const targetSym = row.dataset.symbol;
      dd.classList.add("hidden");
      $("symbolSearch").value = "";
      state.search = "";
      state.onDemandTicket = null;
      state.directoryInspect = null;
      if (targetProfile !== state.profile) {
        state.profile = targetProfile;
        $("profileSelect").value = targetProfile;
        $("capitalInput").value = PROFILE_DEFAULTS[targetProfile]?.budget || 10000;
        state.chartCache = {};
        await loadExecutions();
        await loadBrief();
      }
      const match = getAllTickets().find((t) => t.symbol === targetSym && (state.horizonMode === "all" || t.horizon === state.horizonMode))
        || getAllTickets().find((t) => t.symbol === targetSym);
      if (match) {
        state.filter = "all";
        document.querySelectorAll("#queueFilters .pill").forEach((p) => p.classList.toggle("active", p.dataset.filter === "all"));
        state.selectedKey = ticketKey(match);
        renderQueue();
        renderWorkbench();
        $("workbenchPane")?.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    };
  });

  const runLiveAnalyze = async (sym, label) => {
    dd.classList.add("hidden");
    state.directoryInspect = null;
    showToast(`Analyzing ${label} live from exchange data...`);
    try {
      const cap = Math.max(100, Number($("capitalInput").value) || 10000);
      const hor = state.horizonMode === "intraday" ? "intraday" : "longterm";
      const r = await fetch(`api/analyze?symbol=${encodeURIComponent(sym)}&horizon=${hor}&capital=${cap}`);
      const d = await r.json();
      if (!r.ok || !d.ticket) { showToast(d.error || `Could not analyze ${sym}`); return; }
      state.customMeta[sym] = d.meta;
      state.onDemandTicket = d.ticket;
      state.selectedKey = ticketKey(d.ticket);
      if (d.chart) state.chartCache[`${d.ticket.horizon}|${sym}`] = d.chart;
      renderWorkbench();
      $("workbenchPane")?.scrollIntoView({ behavior: "smooth", block: "start" });
      showToast(`Loaded verified live plan for ${d.meta.name}!`);
    } catch {
      showToast(`Failed loading live data for ${sym}.`);
    }
  };

  dd.querySelectorAll(".gd-dir").forEach((row) => {
    row.onclick = async () => {
      const sym = row.dataset.symbol;
      const name = row.dataset.name || sym;
      const market = row.dataset.market || "Global Market";
      const cik = row.dataset.cik || "";
      if (!state.isStaticCloud) {
        await runLiveAnalyze(sym, name);
        return;
      }
      dd.classList.add("hidden");
      let secFilings = [];
      let secMessage = "";
      if (cik) {
        showToast(`Fetching live official SEC.gov filings for ${name}...`);
        try {
          const sr = await fetch(`https://data.sec.gov/submissions/CIK${cik}.json`);
          if (sr.ok) {
            const sd = await sr.json();
            const rec = sd?.filings?.recent || {};
            const cikInt = String(parseInt(cik, 10));
            for (let i = 0; i < (rec.form || []).length && secFilings.length < 12; i++) {
              const fm = rec.form[i];
              if (!["4", "10-K", "10-Q", "8-K", "6-K", "20-F", "SC 13D", "SC 13G"].includes(fm)) continue;
              const acc = rec.accessionNumber[i];
              const accClean = acc.replaceAll("-", "");
              secFilings.push({
                form: fm,
                description: fm === "4" ? "Executive Insider Buy / Sell Filing" : (rec.primaryDocDescription?.[i] || fm),
                filingDate: rec.filingDate[i],
                url: `https://www.sec.gov/Archives/edgar/data/${cikInt}/${accClean}/${acc}-index.htm`,
              });
            }
          }
        } catch {
          secMessage = "Could not connect directly to SEC.gov right now.";
        }
      }
      state.directoryInspect = { symbol: sym, name, market, cik, secFilings, secMessage };
      renderWorkbench();
      $("workbenchPane")?.scrollIntoView({ behavior: "smooth", block: "start" });
    };
  });

  dd.querySelectorAll(".gd-live").forEach((row) => {
    row.onclick = () => runLiveAnalyze(row.dataset.symbol, row.dataset.name || row.dataset.symbol);
  });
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
    } catch { /* ignore */ }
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
    { price: ticket.stop_loss, color: "#f43f5e", label: "Safety", dash: [] },
    { price: entryPrice, color: "#38bdf8", label: "Enter", dash: [5, 3] },
    { price: ticket.target_1, color: "#10b981", label: "Lock", dash: [4, 3] },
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

  const zoneX = pad.l + plotW * 0.62;
  const zoneW = cssW - pad.r - zoneX;
  const yEntry = yOf(entryPrice);
  const yStop = yOf(ticket.stop_loss);
  const yT2 = yOf(ticket.target_2);
  ctx.fillStyle = "rgba(244,63,94,0.11)";
  ctx.fillRect(zoneX, Math.min(yEntry, yStop), zoneW, Math.abs(yStop - yEntry));
  ctx.fillStyle = "rgba(16,185,129,0.11)";
  ctx.fillRect(zoneX, Math.min(yEntry, yT2), zoneW, Math.abs(yT2 - yEntry));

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
      <div class="kpi-card"><div class="kpi-label">Companies Moving Up (Recent)</div><div class="kpi-value">${r.breadth_above_50dma}%</div></div>
      <div class="kpi-card"><div class="kpi-label">Companies Moving Up (Long-Term)</div><div class="kpi-value">${r.breadth_above_200dma}%</div></div>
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

  drawIndustryFlowChart($("rrgCanvas"), sectors);
}

function drawIndustryFlowChart(canvas, sectors) {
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
    $("radarTableWrap").innerHTML = `<div class="empty-state">No upcoming setups right now in this region.</div>`;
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
      <thead><tr><th>Company</th><th>Style</th><th>What's Happening</th><th class="num">Current Price</th><th class="num">Buy Above Price</th><th class="num">How Close</th><th></th></tr></thead>
      <tbody>
        ${opps.map((o) => `
          <tr>
            <td><strong>${companyName(o.symbol)}</strong><div class="muted">${cleanTicker(o.symbol)} • ${o.sector}</div></td>
            <td><span class="badge b-muted">${o.horizon === "intraday" ? "Same-Day" : "Long-Term"}</span></td>
            <td><span class="badge b-info">${setupHuman[o.setup_type] || "Developing Setup"}</span></td>
            <td class="num">${fmtMoney(o.current_price, 2, o.symbol)}</td>
            <td class="num pos">${fmtMoney(o.trigger_level, 2, o.symbol)}</td>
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
        state.onDemandTicket = null;
        state.directoryInspect = null;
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
        <thead><tr><th>Company</th><th class="num">Amount</th><th class="num">Entry / Safety Exit</th><th class="num">Profit Goals</th><th>Result</th><th></th></tr></thead>
        <tbody>
          ${execs.map((e) => `
            <tr>
              <td><strong>${companyName(e.symbol)}</strong><div class="muted">${(e.created_at || "").slice(0, 10)}</div></td>
              <td class="num">${e.quantity}</td>
              <td class="num">${fmtMoney(e.entry_price, 2, e.symbol)}<div class="neg">${fmtMoney(e.stop_loss, 2, e.symbol)}</div></td>
              <td class="num pos">${fmtMoney(e.target_1, 2, e.symbol)} / ${fmtMoney(e.target_2, 2, e.symbol)}</td>
              <td>${e.status === "OPEN"
                ? `<span class="badge b-watch">OPEN</span>`
                : `<span class="badge ${e.realized_pnl >= 0 ? "b-long" : "b-short"}">${e.realized_pnl >= 0 ? "+" : ""}${fmtMoney(e.realized_pnl, 0, e.symbol)}</span>`}
              </td>
              <td>${e.status === "OPEN" ? `<button class="btn btn-secondary btn-sm close-exec-btn" data-id="${e.id}" data-sym="${e.symbol}" data-px="${e.entry_price}">Record Exit</button>` : ""}</td>
            </tr>`).join("")}
        </tbody>
      </table>`;

    $("executionsWrap").querySelectorAll(".close-exec-btn").forEach((btn) => {
      btn.onclick = () => {
        state.closingExecId = Number(btn.dataset.id);
        $("closeModalTitle").textContent = `Enter the price where you closed ${companyName(btn.dataset.sym)} (Entered at ${fmtMoney(btn.dataset.px, 2, btn.dataset.sym)})`;
        $("closeExitPrice").value = btn.dataset.px;
        $("closeNotes").value = "";
        $("closeModal").classList.remove("hidden");
      };
    });
  }

  const l = state.brief?.learning;
  if (!l) return;
  const plainLessons = buildPlainLearningLessons(l);
  $("learningAuditWrap").innerHTML = `
    <div class="kpi-row" style="grid-template-columns:repeat(3,1fr)">
      <div class="kpi-card"><div class="kpi-label">Past Calls Checked</div><div class="kpi-value">${l.cumulative_signals_evaluated}</div><div class="kpi-sub">Checked today: ${l.graded_signals_count}</div></div>
      <div class="kpi-card"><div class="kpi-label">Safety Exit Tuning</div><div class="kpi-value" style="font-size:15px;margin-top:6px;color:var(--cyan)">Auto-Tuned</div><div class="kpi-sub">Adapts to each stock's price swings</div></div>
      <div class="kpi-card"><div class="kpi-label">Market Safety Mode</div><div class="kpi-value ${l.drift_warning ? "neg" : "pos"}" style="font-size:15px;margin-top:6px">${l.drift_warning ? "Extra Careful" : "Normal"}</div><div class="kpi-sub">Automatically adjusts trade sizes</div></div>
    </div>
    <h4 style="font-size:13px;margin-top:8px">What the Bot Learned Recently</h4>
    <ul class="bullet-list">${plainLessons.map((x) => `<li>${x}</li>`).join("")}</ul>`;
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
    const cap = Math.max(1000, Number($("capitalInput").value) || 100000);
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
    if (!bt) { showToast("Past track record unavailable for this region."); return; }

    const netProfit = bt.final_capital - bt.initial_capital;
    $("backtestKpis").innerHTML = `
      <div class="kpi-card"><div class="kpi-label">Net Profit After All Fees</div><div class="kpi-value ${netProfit >= 0 ? "pos" : "neg"}">${netProfit >= 0 ? "+" : ""}${fmtMoney(netProfit, 0)} (${bt.total_return_pct >= 0 ? "+" : ""}${bt.total_return_pct}%)</div><div class="kpi-sub">Overall market did ${bt.benchmark_return_pct >= 0 ? "+" : ""}${bt.benchmark_return_pct}% over same dates</div></div>
      <div class="kpi-card"><div class="kpi-label">Starting → Ending Money</div><div class="kpi-value">${fmtMoney(bt.final_capital, 0)}</div><div class="kpi-sub">Started with ${fmtMoney(bt.initial_capital, 0)} across ${bt.total_trades} trades</div></div>
      <div class="kpi-card"><div class="kpi-label">Worst Temporary Dip</div><div class="kpi-value neg">${bt.max_drawdown_pct}%</div><div class="kpi-sub">Safety exits kept losses controlled</div></div>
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
  if (tabName === "insider") renderInsiderTab();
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
    res = await fetch(`data/latest_${encodeURIComponent(state.profile)}.json`, { cache: "no-store" });
  }
  if (!res || !res.ok) {
    state.brief = null;
    $("ticketQueue").innerHTML = `<div class="empty-state">No snapshot yet for ${state.profile}. Click <strong>Refresh Data</strong> to scan live.</div>`;
    return;
  }
  state.brief = await res.json();
  state.selectedKey = null;

  if (state.isStaticCloud) {
    try {
      const cRes = await fetch(`data/charts_${encodeURIComponent(state.profile)}.json`, { cache: "no-store" });
      if (cRes.ok) state.bundledCharts = await cRes.json();
    } catch { /* fallback */ }
  }

  renderAll();
}

function renderAll() {
  renderTopAndKpis();
  renderQueue();
  renderWorkbench();
  renderInsiderTab();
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
    const rStatic = await fetch("data/profiles.json", { cache: "no-store" });
    data = await rStatic.json();
    state.isStaticCloud = true;
  }

  // Load cross-country search index, 13,000+ worldwide public directory, and verified insider feed in parallel
  await Promise.all([
    fetch("data/global_index.json", { cache: "no-store" }).then((r) => (r.ok ? r.json() : [])).then((d) => { state.globalIndex = d; }).catch(() => {}),
    fetch("data/world_directory.json", { cache: "no-store" }).then((r) => (r.ok ? r.json() : [])).then((d) => { state.worldDirectory = d; }).catch(() => {}),
    fetch("data/insider_feed.json", { cache: "no-store" }).then((r) => (r.ok ? r.json() : null)).then((d) => { if (d) state.insiderFeed = d; }).catch(() => {}),
  ]);

  state.profiles = data.profiles || [];
  (data.details || []).forEach((d) => (state.profileDetails[d.key] = d));
  state.profile = data.default_profile || state.profiles[0];

  const sel = $("profileSelect");
  sel.innerHTML = (data.details || [])
    .map((d) => `<option value="${d.key}">${PROFILE_DEFAULTS[d.key]?.label || d.name}</option>`)
    .join("");
  sel.value = state.profile;
  $("capitalInput").value = PROFILE_DEFAULTS[state.profile]?.budget || 100000;

  if (state.isStaticCloud) {
    $("refreshBtn").classList.add("hidden");
  }

  sel.onchange = async () => {
    state.profile = sel.value;
    state.onDemandTicket = null;
    state.directoryInspect = null;
    state.chartCache = {};
    $("backtestKpis").innerHTML = "";
    $("capitalInput").value = PROFILE_DEFAULTS[state.profile]?.budget || 10000;
    await loadExecutions();
    await loadBrief();
  };

  const onInputChange = () => { renderTopAndKpis(); renderQueue(); renderWorkbench(); };
  $("capitalInput").oninput = onInputChange;
  $("riskPctInput").onchange = onInputChange;
  $("horizonToggle").onchange = (e) => {
    state.horizonMode = e.target.value;
    state.onDemandTicket = null;
    state.directoryInspect = null;
    state.selectedKey = null;
    onInputChange();
  };

  $("symbolSearch").oninput = (e) => {
    state.search = e.target.value;
    renderQueue();
    clearTimeout(_searchTimer);
    _searchTimer = setTimeout(() => updateGlobalSearchDropdown(e.target.value), 180);
  };

  document.addEventListener("click", (e) => {
    if (!e.target.closest(".global-search-wrap")) {
      $("globalSearchDropdown")?.classList.add("hidden");
    }
  });

  document.querySelectorAll("#queueFilters .pill").forEach((p) => {
    p.onclick = () => {
      document.querySelectorAll("#queueFilters .pill").forEach((x) => x.classList.remove("active"));
      p.classList.add("active");
      state.filter = p.dataset.filter;
      state.onDemandTicket = null;
      state.directoryInspect = null;
      renderQueue();
      renderWorkbench();
    };
  });

  document.querySelectorAll(".tab").forEach((t) => {
    t.onclick = () => switchTab(t.dataset.tab);
  });

  $("insiderSearch")?.addEventListener("input", (e) => {
    state.insiderSearch = e.target.value;
    renderInsiderTab();
  });
  document.querySelectorAll("#insiderFilters .pill").forEach((p) => {
    p.onclick = () => {
      document.querySelectorAll("#insiderFilters .pill").forEach((x) => x.classList.remove("active"));
      p.classList.add("active");
      state.insiderFilter = p.dataset.ifilter;
      renderInsiderTab();
    };
  });

  $("refreshBtn").onclick = async () => {
    const btn = $("refreshBtn");
    btn.disabled = true;
    btn.textContent = "Updating...";
    try {
      const cap = Math.max(1000, Number($("capitalInput").value) || 100000);
      const r = await fetch("api/refresh", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ profile: state.profile, capital: cap, enable_news: true }),
      });
      if (r.ok) {
        state.brief = await r.json();
        state.chartCache = {};
        showToast("Updated with fresh market prices!");
        renderAll();
      }
    } finally {
      btn.disabled = false;
      btn.innerHTML = `<span class="btn-dot"></span> Refresh Data`;
    }
  };

  $("learnNowBtn").onclick = async () => {
    if (state.isStaticCloud) {
      showToast("Daily learning runs automatically every weekday morning on GitHub Pages!");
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
