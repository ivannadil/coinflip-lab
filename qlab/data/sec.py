"""SEC EDGAR filings for the news filter R001 (research/bank/bank.yaml). Data only: public filings, no account, no key.

On the owner's choice (2026-11-30, "Use the SEC filings"): 8-K current reports. An 8-K's items say what happened
(2.02 results of operations, 4.02 non-reliance on earlier financial statements, 5.02 departures and appointments of
officers and directors) and its acceptance time says when the market could first read it.

Where it comes from (both answer a generic program name; checked 2026-11-30)
- https://data.sec.gov/submissions/CIK##########.json: a company's names, today's tickers and its filings (the
  latest thousand or the last year), plus the older pages that file lists (CIK##########-submissions-001.json and on).
  `acceptanceDateTime` is UTC: Apple's results 8-Ks show 20:30Z in summer and 21:30Z in winter, its 16:30 New York
  release time (checked 2026-11-30 on six of them).
- https://efts.sec.gov/LATEST/search-index?keysTyped=...: the entity search behind EDGAR's search box (CIK, name,
  today's tickers; companies that no longer file are listed too), to find a ticker's or a name's CIK.
www.sec.gov (the ticker file, the company browser, filing index pages) refused the generic name with HTTP 403 on
2026-11-30, so nothing here uses it.

How it is asked: a generic User-Agent that names the program, never a person or an email; at most five requests a
second (the SEC asks for at most ten); only the hosts and paths above, over https; redirects are never followed; an
HTTP 403 stops the run (it is never retried with other identification).

Cache: data/cache/sec/, the bytes as served (decompressed by the HTTP client), gzipped, one manifest line each
(manifest.jsonl: url, bytes, sha256, time).
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
import time
from datetime import datetime, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit

import pandas as pd

from .. import config

USER_AGENT = "CoinFlipLab paper-research script (non-commercial)"
SEC_DIR = config.CACHE / "sec"
MANIFEST = SEC_DIR / "manifest.jsonl"
MAX_PER_SECOND = 5
SINCE = "2015-10-01"            # older pages that end before this day are not fetched (2016-01-04 is the data's start)

_ALLOWED = {
    "data.sec.gov": [re.compile(r"/submissions/CIK\d{10}(-submissions-\d{3})?\.json")],
    "efts.sec.gov": [re.compile(r"/LATEST/search-index")],
}


class SecDataError(RuntimeError):
    pass


def check_url(url: str) -> str:
    """The URL if it is one this module may ask for; otherwise SecDataError."""
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.username or parts.password or parts.port or parts.fragment:
        raise SecDataError(f"refusing a request outside the SEC's https hosts: {url[:120]}")
    patterns = _ALLOWED.get(parts.hostname or "")
    if not patterns or not any(p.fullmatch(parts.path) for p in patterns):
        raise SecDataError(f"refusing a request outside the SEC paths this module needs: {url[:120]}")
    if parts.path == "/LATEST/search-index":
        params = parse_qsl(parts.query, keep_blank_values=True)
        if len(params) != 1 or params[0][0] != "keysTyped" or not 0 < len(params[0][1]) <= 80:
            raise SecDataError("refusing an entity search other than one keysTyped of at most 80 characters")
    elif parts.query:
        raise SecDataError(f"refusing a query string on {parts.path}")
    return url


class _Throttle:
    def __init__(self, per_second: float):
        self.gap, self.last = 1.0 / per_second, 0.0

    def wait(self) -> None:
        pause = self.last + self.gap - time.monotonic()
        if pause > 0:
            time.sleep(pause)
        self.last = time.monotonic()


_throttle = _Throttle(MAX_PER_SECOND)
_session = None


def get(url: str) -> bytes | None:
    """One GET: the body, or None for HTTP 404. Retries network errors, 429 and 5xx with growing pauses."""
    import requests
    global _session
    check_url(url)
    if _session is None:
        _session = requests.Session()
        _session.headers.update({"User-Agent": USER_AGENT, "Accept-Encoding": "gzip, deflate"})
    for attempt in range(6):
        _throttle.wait()
        try:
            resp = _session.get(url, timeout=40, allow_redirects=False)
        except requests.RequestException as exc:
            if attempt == 5:
                raise SecDataError(f"network error talking to the SEC: {type(exc).__name__}") from None
            time.sleep(2 + 3 * attempt)
            continue
        if resp.status_code == 200:
            return resp.content
        if resp.status_code == 404:
            return None
        if resp.status_code == 403:
            raise SecDataError("the SEC refused the request (HTTP 403); stopping: it is not retried with other "
                               "identification")
        if 300 <= resp.status_code < 400:
            raise SecDataError(f"the SEC answered with a redirect (HTTP {resp.status_code}); it is not followed")
        if resp.status_code in (429, 500, 502, 503, 504) and attempt < 5:
            time.sleep(10 + 10 * attempt)
            continue
        raise SecDataError(f"the SEC answered HTTP {resp.status_code} for {urlsplit(url).path}")
    raise SecDataError("the SEC kept refusing the request")


def _cache_path(url: str):
    parts = urlsplit(url)
    if parts.hostname == "data.sec.gov":
        return SEC_DIR / "submissions" / (parts.path.rsplit("/", 1)[1] + ".gz")
    return SEC_DIR / "search" / (hashlib.sha1(parts.query.encode()).hexdigest()[:16] + ".json.gz")


def cached(url: str, refresh: bool = False) -> bytes | None:
    """The body from the cache, fetched once if missing. A 404 is remembered as an empty file."""
    path = _cache_path(check_url(url))
    if path.exists() and not refresh:
        body = gzip.decompress(path.read_bytes())
        return body or None
    body = get(url)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(body or b""))
    tmp.replace(path)
    with MANIFEST.open("a") as f:
        f.write(json.dumps({"url": url, "bytes": len(body or b""), "status": 200 if body is not None else 404,
                            "sha256": hashlib.sha256(body or b"").hexdigest(),
                            "fetched": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
    return body


def entity_search(text: str) -> list[dict]:
    """EDGAR's entity search: [{cik, name, tickers}] in the order it ranks them (tickers today's, often empty for a
    company that stopped filing)."""
    body = cached(f"https://efts.sec.gov/LATEST/search-index?{urlencode({'keysTyped': text})}")
    if not body:
        return []
    out = []
    for hit in json.loads(body).get("hits", {}).get("hits", []):
        src = hit.get("_source") or {}
        tickers = [t.strip().upper() for t in str(src.get("tickers") or "").split(",") if t.strip()]
        out.append({"cik": int(hit["_id"]), "name": src.get("entity"), "tickers": tickers})
    return out


_COLUMNS = ["accessionNumber", "form", "items", "acceptanceDateTime", "filingDate", "reportDate"]


def submissions(cik: int, since: str = SINCE) -> tuple[dict, pd.DataFrame]:
    """A company's names and its filings: the main file and every older page whose filings reach `since`.
    Returns (meta, filings) with meta = {cik, name, former_names, tickers, pages, pages_skipped} and one row per
    filing (columns as the SEC names them)."""
    cik = int(cik)
    body = cached(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    if body is None:
        raise SecDataError(f"no submissions file for CIK {cik}")
    main = json.loads(body)
    frames = [pd.DataFrame({c: main["filings"]["recent"].get(c, []) for c in _COLUMNS})]
    pages, skipped = 1, 0
    for page in main["filings"].get("files", []):
        if str(page.get("filingTo", "9999")) < since:
            skipped += 1
            continue
        older = cached(f"https://data.sec.gov/submissions/{page['name']}")
        if older is None:
            raise SecDataError(f"CIK {cik}: an older page it lists is missing ({page['name']})")
        data = json.loads(older)
        frames.append(pd.DataFrame({c: data.get(c, []) for c in _COLUMNS}))
        pages += 1
    filings = pd.concat(frames, ignore_index=True).drop_duplicates("accessionNumber")
    meta = {"cik": cik, "name": main.get("name"), "former_names": main.get("formerNames") or [],
            "tickers": main.get("tickers") or [], "exchanges": main.get("exchanges") or [],
            "pages": pages, "pages_skipped": skipped}
    return meta, filings


def older_pages(cik: int) -> list[dict]:
    """The older pages the main file lists (name, filingCount, filingFrom, filingTo), without fetching them."""
    body = cached(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    return list(json.loads(body)["filings"].get("files", [])) if body else []


# ====================================================================================================== the CIK map
# How each stock key of the top 200 and of ranks 201 to 400 (data/reference/sp500/top200.csv, ranks201-400.csv) was
# matched to its company's CIK, 2026-11-30. Most keys: EDGAR's entity search on the key's ticker found exactly one
# company with that ticker today. Every match, from either route, was then checked against the SEC's own record of
# that CIK (`coverage`): its 10-K and 10-Q reports and its 8-Ks must run through every month the key is ranked, and
# its name or former names must be the company's (read by hand for every key whose spell ended, and for every row
# below). The rows below are the keys the ticker route got wrong or could not do:
# - the ticker is gone (bought out, merged, renamed): matched by name with the entity search, or by a CIK whose own
#   name history in the SEC's file names the company (`MANUAL`, note "name");
# - the ticker now belongs to another company (SE is Sea Ltd, BBT is Beacon Financial, PARA is Parabolic
#   Technologies, SATS is Strive, LB is LandBridge, STI is Solidion, APC is ARKO, ADT and SNDK are newer companies);
# - the company changed its SEC registrant inside the months tested (a new holding company or a merger in which
#   the other company's legal entity survived, such as Tyco's for Johnson Controls in 2016): two rows, switched on
#   the day the new registrant's filings start (its 8-K12B or the merger's closing 8-K).
# valid_from and valid_to are sessions (both included); None means the key's whole spell on that side.
MANUAL = {
    "AABA_20170618": [(1011006, None, None, "name: Yahoo! Inc., renamed Altaba Inc. in 2017")],
    "ABC_20230829": [(1140859, None, None, "name: AmerisourceBergen, renamed Cencora")],
    "ABMD_20221221": [(815094, None, None, "name: Abiomed")],
    "ADS_20200621": [(1101215, None, None, "name: Alliance Data Systems, renamed Bread Financial")],
    "ADT_20160501": [(1546640, None, None, "ticker taken by the newer ADT Inc.; the ADT Corporation (2012-2016)")],
    "AET_20181128": [(1122304, None, None, "name: Aetna Inc /PA/")],
    "AGN_20200511": [(1578845, None, None, "name: Allergan plc")],
    "ALXN_20210720": [(899866, None, None, "name: Alexion Pharmaceuticals")],
    "ANDV_20180930": [(50104, None, None, "name: Andeavor (Tesoro), now Andeavor LLC")],
    "ANSS_20250717": [(1013462, None, None, "name: ANSYS")],
    "ANTM_20220627": [(1156039, None, None, "name: Anthem, renamed Elevance Health")],
    "APA": [(6769, None, "2021-02-28", "Apache Corp until its holding company"),
            (1841666, "2021-03-01", None, "APA Corp, the holding company from 2021-03-01 (8-K12B)")],
    "APC_20190808": [(773910, None, None, "ticker taken by ARKO Petroleum; Anadarko Petroleum")],
    "ARG_20160522": [(804212, None, None, "name: Airgas")],
    "ARNC_20200405": [(4281, None, None, "name: Alcoa Inc., renamed Arconic Inc., then Howmet Aerospace")],
    "ATVI_20231017": [(718877, None, None, "name: Activision Blizzard")],
    "AVB_20260817": [(915912, None, None, "name: AvalonBay Communities")],
    "AVGO": [(1649338, None, "2018-04-04", "Broadcom Ltd (Singapore) until it moved to the US"),
             (1730168, "2018-04-05", None, "Broadcom Inc., the parent from 2018-04-05")],
    "BBBY_20170725": [(886158, None, None, "name: Bed Bath & Beyond Inc. (renamed 20230930-DK-Butterfly-1)")],
    "BBT_20191208": [(92230, None, None, "ticker taken by Beacon Financial; BB&T Corp, renamed Truist Financial")],
    "BCR_20171228": [(9892, None, None, "name: C. R. Bard")],
    "BG": [(1144519, None, "2023-10-31", "Bunge Ltd until its move to Switzerland"),
           (1996862, "2023-11-01", None, "Bunge Global SA from 2023-11-01 (8-K12G3)")],
    "BHGE_20191017": [(808362, None, "2017-07-04", "Baker Hughes Inc. until the GE oil and gas merger"),
                      (1701605, "2017-07-05", None, "Baker Hughes, a GE company, from 2017-07-05")],
    "BK_20260520": [(1390777, None, None, "name: The Bank of New York Mellon Corp (ticker now BNY)")],
    "BLK": [(1364742, None, "2024-09-30", "BlackRock until its holding company (now BlackRock Finance)"),
            (2012383, "2024-10-01", None, "BlackRock, Inc., the holding company from 2024-10-01 (8-K12B)")],
    "BLL_20220509": [(9389, None, None, "name: Ball Corp (ticker now BALL)")],
    "BXLT_20160602": [(1620546, None, None, "name: Baxalta")],
    "CAM_20160403": [(941548, None, None, "name: Cameron International")],
    "CA_20181105": [(356028, None, None, "name: CA, Inc. (formerly Computer Associates)")],
    "CBS_20191204": [(813828, None, None, "name: CBS Corp, renamed ViacomCBS, then Paramount Global")],
    "CCE_20160530": [(1491675, None, None, "name: Coca-Cola Enterprises, Inc. (the 2010 company)")],
    "CDAY_20240131": [(1725057, None, None, "name: Ceridian HCM, renamed Dayforce")],
    "CELG_20191120": [(816284, None, None, "name: Celgene")],
    "CERN_20220607": [(804753, None, None, "name: Cerner")],
    "CHK_20180318": [(895126, None, None, "name: Chesapeake Energy, renamed Expand Energy")],
    "CI": [(701221, None, "2018-12-20", "Cigna Corp until the Express Scripts merger (now Cigna Holding Co)"),
           (1739940, "2018-12-21", None, "the new Cigna parent from 2018-12-21")],
    "CMA_20240623": [(28412, None, None, "name: Comerica")],
    "COG_20211003": [(858470, None, None, "name: Cabot Oil & Gas, renamed Coterra Energy")],
    "COL_20181126": [(1137411, None, None, "name: Rockwell Collins")],
    "CPGX_20160630": [(1629995, None, None, "name: Columbia Pipeline Group")],
    "CTLT_20241222": [(1596783, None, None, "name: Catalent")],
    "CTL_20200917": [(18926, None, None, "name: CenturyLink, renamed Lumen Technologies")],
    "CTRA_20260506": [(858470, None, None, "name: Coterra Energy")],
    "CTXS_20221002": [(877890, None, None, "name: Citrix Systems")],
    "CVC_20160620": [(1053112, None, None, "name: Cablevision Systems")],
    "CXO_20210120": [(1358071, None, None, "name: Concho Resources")],
    "DAY_20260208": [(1725057, None, None, "name: Dayforce")],
    "DD_20170831": [(30554, None, None, "ticker now DuPont de Nemours (DowDuPont's CIK); E. I. du Pont de Nemours (now EIDP)")],
    "DFS_20250518": [(1393612, None, None, "name: Discover Financial Services")],
    "DIS": [(1001039, None, "2019-03-19", "The Walt Disney Company until the 21st Century Fox deal (now TWDC Enterprises 18)"),
            (1744489, "2019-03-20", None, "the new Walt Disney Company parent from 2019-03-20")],
    "DISCA_20220410": [(1437107, None, None, "name: Discovery, renamed Warner Bros. Discovery")],
    "DISCK_20220410": [(1437107, None, None, "name: Discovery (series C), renamed Warner Bros. Discovery")],
    "DISH_20230619": [(1001082, None, None, "name: DISH Network Corp")],
    "DOW_20170831": [(29915, None, None, "ticker now Dow Inc. (2019); The Dow Chemical Company")],
    "DRE_20221002": [(783280, None, None, "name: Duke Realty Corp")],
    "DWDP_20190602": [(1666700, None, None, "name: DowDuPont, renamed DuPont de Nemours")],
    "EA_20260804": [(712515, None, None, "name: Electronic Arts")],
    "EMC_20160906": [(790070, None, None, "name: EMC Corp")],
    "ENDP_20170301": [(1593034, None, None, "name: Endo International plc")],
    "EQR_20260817": [(906107, None, None, "name: Equity Residential (renamed Vivmark Residential)")],
    "ESRX_20181220": [(1532063, None, None, "name: Express Scripts Holding")],
    "ETFC_20201006": [(1015780, None, None, "name: E*TRADE Financial")],
    "EVHC_20181010": [(1678531, None, None, "name: Envision Healthcare Corp (the AmSurg merger's company, listed "
                                            "from 2016-12-02; its CIK 1678531 began as New Amethyst Corp.)")],
    "FBHS_20221218": [(1519751, None, None, "name: Fortune Brands Home & Security, renamed Fortune Brands Innovations")],
    "FB_20220608": [(1326801, None, None, "name: Facebook, renamed Meta Platforms")],
    "FI_20251110": [(798354, None, None, "name: Fiserv (ticker now FISV)")],
    "FLT_20240324": [(1175454, None, None, "name: FleetCor Technologies, renamed Corpay")],
    "FL_20190808": [(850209, None, None, "name: Foot Locker")],
    "FOX": [(1308161, None, "2019-03-18", "Twenty-First Century Fox until Disney bought it"),
            (1754301, "2019-03-19", None, "Fox Corporation from 2019-03-19")],
    "FOXA": [(1308161, None, "2019-03-18", "Twenty-First Century Fox until Disney bought it"),
             (1754301, "2019-03-19", None, "Fox Corporation from 2019-03-19")],
    "FTR_20170319": [(20520, None, None, "name: Frontier Communications")],
    "GGP_20180827": [(1496048, None, None, "name: General Growth Properties (2010), renamed GGP Inc.")],
    "GPS_20220201": [(39911, None, None, "name: The Gap (ticker now GAP)")],
    "HAR_20170312": [(800459, None, None, "name: Harman International Industries")],
    "HBI_20211219": [(1359841, None, None, "name: Hanesbrands")],
    "HCP_20191104": [(765880, None, None, "name: HCP, renamed Healthpeak Properties")],
    "HES_20250722": [(4447, None, None, "name: Hess Corp")],
    "HFC_20210603": [(48039, None, None, "name: HollyFrontier")],
    "HOLX_20260408": [(859737, None, None, "name: Hologic")],
    "HOT_20160922": [(316206, None, None, "name: Starwood Hotels & Resorts Worldwide")],
    "HRS_20190531": [(202058, None, None, "name: Harris Corp, renamed L3Harris Technologies")],
    "INFO_20220301": [(1598014, None, None, "name: IHS Markit")],
    "IPG_20251127": [(51644, None, None, "name: The Interpublic Group of Companies")],
    "JCI": [(53669, None, "2016-09-02", "Johnson Controls Inc. until the Tyco merger"),
            (833444, "2016-09-03", None, "Johnson Controls International plc (Tyco's legal entity) from 2016-09-03")],
    "JNPR_20250708": [(1043604, None, None, "name: Juniper Networks")],
    "JWN_20200621": [(72333, None, None, "name: Nordstrom")],
    "KORS_20180918": [(1530721, None, None, "name: Michael Kors Holdings, renamed Capri Holdings")],
    "KSU_20211213": [(54480, None, None, "name: Kansas City Southern")],
    "KVUE": [(1944048, None, None, "name: Kenvue")],
    "K_20251210": [(55067, None, None, "name: Kellogg, renamed Kellanova")],
    "LB_20210802": [(701985, None, None, "ticker taken by LandBridge; L Brands, renamed Bath & Body Works")],
    "LLL_20190630": [(1039101, None, None, "name: L3 Technologies (L-3 Communications Corp; its holding company's "
                                          "reports were filed jointly under this CIK)")],
    "LLTC_20170312": [(791907, None, None, "name: Linear Technology")],
    "LVLT_20171012": [(794323, None, None, "name: Level 3 Communications (now Level 3 Parent)")],
    "MJN_20170614": [(1452575, None, None, "name: Mead Johnson Nutrition")],
    "MMC_20260113": [(62709, None, None, "name: Marsh & McLennan (ticker now MRSH)")],
    "MNK_20170725": [(1567892, None, None, "name: Mallinckrodt plc")],
    "MON_20180606": [(1110783, None, None, "name: Monsanto")],
    "MRO_20241125": [(101778, None, None, "name: Marathon Oil")],
    "MXIM_20210829": [(743316, None, None, "name: Maxim Integrated Products")],
    "MYL_20201116": [(1623613, None, None, "name: Mylan N.V. (now Mylan II B.V.)")],
    "NBL_20201011": [(72207, None, None, "name: Noble Energy")],
    "NFX_20190214": [(912750, None, None, "name: Newfield Exploration")],
    "NLOK_20221107": [(849399, None, None, "name: NortonLifeLock, renamed Gen Digital")],
    "NLSN_20221011": [(1492633, None, None, "name: Nielsen Holdings plc")],
    "PARA_20250807": [(813828, None, None, "ticker taken by Parabolic Technologies; Paramount Global")],
    "PEAK_20240303": [(765880, None, None, "name: Healthpeak Properties")],
    "PKI_20230515": [(31791, None, None, "name: PerkinElmer, renamed Revvity")],
    "PXD_20240507": [(1038357, None, None, "name: Pioneer Natural Resources")],
    "PX_20181030": [(884905, None, None, "name: Praxair, renamed Linde Inc.")],
    "QRVO_20241222": [(1604778, None, None, "name: Qorvo")],
    "RAI_20170724": [(1275283, None, None, "name: Reynolds American")],
    "RE_20230709": [(1095073, None, None, "name: Everest Re Group, renamed Everest Group")],
    "RHT_20190714": [(1087423, None, None, "name: Red Hat")],
    "RTN_20200405": [(1047122, None, None, "name: Raytheon Co")],
    "SATS_20260623": [(1415404, None, None, "ticker taken by Strive; EchoStar (ticker now ECHO)")],
    "SCG_20190101": [(754737, None, None, "name: SCANA")],
    "SEE_20231217": [(1012100, None, None, "name: Sealed Air")],
    "SE_20170226": [(1373835, None, None, "ticker taken by Sea Ltd; Spectra Energy Corp")],
    "SIVB_20230314": [(719739, None, None, "name: SVB Financial Group")],
    "SNDK_20160511": [(1000180, None, None, "ticker taken by the 2025 Sandisk; SanDisk Corp (to 2016)")],
    "SNI_20180306": [(1430602, None, None, "name: Scripps Networks Interactive")],
    "SPLS_20170912": [(791519, None, None, "name: Staples")],
    "SRCL_20181202": [(861878, None, None, "name: Stericycle")],
    "STI_20191208": [(750556, None, None, "ticker taken by Solidion Technology; SunTrust Banks")],
    "STJ_20170104": [(203077, None, None, "name: St. Jude Medical")],
    "SWN_20170403": [(7332, None, None, "name: Southwestern Energy")],
    "SYMC_20191104": [(849399, None, None, "name: Symantec, renamed NortonLifeLock, then Gen Digital")],
    "TIF_20210106": [(98246, None, None, "name: Tiffany & Co")],
    "TSS_20190922": [(721683, None, None, "name: Total System Services")],
    "TWC_20160517": [(1377013, None, None, "name: Time Warner Cable")],
    "TWTR_20221031": [(1418091, None, None, "name: Twitter")],
    "TWX_20180614": [(1105705, None, None, "name: Time Warner Inc. (now Warner Media, LLC)")],
    "UTX_20200402": [(101829, None, None, "name: United Technologies, renamed Raytheon Technologies, then RTX")],
    "VAR_20210419": [(203527, None, None, "name: Varian Medical Systems")],
    "VIAB_20191204": [(1339947, None, None, "name: Viacom Inc. (the 2006 company)")],
    "VIAC_20220216": [(813828, None, None, "name: ViacomCBS, renamed Paramount Global")],
    "WBA_20250827": [(1618921, None, None, "name: Walgreens Boots Alliance")],
    "WBD": [(1437107, None, None, "name: Warner Bros. Discovery (no ticker in the SEC's search on 2026-11-30)")],
    "WCG_20200127": [(1279363, None, None, "name: WellCare Health Plans")],
    "WFM_20170827": [(865436, None, None, "name: Whole Foods Market")],
    "WLTW_20220109": [(1140536, None, None, "name: Willis Towers Watson")],
    "WRK_20240707": [(1636023, None, "2018-11-04", "WestRock Co (2015) until the KapStone deal (now WRKCo Inc.)"),
                     (1732845, "2018-11-05", None, "WestRock Co, the new parent from 2018-11-05")],
    "XEC_20200302": [(1168054, None, None, "name: Cimarex Energy")],
    "XLNX_20220214": [(743988, None, None, "name: Xilinx")],
    "XL_20180911": [(875159, None, None, "name: XL Group")],
    "XOM": [(34088, None, "2026-06-30", "Exxon Mobil Corporation until its holding company"),
            (2115436, "2026-07-01", None, "ExxonMobil Holdings Corp from 2026-07-01 (8-K12B)")],
    "XRX_20210321": [(108772, None, "2019-07-31", "Xerox Corp until its holding company"),
                     (1770450, "2019-08-01", None, "Xerox Holdings Corp from 2019-08-01 (8-K12B)")],
}
# Keys with no SEC filings to read: banks that filed their reports with the FDIC under section 12(i), not with the SEC.
UNMAPPED = {
    "FRC_20230503": "First Republic Bank filed its reports with the FDIC, not the SEC (CIK 1132979 has no filings in "
                    "these years)",
    "SBNY_20230314": "Signature Bank filed its reports with the FDIC, not the SEC (the SEC's Signature Bank Corp, "
                     "CIK 1288784, is another entity with no filings in these years)",
}
# Coverage flags read by hand and accepted: the same company, filing late or over a short stretch.
ACCEPTED = {
    "BAX": "Baxter filed its 2019 reports late (its own review of foreign-exchange accounting)",
    "KHC": "Kraft Heinz filed its 2018 annual report late (an SEC inquiry and a write-down), 2019",
    "SMCI": "Super Micro filed its 2024 reports late (its auditor resigned)",
    "SYMC_20191104": "Symantec filed its 2018 annual report late (an audit committee investigation)",
    "GEN": "Gen Digital's only ranked stretch is seven weeks, with no 8-K in it",
}
PERIODIC = {"10-K", "10-Q", "10-K405", "10-KT", "10-QT", "20-F", "40-F"}


def ranked_keys(tables=None) -> pd.DataFrame:
    """Every (month, key) of the top 200 and of ranks 201 to 400."""
    from . import stocks
    tables = tables or [stocks.REF / "top200.csv", stocks.REF / "ranks201-400.csv"]
    return pd.concat([pd.read_csv(t) for t in tables], ignore_index=True)


def need_window(key: str, ranked: pd.DataFrame, spells: pd.DataFrame) -> tuple:
    """The stretch a key's filings matter: three weeks before its first ranked month (the longest filter window
    looks ten sessions back) to the end of its last ranked month or its spell, whichever is first."""
    rows = ranked[ranked["key"] == key]
    first = pd.Timestamp(rows["first_session"].min()) - pd.Timedelta(days=21)
    last = pd.Period(rows["month"].max(), "M").end_time.normalize()
    end = spells.loc[key, "end"]
    if pd.notna(end):
        last = min(last, pd.Timestamp(end))
    return first, last


def coverage(cik: int, start, end) -> dict:
    """What the SEC's file of `cik` shows between `start` and `end`: its name, former names and today's tickers, its
    8-K count, and flags where its periodic reports do not run through the stretch."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    meta, f = submissions(cik)
    dates = pd.to_datetime(f["filingDate"])
    per = dates[f["form"].isin(PERIODIC)].sort_values()
    flags = []
    near = per[(per >= start - pd.Timedelta(days=200)) & (per <= end + pd.Timedelta(days=200))]
    if near.empty:
        flags.append("no periodic reports in the stretch")
    else:
        if near.min() > start + pd.Timedelta(days=130):
            flags.append(f"periodic reports start {near.min().date()}")
        if near.max() < end - pd.Timedelta(days=200):
            flags.append(f"periodic reports end {near.max().date()}")
        inside = per[(per >= start - pd.Timedelta(days=130)) & (per <= end + pd.Timedelta(days=130))]
        gaps = inside.diff().dt.days
        if gaps.notna().any() and gaps.max() > 200:
            flags.append(f"a gap of {int(gaps.max())} days in periodic reports")
    n8 = int(((f["form"] == "8-K") & (dates >= start) & (dates <= end)).sum())
    years = max((end - start).days / 365.25, 0.1)
    if n8 / years < 3:
        flags.append(f"only {n8} 8-Ks in {years:.1f} years")
    return {"name": meta["name"], "former_names": [x.get("name") for x in meta["former_names"]],
            "tickers": meta["tickers"], "n_8k": n8, "flags": flags}


