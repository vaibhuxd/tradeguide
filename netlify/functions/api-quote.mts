/**
 * Live Quote Netlify Function (`/api/quote`).
 * Supports `?symbol=HCLTECH.NS` or batch `?symbols=HCLTECH.NS,HDFCBANK.NS`.
 */

const HEADERS = {
  "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
  Accept: "application/json",
};

async function fetchLatestPrice(symbol: string): Promise<number | null> {
  if (!/^[A-Za-z0-9.^=\-&]+$/.test(symbol)) return null;
  const url = `https://query1.finance.yahoo.com/v8/finance/chart/${encodeURIComponent(symbol)}?range=5d&interval=15m&includePrePost=false`;
  const resp = await fetch(url, { headers: HEADERS });
  if (!resp.ok) return null;
  const data = await resp.json();
  const res = data?.chart?.result?.[0];
  const metaPrice = res?.meta?.regularMarketPrice;
  if (typeof metaPrice === "number" && Number.isFinite(metaPrice) && metaPrice > 0) {
    return Math.round(metaPrice * 100) / 100;
  }
  const closes: Array<number | null> = res?.indicators?.quote?.[0]?.close || [];
  for (let i = closes.length - 1; i >= 0; i--) {
    const v = closes[i];
    if (typeof v === "number" && Number.isFinite(v) && v > 0) {
      return Math.round(v * 100) / 100;
    }
  }
  return null;
}

export default async (req: Request) => {
  const url = new URL(req.url);
  const single = (url.searchParams.get("symbol") || "").trim();
  const batchRaw = (url.searchParams.get("symbols") || "").trim();

  if (batchRaw) {
    const syms = batchRaw.split(",").map((s) => s.trim()).filter(Boolean).slice(0, 15);
    const entries = await Promise.all(
      syms.map(async (s) => {
        const px = await fetchLatestPrice(s).catch(() => null);
        return px !== null ? [s, { symbol: s, price: px }] : null;
      }),
    );
    const quotes = Object.fromEntries(entries.filter((e): e is [string, { symbol: string; price: number }] => e !== null));
    return Response.json({ quotes }, { headers: { "cache-control": "public, max-age=30" } });
  }

  if (!single) {
    return Response.json({ error: "Missing symbol parameter" }, { status: 400 });
  }
  const price = await fetchLatestPrice(single).catch(() => null);
  if (price === null) {
    return Response.json({ error: `Could not fetch quote for ${single}` }, { status: 404 });
  }
  return Response.json({ symbol: single, price }, { headers: { "cache-control": "public, max-age=30" } });
};

export const config = {
  path: "/api/quote",
};
