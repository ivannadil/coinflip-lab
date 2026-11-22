"""Local cache with provenance. One gzip CSV per series plus a manifest entry."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

import pandas as pd

from .. import config
from . import sources

MANIFEST = config.CACHE / "manifest.json"

# Universe for the first research programme: liquid US-listed ETFs only.
# ETFs sidestep most single-stock survivorship problems, but a list chosen today is
# still a list of survivors: note inception dates and do not read anything into
# the choice of funds. Inception years are for orientation, the data decides.
UNIVERSE = [
    "SPY", "QQQ", "IWM", "DIA",          # US equity index
    "TLT", "IEF", "SHY",                  # Treasuries
    "GLD", "HYG", "LQD", "EFA", "EEM",   # gold, credit, international
    "XLK", "XLF", "XLE", "XLV", "XLU", "XLP", "XLY", "XLI", "XLB",  # sectors
]
INDEX_SERIES = ["^IRX"]  # 13-week T-bill yield (risk-free proxy)


def _read_manifest() -> dict:
    if MANIFEST.exists():
        return json.loads(MANIFEST.read_text())
    return {}


def _write(name: str, df: pd.DataFrame, source: str) -> dict:
    config.ensure_dirs()
    (config.CACHE / "daily").mkdir(parents=True, exist_ok=True)
    path = config.CACHE / "daily" / f"{name.replace('^', '_')}.csv.gz"
    df.to_csv(path, compression="gzip", float_format="%.6f")
    entry = {
        "source": source,
        "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": int(len(df)),
        "first": str(df.index[0].date()),
        "last": str(df.index[-1].date()),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "path": str(path.relative_to(config.ROOT)),
    }
    manifest = _read_manifest()
    manifest[name] = entry
    MANIFEST.write_text(json.dumps(manifest, indent=1, sort_keys=True))
    return entry


def refresh(symbols: list[str] | None = None, verbose: bool = True) -> dict:
    """Re-download everything (full history each time: Yahoo re-states adjusted prices)."""
    done = {}
    for sym in (symbols or UNIVERSE + INDEX_SERIES):
        df = sources.yahoo_daily(sym)
        done[sym] = _write(sym, df, "yahoo/yfinance")
        if verbose:
            print(f"  {sym:6s} {done[sym]['first']} .. {done[sym]['last']}  rows={done[sym]['rows']}")
    if symbols is None:
        vix = sources.cboe_vix()
        done["VIX"] = _write("VIX", vix, "cboe")
        if verbose:
            print(f"  VIX    {done['VIX']['first']} .. {done['VIX']['last']}  rows={done['VIX']['rows']}")
        try:
            dtb3 = sources.fred_series("DTB3").to_frame("close")
            done["DTB3"] = _write("DTB3", dtb3, "fred")
        except Exception as exc:  # noqa: BLE001 - cross-check only (^IRX is the working series): it must
            if verbose:           # never be the reason a refresh, and with it a tick phase, fails
                print(f"  DTB3   skipped ({exc})")
    return done


def load(name: str) -> pd.DataFrame:
    path = config.CACHE / "daily" / f"{name.replace('^', '_')}.csv.gz"
    if not path.exists():
        raise sources.DataError(f"{name} is not cached; run `qlab data refresh`")
    df = pd.read_csv(path, index_col=0, parse_dates=True)
    df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
    return df


def manifest() -> dict:
    return _read_manifest()


def dataset_fingerprint(names: list[str]) -> str:
    """Short hash of the cached files a result was computed from."""
    m = _read_manifest()
    blob = "|".join(f"{n}:{m.get(n, {}).get('sha256', 'missing')}" for n in sorted(names))
    return hashlib.sha256(blob.encode()).hexdigest()[:12]