def build_map(verbose: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """data/reference/sec/cik_map.csv and unmapped.csv for every ranked key (fetches what the cache lacks)."""
    from ..stocks import news
    from . import stocks
    ranked = ranked_keys()
    spells = stocks.spells().set_index("key")
    rows, unmapped, problems = [], [], []
    for key in sorted(ranked["key"].unique()):
        ticker = str(spells.loc[key, "ticker"])
        if key in UNMAPPED:
            unmapped.append({"key": key, "ticker": ticker, "reason": UNMAPPED[key]})
            continue
        if key in MANUAL:
            found = [(c, a, b, note) for c, a, b, note in MANUAL[key]]
        else:
            sec_ticker = ticker.replace(".", "-").upper()
            hits = [h for h in entity_search(sec_ticker) if sec_ticker in h["tickers"]]
            if len(hits) != 1:
                problems.append(f"{key}: {len(hits)} companies have the ticker {sec_ticker} today")
                continue
            found = [(hits[0]["cik"], None, None, "ticker")]
        start, end = need_window(key, ranked, spells)
        for cik, a, b, note in found:
            lo = max(start, pd.Timestamp(a)) if a else start
            hi = min(end, pd.Timestamp(b)) if b else end
            cov = coverage(cik, lo, hi) if lo <= hi else {"name": submissions(cik)[0]["name"], "flags": [], "n_8k": 0}
            if cov["flags"] and key not in ACCEPTED:
                problems.append(f"{key} -> {cik} ({cov['name']}): " + "; ".join(cov["flags"]))
            spell_start, spell_end = spells.loc[key, "start"], spells.loc[key, "end"]
            rows.append({"key": key, "ticker": ticker, "cik": int(cik),
                         "valid_from": a or f"{pd.Timestamp(spell_start):%Y-%m-%d}",
                         "valid_to": b or (f"{pd.Timestamp(spell_end):%Y-%m-%d}" if pd.notna(spell_end) else "2099-12-31"),
                         "sec_name": cov["name"], "found_by": "ticker" if note == "ticker" else "by hand",
                         "note": "" if note == "ticker" else note,
                         "accepted_flag": ACCEPTED.get(key, "") if cov["flags"] else ""})
        if verbose and len(rows) % 100 == 0:
            print(f"  {len(rows)} rows", flush=True)
    if problems:
        raise SecDataError("the map has unchecked problems:\n  " + "\n  ".join(problems))
    out = pd.DataFrame(rows)
    news.SEC_REF.mkdir(parents=True, exist_ok=True)
    out.to_csv(news.CIK_MAP, index=False)
    un = pd.DataFrame(unmapped, columns=["key", "ticker", "reason"])
    un.to_csv(news.UNMAPPED, index=False)
    return out, un


def build_filings(cik_map: pd.DataFrame | None = None, since: str = SINCE) -> pd.DataFrame:
    """data/reference/sec/filings_8k.csv.gz: every 8-K and 8-K/A of every CIK in the map, accepted from `since`."""
    from ..stocks import news
    cik_map = news.load_map() if cik_map is None else cik_map
    frames = []
    for cik in sorted(set(int(c) for c in cik_map["cik"])):
        _, f = submissions(cik, since=since)
        f = f[f["form"].isin(["8-K", "8-K/A"]) & (f["filingDate"] >= since)]
        frames.append(pd.DataFrame({"cik": cik, "accession": f["accessionNumber"], "form": f["form"],
                                    "items": f["items"].fillna(""), "accepted_utc": f["acceptanceDateTime"],
                                    "filing_date": f["filingDate"]}))
    out = pd.concat(frames, ignore_index=True).sort_values(["cik", "accepted_utc", "accession"])
    out = out.drop_duplicates(["cik", "accession"])
    out.to_csv(news.FILINGS, index=False, compression={"method": "gzip", "mtime": 0})
    return out
