/**
 * Live OHLCV candlestick + VWAP / SMA overlay Netlify Function (`/api/chart`).
 * Pulls live/recent bars from Yahoo Finance v8 Chart API on demand.
 */

interface Candle {
  t: string;
  o: number;
  h: number;
  l: number;
  c: number;
  v: number;
}

const HEADERS = {
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
  Accept: "application/json",
};

function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

function rollingSma(values: number[], window: number): Array<number | null> {
  const out: Array<number | null> = [];
  let sum = 0;
  for (let i = 0; i < values.length; i++) {
    sum += values[i];
    if (i >= window) sum -= values[i - window];
    const count = Math.min(i + 1, window);
    out.push(count >= Math.max(1, Math.floor(window / 2)) ? round2(sum / count) : null);
  }
  return out;
}

function sessionVwapBands(timestamps: number[], highs: number[], lows: number[], closes: number[], volumes: number[]) {
  const vwap: number[] = [];
  const upper: number[] = [];
  const lower: number[] = [];
  let curDay = "";
  let cumPV = 0;
  let cumV = 0;
  let cumSq = 0;

  for (let i = 0; i < timestamps.length; i++) {
    const dt = new Date(timestamps[i] * 1000);
    const dayKey = dt.toISOString().slice(0, 10);
    if (dayKey !== curDay) {
      curDay = dayKey;
      cumPV = 0;
      cumV = 0;
      cumSq = 0;
    }
    const typ = (highs[i] + lows[i] + closes[i]) / 3;
    const vol = Math.max(0, volumes[i] || 0);
    cumPV += typ * vol;
    cumV += vol;
    const v = cumV > 0 ? cumPV / cumV : typ;
    cumSq += (typ - v) * (typ - v) * vol;
    const variance = cumV > 0 ? Math.max(0, cumSq / cumV) : 0;
    const fallbackStd = Math.max((highs[i] - lows[i]) * 0.5, closes[i] * 0.0015);
    const std = Math.max(Math.sqrt(variance), fallbackStd);
    vwap.push(round2(v));
    upper.push(round2(v + std));
    lower.push(round2(v - std));
  }
  return { vwap, vwap_upper: upper, vwap_lower: lower };
}

function formatTs(tsSec: number, intraday: boolean): string {
  const d = new Date(tsSec * 1000);
  const iso = d.toISOString();
  return intraday ? `${iso.slice(5, 10)} ${iso.slice(11, 16)}` : iso.slice(0, 10);
}

export default async (req: Request) => {
  const url = new URL(req.url);
  const symbol = (url.searchParams.get("symbol") || "").trim();
  const horizon = url.searchParams.get("horizon") || "longterm";
  if (!symbol || !/^[A-Za-z0-9.^=\-&]+$/.test(symbol)) {
    return Response.json({ error: "Invalid symbol" }, { status: 400 });
  }

  const isIntraday = horizon === "intraday";
  const range = isIntraday ? "5d" : "2y";
  const interval = isIntraday ? "15m" : "1d";
  const yahooUrl = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?range=${range}&interval=${interval}&includePrePost=false`;

  try {
    const resp = await fetch(yahooUrl, { headers: HEADERS });
    if (!resp.ok) {
      return Response.json({ error: `Upstream HTTP ${resp.status}` }, { status: 502 });
    }
    const payload = await resp.json();
    const res = payload?.chart?.result?.[0];
    const tsRaw: number[] = res?.timestamp || [];
    const q = res?.indicators?.quote?.[0];
    if (!tsRaw.length || !q) {
      return Response.json({ symbol, horizon, candles: [], overlays: {} });
    }

    const adjRaw: number[] | undefined = !isIntraday ? res?.indicators?.adjclose?.[0]?.adjclose : undefined;
    const ts: number[] = [];
    const opens: number[] = [];
    const highs: number[] = [];
    const lows: number[] = [];
    const closes: number[] = [];
    const volumes: number[] = [];

    for (let i = 0; i < tsRaw.length; i++) {
      const o = q.open?.[i];
      const h = q.high?.[i];
      const l = q.low?.[i];
      const c = q.close?.[i];
      if (o == null || h == null || l == null || c == null) continue;
      let ratio = 1;
      if (adjRaw && adjRaw[i] != null && c > 0) {
        const r = adjRaw[i] / c;
        if (Number.isFinite(r) && r > 0) ratio = r;
      }
      ts.push(tsRaw[i]);
      opens.push(o * ratio);
      highs.push(h * ratio);
      lows.push(l * ratio);
      closes.push(c * ratio);
      volumes.push(q.volume?.[i] ?? 0);
    }

    const sliceLen = isIntraday ? 90 : 130;
    const start = Math.max(0, ts.length - sliceLen);

    let overlays: Record<string, Array<number | null>>;
    if (isIntraday) {
      const vwapAll = sessionVwapBands(ts, highs, lows, closes, volumes);
      overlays = {
        vwap: vwapAll.vwap.slice(start),
        vwap_upper: vwapAll.vwap_upper.slice(start),
        vwap_lower: vwapAll.vwap_lower.slice(start),
      };
    } else {
      overlays = {
        sma20: rollingSma(closes, 20).slice(start),
        sma50: rollingSma(closes, 50).slice(start),
        sma200: rollingSma(closes, 200).slice(start),
      };
    }

    const candles: Candle[] = [];
    for (let i = start; i < ts.length; i++) {
      candles.push({
        t: formatTs(ts[i], isIntraday),
        o: round2(opens[i]),
        h: round2(highs[i]),
        l: round2(lows[i]),
        c: round2(closes[i]),
        v: Math.round(volumes[i]),
      });
    }

    return Response.json(
      { symbol, horizon, candles, overlays },
      { headers: { "cache-control": "public, max-age=60" } },
    );
  } catch (err) {
    return Response.json({ error: String(err) }, { status: 500 });
  }
};

export const config = {
  path: "/api/chart",
};
