#!/usr/bin/env python3
"""sagak (사각): which Korean outlets covered a story, and which side of the press covered it less."""
import argparse, csv, functools, gzip, hashlib, html, io, itertools, math, os, re, shutil, sqlite3, ssl, subprocess, sys
import tarfile, time, unicodedata, webbrowser
import urllib.error, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
UA = "sagak/0.1 (personal RSS reader)"
CODE = "https://github.com/sl268/sagak/archive/main.tar.gz"  # what --update installs
KST = timezone(timedelta(hours=9))
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
HOUR = 3600
WINDOW = 72 * HOUR  # articles older than this are not compared
LEANS = ("진보", "중도진보", "중도", "중도보수", "보수")  # labels in sources.csv, left to right
# The counts and the 덜 다룬 test use three sides: 중도진보 is on the 진보 side, 중도보수 on the 보수 side.
SIDE = {"진보": "진보", "중도진보": "진보", "중도": "중도", "중도보수": "보수", "보수": "보수"}
SIDES = ("진보", "중도", "보수")
WIRES = ("yna", "newsis")

# Tuned on one day of real politics/society feeds (2026-12-16); re-check if you add other sections.
SAME = 0.28   # similarity to join a story: 0.26 starts merging stories, 0.34 starts splitting them
NEAR = 0.14   # an outlet with anything this close is never called absent; by 0.18 same-event pieces slip through
HEADLINE = 0.25  # ...unless no headline of its is this close to one in the story. Checked by hand on 105 such
                 # pairs: below 0.25, 66 of 71 were a different story on the same topic, not the same event
# Not news: weather, obituaries, horoscopes, personnel lists, schedules, rate tables. Matched against headlines.
# 부고, 부음 and 발인 only where a word starts: 경부고속도로, 고발인, 외부음식 and 개발인가 are news.
OFFTOPIC = re.compile(r"날씨|기온|체감온도|아침 최저|낮 최고|영하권|미세먼지|(?<![가-힣])(?:부고|부음|발인)|[모부]친상|빙[모부]상|장[인모]상|"
                      r"운세|MBTI|띠별|별자리|\[인사\]|주요\s*일정|\[게시판\]|로또|외국환시세|"
                      r"흐리고|맑고|비·눈|눈·비|비나 눈|비 또는 눈|산지\s*(최대\s*)?\d+\s*(㎝|cm)", re.I)  # not 한파/추위: 한파 쉼터, 취업한파
# Not facts: opinion pieces and ads are never collected. Matched only inside a bracket label at the start or end of a
# headline; outlets whose addresses mark opinion also get a rule in sources.csv (column "opinion"). Our own list, not
# a published one, checked on 2026-12-16..23 (KBS's [뉴스광장 …] is a news programme, so 광장 is not on it). Photo and
# video essays stay: pictures carry them. Columns whose names have none of these words are named (the frequent ones).
OPINION = re.compile(r"사설|칼럼|시론|기고|논단|만평|기자의 눈|기자수첩|취재수첩|데스크|오피니언|독자위원회|에세이|특파원시선|"
                     r"지평선|여의춘추|오후여담|뉴스와 시각|뉴스룸에서|^\W*포럼\W*$|\bAD\b|광고|협찬")
PICTURES = re.compile(r"(포토|영상|사진) ?에세이")  # kept even where the address says opinion
TAG = r"\[[^\]]{1,30}\]|【[^】]{1,30}】|<[^>]{1,30}>|〈[^〉]{1,30}〉"  # a bracket label
# Hanja in headlines (美, 北, 李 …) are compared as Hangul. Readings are the standard ones, mostly in the form that
# starts a word (李 이, 女 여; 習 시 as in 시진핑). WORDS is our own list, not a published one: single characters whose
# meaning in headlines does not change, compared both ways because Korean headlines write both (북 and 북한).
READ = dict("""
    美미 李이 中중 與여 日일 曺조 曹조 韓한 北북 前전 野야 女여 靑청 男남 尹윤 軍군 英영 車차 外외 故고 母모 金김 行행 銀은
    企기 佛불 法법 檢검 年연 發발 百백 文문 伊이 張장 亞아 朴박 父부 證증 比비 獨독 人인 兆조 株주 弗불 子자 公공 詩시 對대
    選선 無무 習시 月월 反반 協협 硏연 展전 戰전 現현 新신 後후 加가 市시 道도 州주 社사 來내 富부 史사 大대 重중 任임 陸육
    非비 全전 長장 脫탈 乙을 休휴 役역 水수 溫온 低저 委위 通통 學학 免면 號호 意의 郡군 强강 令영 康강 洪홍 趙조 上상 花화
    窓창 吳오 情정 談담 高고 冥명 王왕 星성 丑축 錢전 入입 衆중 遭조 難난 莫막 尋심 親친 西서 海해 巨거 正정 差차 木목 茶차
    舊구 巴파 里이 核핵 經경 濟제 小소 愛애 印인 尼니 家가 路노 祭제 需수 品품 丙병 寅인 色색 原원 電전 用용 說설 國국 防방
    訪방 鄭정 勞노 食식 香향 寺사 狂광 氣기 先선 誌지 神신 心심 盧노 土토 刑형 急급 本본 紙지 推추 敲고 丁정 卯묘 辭사 知지
    音음 識식 老노 多다 味미 樂낙 強강 崔최 安안 黃황 宋송 柳유 劉유 姜강 秋추 潘반 林임 孫손 權권 沈심 河하 嚴엄 卞변 禹우 元원
    徐서 申신 千천 許허 玄현 具구 辛신 池지 周주 閔민 兪유 延연 蔡채 陳진 楊양 馬마 方방 孔공 石석 裵배 成성 奇기 太태 卓탁
    表표 明명 魏위 秦진 呂여 余여 羅나 廉염 慶경 露로 濠호 臺대 歐구 越월 泰태 蘇소 黨당 政정 府부 院원 憲헌 裁재 判판 警경
    特특 統통 監감 議의 會회 官관 次차 首수 相상 總총 領영 南남 東동 半반 島도 朝조 鮮선 民민 主주 共공 和화 族족 稅세 罪죄
    """.split())
WORDS = {w[0]: w[1:] for w in """
    美미국 中중국 日일본 韓한국 北북한 英영국 佛프랑스 獨독일 伊이탈리아 加캐나다 亞아시아 印인도 露러시아 濠호주 臺대만
    歐유럽 越베트남 泰태국 與여당 野야당 靑청와대 檢검찰 警경찰 法법원 銀은행 證증권 百백화점 硏연구원 弗달러 女여성 男남성
    """.split()}
HANJA = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]+")
# A surname alone (曺, 李) also stands for the full name the articles' own texts use in the last 3 days (曺 -> 조희대),
# if they agree: the name in at least 3 of those texts, in at least half of them, and at least twice as often as the
# next. Reporters' bylines (홍길동 기자 =) are not counted. Our own rule, not a published one; checked on
# 2026-12-15..23 (see the README's limits for when two people share a surname).
SURNAMES = set("李曺曹尹文張習朴金趙洪吳鄭盧崔安黃宋柳劉姜秋潘林孫權沈")
NAMED = (3, 0.5, 2)
BYLINE = re.compile(r"(?:[가-힣]{2,4} ){0,2}[가-힣]{2,4} ?(?:선임|수석|객원)?(?:기자|특파원)(?![가-힣])")  # up to 3 names
GRACE = 6 * HOUR  # how long an outlet gets to pick a story up before silence counts
SHOWN = 7  # outlets that must have run a story before it appears at all, new or flagged
MAIN = 0.5  # after GRACE, an unflagged story stays only if more than this share ran it, each side weighing the same
TOP = 0.87  # 주요 뉴스: about 23 of 26. A story 23 ran makes it unless the three missing include 중도 but not 보수
FLUKES = 0.006  # share of stories each side may be flagged on by luck alone (about 1 in 170); higher flags more
SLANT = 0.8  # how far real stories stray from habit (log-odds); fitted on 2026-12-18, where 0.5 to 1 fit about as well


# ---------- ingest ----------

def when(s):
    """Feed date -> epoch seconds, or None. Covers the malformed variants Korean feeds emit."""
    s = (s or "").strip()
    iso = re.sub(r"Z$", "+00:00", s)  # Python before 3.11 reads only this ISO form
    rfc = re.sub(r"([+-]\d\d):(\d\d)$", r"\1\2", s.replace(",", ", "))
    rfc = re.sub(r"(\d\d) (0[1-9]|1[0-2]) (?=\d{4})", lambda m: f"{m[1]} {MONTHS[int(m[2]) - 1]} ", rfc)
    for parse, text in ((datetime.fromisoformat, iso), (parsedate_to_datetime, rfc)):
        try:
            d = parse(text)
        except (ValueError, TypeError):
            continue
        return int((d if d.tzinfo else d.replace(tzinfo=KST)).timestamp())


def clean(s):
    s = re.sub(r"&?(quot|hellip|middot|[lr][sd]quo);", r"&\1;", s or "")  # 프레시안 drops the "&"
    s = re.sub(r"</?[a-zA-Z!][^>]*>", " ", html.unescape(html.unescape(s)).replace("<![CDATA[", "").replace("]]>", ""))
    return re.sub(r"\s+", " ", s).strip()


def clean_link(s):
    """Drop tracking params so one article found in two feeds is one row. None if not http(s)."""
    s = re.sub(r"(?<=[?&])(utm_\w+|ref|plink|cooper)=[^&#]*&?", "", html.unescape((s or "").strip()))
    s = re.sub(r"[?&]+(?=#|$)", "", s)
    return s.rstrip("/") if re.match(r"https?://", s) else None


def opinion(title, link="", rule=""):
    """An opinion piece or an ad: a label at either end of the headline says so, or the outlet's address rule does."""
    labels = re.findall(rf"^\s*(?:{TAG})|(?:{TAG})\s*$", title)
    if any(PICTURES.search(label) for label in labels):
        return False
    return any(OPINION.search(label) for label in labels) or bool(rule and re.search(rule, link))


def parse_feed(xml):
    """RSS or Google News sitemap -> (is it a sitemap, [(link, title, text, time)])"""
    root = ET.fromstring(xml.strip())
    sitemap = root.tag.endswith("urlset")
    out = []
    for item in root.iter(root.tag.replace("urlset", "url") if sitemap else "item"):
        f = {}
        for c in item.iter():
            f.setdefault(c.tag.split("}")[-1], c.text)
        link, title = clean_link(f.get("loc") or f.get("link")), clean(f.get("title"))
        if link and title:
            text = clean(f.get("description")) or clean(f.get("encoded"))
            out.append((link, title, text[:200], when(f.get("publication_date") or f.get("pubDate") or f.get("date"))))
    return sitemap, out


def get(url, context=None, limit=5_000_000):
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    try:
        with urllib.request.urlopen(request, timeout=20, context=context) as r:
            body = gzip.GzipFile(fileobj=r) if r.headers.get("Content-Encoding") == "gzip" else r
            return body.read(limit)
    except urllib.error.URLError as e:
        if context or sys.platform != "win32" or not isinstance(e.reason, ssl.SSLCertVerificationError):
            raise
        # Windows downloads some root certificates (NAVER's, which 국민일보 uses) only the first time its own
        # TLS meets them, and Python only reads the ones already there. A visit with curl.exe makes Windows
        # fetch the root; then try again with the store read afresh (from 3.12, Python keeps the first one).
        fetch_windows_root("{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(url)))
        return get(url, ssl.create_default_context(), limit)


@functools.lru_cache
def fetch_windows_root(site):
    """Once per site: request its robots.txt with curl.exe, which Windows 10 and later include."""
    try:
        subprocess.run(["curl.exe", "-sI", "-A", UA, "--max-time", "20", site + "/robots.txt"],
                       capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        pass  # no curl.exe: the retry fails and reports the certificate error as before


class Robots:
    """robots.txt as RFC 9309 has it: the group that names us (or else *), the longest matching rule wins,
    and allow wins a tie. Python's own reader took the first match before 3.13, so 데일리안's
    "Disallow: /" then "Allow: /sitemap/" blocked the sitemap on some Pythons and not others."""

    def __init__(self, text):
        groups, group, rules_started = [], None, True
        for line in text.splitlines():
            key, _, value = line.split("#", 1)[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent":
                if rules_started:  # agent lines in a row share one group; one after rules starts the next
                    group = {"agents": set(), "rules": [], "delay": None}
                    groups.append(group)
                    rules_started = False
                group["agents"].add(value.split("/")[0].strip().lower())
            elif group and key in ("allow", "disallow", "crawl-delay"):
                rules_started = True
                if key != "crawl-delay":
                    if value:  # an empty Disallow allows everything, which is the default anyway
                        group["rules"].append((key == "allow", value))
                elif re.fullmatch(r"\d+(\.\d+)?", value):
                    group["delay"] = float(value)
        me = UA.split("/")[0].lower()
        mine = [g for g in groups if me in g["agents"]] or [g for g in groups if "*" in g["agents"]]
        self.rules = [rule for g in mine for rule in g["rules"]]
        self.delay = max((g["delay"] for g in mine if g["delay"] is not None), default=0)

    def allowed(self, url):
        p = urllib.parse.urlsplit(url)
        path = (p.path or "/") + (f"?{p.query}" if p.query else "")
        best = (-1, True)  # (length of the rule, allowed?); nothing matching means allowed
        for allow, rule in self.rules:
            pattern = re.escape(rule).replace(r"\*", ".*")
            pattern = pattern[:-2] + "$" if pattern.endswith(r"\$") else pattern
            if re.match(pattern, path):
                best = max(best, (len(rule), allow))
        return path == "/robots.txt" or best[1]


@functools.lru_cache
def robots(site, day):
    """The site's robots.txt. `day` is only there so that a long --watch reads it again every day."""
    try:
        text = get(site + "/robots.txt").decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        if e.code not in (404, 410):  # no robots.txt means no rules; any other failure means we don't know them
            raise OSError(f"could not read robots.txt ({e})")
        text = ""
    return Robots(text)


def fetch(source, asked=0):
    """-> (parsed feeds, error or None). Feeds are None if the site wants a longer pause since we last `asked`."""
    feeds = []
    try:
        for url in source["feeds"].split():
            rules = robots("{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(url)), time.time() // 86400)
            if not rules.allowed(url):
                return feeds, "robots.txt disallows " + url
            if time.time() < asked + rules.delay:
                return None, None
            feeds.append(parse_feed(get(url)))
            if not feeds[-1][1]:
                return feeds, "empty feed " + url
    except Exception as e:  # whatever one outlet sends back, the others still have to load
        return feeds, f"{type(e).__name__}: {e}"
    return feeds, None


def open_db(path):
    db = sqlite3.connect(path, timeout=120)  # a second run waits for the first to finish saving
    db.executescript("""
        CREATE TABLE IF NOT EXISTS articles(
            link TEXT PRIMARY KEY, source TEXT, title TEXT, text TEXT, at INTEGER,
            topical INTEGER);  -- 1: came from a politics/society feed, 0: only from the whole-site sitemap
        -- Unbroken spans we can vouch for: anything the outlet put in its feeds then, we saw.
        CREATE TABLE IF NOT EXISTS watch(source TEXT, since INTEGER, until INTEGER);
        CREATE TABLE IF NOT EXISTS asked(source TEXT PRIMARY KEY, at INTEGER);  -- last visit, even a failed one
    """)
    return db


def store(db, source, feeds, complete, now, rule=""):
    """Save items, except opinion pieces. If every feed loaded, also record how far back this fetch lets us see."""
    items = {}
    for sitemap, entries in feeds:
        for link, title, text, at in entries:
            old = items.get(link, ("", "", None, False))
            first = min(filter(None, (old[2], at)), default=None)  # 국민일보's RSS dates run up to a day late
            items[link] = (old[0] or title, old[1] or text, first, old[3] or not sitemap)
    db.executemany("""INSERT INTO articles VALUES(?,?,?,?,?,?)
                      ON CONFLICT(link) DO UPDATE SET topical = max(topical, excluded.topical),
                          title = excluded.title, text = coalesce(nullif(excluded.text, ''), text)""",
                   [(link, source, title, text, min(at or now, now), topical)
                    for link, (title, text, at, topical) in items.items() if not opinion(title, link, rule)])
    if complete:  # opinion pieces are still part of the lists, so they count here
        # A sitemap lists everything the outlet published, so it alone decides how far back we can see.
        # 10th percentile, not the oldest: some feeds pin one very old item.
        whole = [entries for sitemap, entries in feeds if sitemap] or [entries for _, entries in feeds]
        since = 0
        for entries in whole:
            dates = sorted(min(at, now) for *_, at in entries if at)
            since = max(since, dates[len(dates) // 10] if dates else now)
        last = db.execute("SELECT rowid, until FROM watch WHERE source=? ORDER BY until DESC", (source,)).fetchone()
        if last and since <= last[1]:
            db.execute("UPDATE watch SET until=?, since=min(since,?) WHERE rowid=?", (now, since, last[0]))
        else:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (source, since, now))
    db.commit()


def ingest(db, sources):
    asked = dict(db.execute("SELECT source, at FROM asked"))
    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(fetch, sources, [asked.get(s["id"], 0) for s in sources]))
        for s, (feeds, error) in zip(sources, results):
            if feeds is None:
                continue
            now = int(time.time())
            db.execute("INSERT OR REPLACE INTO asked VALUES(?,?)", (s["id"], now))
            store(db, s["id"], feeds, error is None, now, s.get("opinion") or "")
            if error:
                print(f"  {s['name']}: {error}", file=sys.stderr)
    forget_opinion(db, sources)  # collected before opinion pieces were left out, or before a rule was added
    # Sitemaps add thousands of rows a day that are useless once their stories have passed.
    db.execute("DELETE FROM articles WHERE topical = 0 AND at < ?", (time.time() - WINDOW - 24 * HOUR,))
    db.commit()


def forget_opinion(db, sources):
    """Delete stored opinion pieces. -> how many"""
    rules = {s["id"]: s.get("opinion") or "" for s in sources}
    gone = [(link,) for link, source, title in db.execute("SELECT link, source, title FROM articles")
            if opinion(title, link, rules.get(source, ""))]
    db.executemany("DELETE FROM articles WHERE link = ?", gone)
    db.commit()
    return len(gone)


# ---------- stories ----------

def hangul(s, names=None):
    """Text as it is compared, hanja turned into Hangul: each run of hanja becomes its reading, and a single character
    also its full word from WORDS or `names` (曺탄핵 -> 조 조희대 탄핵). Lookalike characters are unified first."""
    def word(m):
        run = m.group()
        reading = "".join(READ.get(c, c) for c in run)
        full = ((names or {}).get(run) or WORDS.get(run)) if len(run) == 1 else None
        return f" {reading} {full} " if full and full != reading else f" {reading} "
    return HANJA.sub(word, unicodedata.normalize("NFKC", s))


def learn_names(articles):
    """-> {surname in hanja: the full name it stands for in these articles} (see NAMED)"""
    least, share, lead = NAMED
    uses, said = Counter(), defaultdict(Counter)
    for a in articles:
        if len(a["text"] or "") < 20:
            continue  # sitemap entries have no text to learn from
        for run in set(HANJA.findall(unicodedata.normalize("NFKC", a["title"]))) & SURNAMES:
            uses[run] += 1
            # Korean names are three syllables; the first three of each word, so 조희대의 counts as 조희대
            words = re.findall(r"[가-힣]{3,}", BYLINE.sub(" ", a["text"]))
            said[run].update({w[:3] for w in words if w[0] == READ[run]})
    names = {}
    for run, n in uses.items():
        (name, k), *rest = said[run].most_common(2) or [("", 0)]
        if k >= least and k >= share * n and k >= lead * (rest[0][1] if rest else 0):
            names[run] = name
    return names


def grams(s, n=2):
    """Character n-grams inside words: copes with Korean particles without a morphological analyser."""
    return Counter(w[i:i + n] for w in re.findall(r"\w+", s.lower()) for i in range(max(1, len(w) - n + 1)))


def vectors(articles):
    """Unit-length TF-IDF vectors; the headline counts double."""
    counts = []
    for a in articles:
        c = grams(a["text"])
        for g, n in grams(a["title"]).items():
            c[g] += 2 * n
        counts.append(c)
    df = Counter(g for c in counts for g in c)
    out = []
    for c in counts:
        v = {g: (1 + math.log(n)) * math.log(len(counts) / df[g]) for g, n in c.items() if df[g] > 1}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1
        out.append({g: x / norm for g, x in v.items()})
    return out


def group(vecs):
    """One pass in time order: join the most similar story so far, else start one.
    -> [(article indexes, summed vector)]"""
    groups, index = [], defaultdict(dict)  # index: gram -> {group: weight}
    for i, v in enumerate(vecs):
        score = similar(v, index)
        k, best = max(score.items(), key=lambda kv: kv[1], default=(None, 0))
        if best < SAME:
            k = len(groups)
            groups.append(([], Counter()))
        members, total = groups[k]
        members.append(i)
        for g, x in v.items():
            total[g] += x
        norm = math.sqrt(sum(x * x for x in total.values())) or 1
        for g, x in total.items():
            index[g][k] = x / norm
    return groups


def similar(v, index):
    """-> {group: cosine similarity} for every group sharing anything with this article"""
    score = Counter()
    for g, x in v.items():
        for k, w in index.get(g, {}).items():
            score[k] += x * w
    return score


# Card titles. Our own rule, not a published method: a real headline from the card, made of words every side used
# and covering the words most shared across sides; among near-equals each side's newest, then the highest-scoring of
# those. MARGIN: how close to the best counts as near-equal. KEYS: how many of the most shared pieces stand for the
# story's key facts. ASK: what a question or exclamation mark costs. Checked by hand on 30 cards of 2026-12-18..23
# (KEYS 24 or 36 would change about 1 title in 10); with each side cut to the same number of outlets, the side the
# title comes from moved only within chance (pages of 2026-12-19 and 12-23).
MARGIN = 0.85
KEYS = 12
ASK = 0.1
LABEL_START = re.compile(rf"^\s*(?:{TAG}|[■□◆◇▶▷●○▲△※★☆]+)\s*")  # labels as opinion() reads them, and bullets
LABEL_END = re.compile(rf"\s*(?:{TAG}|\((?:종합\s*\d*\s*보?|전국종합|\d보|상보|속보|단독|영상|사진|포토|전문|일문일답|"
                       rf"[^)]{{0,12}}요일)\))\s*$")
QUOTED = re.compile(r'"([^"]*)"|“([^”]*)”|\'([^\']*)\'|‘([^’]*)’')


def bare(title):
    """The headline without labels at either end ([속보], (종합2보), [쇼츠] …); the middle is left as published."""
    while True:
        shorter = LABEL_END.sub("", LABEL_START.sub("", title))
        if shorter == title:
            return title.strip()
        title = shorter


def pieces(title, names=None):
    """Two-character pieces of a headline as it is compared; pieces inside quotation marks are marked with a \"."""
    s = hangul(bare(title), names)
    quoted = {'"' + g for m in QUOTED.finditer(s) for g in grams(next(x for x in m.groups() if x is not None))}
    return quoted | set(grams(QUOTED.sub(" ", s)))


def usage(arts, names=None):
    """-> {outlet: {piece: share of the outlet's headlines here that have it}}: an outlet with many headlines counts once"""
    heads = defaultdict(list)
    for a in arts:
        heads[a["source"]].append(pieces(a["title"], names))
    return {i: {p: n / len(ps) for p, n in Counter(p for s in ps for p in s).items()} for i, ps in heads.items()}


def shared(use, lean_of, piece, skip=None):
    """How much the least willing side used a piece: per side the outlets' mean share, then the smallest side's.
    `skip` leaves one outlet out (a headline shouldn't vouch for itself). Only sides with two or more outlets here
    vote: one outlet can't show how its side put it, and its own headline would pass its side's test by definition.
    When no side has two, every side votes."""
    sides = defaultdict(list)
    for i, used in use.items():
        sides[lean_of[i]].append((i, used.get(piece, 0)))
    voting = [v for v in sides.values() if len(v) >= 2] or list(sides.values())
    means = [[x for i, x in v if i != skip] for v in voting]
    return min((sum(x) / len(x) for x in means if x), default=0)


def pick_title(arts, lean_of, names=None, used=frozenset()):
    """The card's title: one of its headlines (see MARGIN). Titles in `used` are taken when any other is left."""
    have = [a for a in arts if bare(a["title"])]
    candidates = [a for a in have if bare(a["title"]) not in used] or have or arts
    use = usage(arts, names)
    weight = {p: shared(use, lean_of, p) for p in {p for u in use.values() for p in u}}
    keys = sorted(weight, key=lambda p: (-weight[p], p))[:KEYS]
    total = sum(weight[k] for k in keys)

    def score(a):
        mine = pieces(a["title"], names)
        if not mine:
            return 0
        plain = sum(shared(use, lean_of, p, a["source"]) for p in mine) / len(mine)
        complete = sum(weight[k] for k in keys if k in mine) / total if total else 0
        return plain * complete - ASK * bool(re.search("[?!？！]", a["title"]))
    scored = [(a, score(a)) for a in candidates]
    best = max(x for _, x in scored)
    if best <= 0:
        return max(candidates, key=lambda a: a["at"])
    # Each side's newest near-best headline (a developing story moves on; hanja abbreviations lose only exact ties),
    # then the highest-scoring of those: a side with more outlets gets no more tries at being the newest.
    newest = {}
    for a, x in scored:
        key = (a["at"], not HANJA.search(a["title"]), x)
        side = lean_of[a["source"]]
        if x >= MARGIN * best and (side not in newest or key > newest[side][0]):
            newest[side] = (key, a)
    return max(newest.values(), key=lambda ka: (ka[0][2], ka[0]))[1]


def copies_wire(a, earlier):
    """Headline nearly identical to one a wire service ran first."""
    def key(t):
        return set(grams(hangul(re.sub(r"\[(속보|단독)\]|\((종합\d*보?|상보)\)", "", t)), 3))
    mine = key(a["title"])
    return a["source"] not in WIRES and any(
        len(mine & k) >= 0.8 * len(mine | k) for k in (key(b["title"]) for b in earlier if b["source"] in WIRES))


def ways(weights):
    """[k] = combined weight of every way to pick exactly k of these outlets"""
    out = [1.0]
    for w in weights:
        out = [a + b * w for a, b in zip(out + [0], [0] + out)]
    return out


def strengths(games):
    """How readily each outlet runs a story, whatever the story's size. games: [{outlet: did it run this one?}]

    Fitted so that, given how many outlets ran each story, every outlet is expected to run
    exactly as many stories as it did. Raw percentages would not be: they mix up an outlet that
    runs everything with one that only joins the big stories.
    """
    ran = Counter(i for g in games for i, did in g.items() if did)
    seen = Counter(i for g in games for i in g)
    weight = {i: (ran[i] + 0.5) / (seen[i] - ran[i] + 0.5) for i in seen}
    for _ in range(40):
        expected = Counter()
        for g in games:
            n = sum(g.values())
            if not n:
                continue
            ids = list(g)
            before, after = [[1.0]], [[1.0]]  # ways() for the outlets up to, and from, each position
            for i, k in zip(ids, reversed(ids)):
                before.append([a + b * weight[i] for a, b in zip(before[-1] + [0], [0] + before[-1])])
                after.append([a + b * weight[k] for a, b in zip(after[-1] + [0], [0] + after[-1])])
            for k, i in enumerate(ids):
                left, right = before[k], after[len(ids) - 1 - k]
                others = sum(x * right[n - 1 - m] for m, x in enumerate(left) if 0 <= n - 1 - m < len(right))
                expected[i] += weight[i] * others / before[-1][n]
        weight = {i: w * (ran[i] + 0.5) / (expected[i] + 0.5) for i, w in weight.items()}
    return weight


def spread(mine, theirs, total):
    """If `total` of these outlets ran a story: [k] = chance that exactly k were mine, and that k or fewer were"""
    a, b = ways(mine), ways(theirs)
    split = [a[k] * b[total - k] if k < len(a) and total - k < len(b) else 0 for k in range(total + 1)]
    split = [x / sum(split) for x in split]
    return split, [round(t, 9) for t in itertools.accumulate(split)]


def skew(left, right, total, ran):
    """-100 to 100: how much more the 보수 side ran a story than habit predicts; negative for the 진보 side.

    left/right: strengths of each side's outlets; ran: how many of the left ones ran it, out of total.
    The slant (log of how much the odds shifted towards one side) is averaged over what the split allows,
    starting from how far stories usually stray (SLANT), so thin evidence stays near 0. Shown as Yule's Q.
    """
    split, _ = spread(left, right, total)
    grid = [x / 20 for x in range(-160, 161)]
    post = [split[ran] * math.exp(-t * ran - t * t / 2 / SLANT ** 2) / sum(p * math.exp(-t * k) for k, p in enumerate(split))
            for t in grid]
    return round(100 * math.tanh(sum(t * p for t, p in zip(grid, post)) / sum(post) / 2))


def mark_undercovered(found, lean_of):
    """Set story["under"] where one side ran it less than its outlets' habits predict, else None.

    Suppose lean made no difference. Then, given how many outlets ran a story in total, the odds of
    every split between the two sides are known exactly. A side is marked when its share of the
    split is unlikely. The side with fewer active outlets can rarely look unlikely, so one cutoff
    for both would flag the bigger side by luck far more often. Each side gets the cutoff that
    gives it the same expected number of lucky flags: FLUKES of the stories.
    """
    games = [{i: state == "covered" for i, state in s["status"].items()
              if i in s["watched"] and state in ("covered", "absent") and lean_of[i] != "중도"} for s in found]
    weight = strengths(games)
    for s, g in zip(found, games):
        s["under"] = None
        # Only outlets we were watching: one we weren't shows up only when it ran the story, never when it didn't,
        # which would pull the score towards its side.
        left = [i for i in g if lean_of[i] == "진보"]
        s["skew"] = skew([weight[i] for i in left], [weight[i] for i in g if i not in left],
                         sum(g.values()), sum(g[i] for i in left))
    for side in ("진보", "보수"):
        rows, outcomes = [], Counter()  # outcomes: {tail chance: how many stories should land there by luck}
        for s, g in zip(found, games):
            mine, theirs = [i for i in g if lean_of[i] == side], [i for i in g if lean_of[i] != side]
            split, tail = spread([weight[i] for i in mine], [weight[i] for i in theirs], sum(g.values()))
            outcomes.update({t: x for t, x in zip(tail, split) if x})
            # An outlet we only started watching later may still have run it. That can clear a side, never mark it.
            late = [i for i, state in s["status"].items() if state == "covered" and i not in g and lean_of[i] == side]
            split, tail = spread([weight.get(i, 1) for i in mine + late], [weight[i] for i in theirs],
                                 sum(g.values()) + len(late))
            ran = sum(g[i] for i in mine) + len(late)
            rows.append((s, {"side": side, "ran": ran, "of": len(mine + late), "chance": tail[ran],
                             "expected": sum(k * x for k, x in enumerate(split))}))
        cutoff = lucky = 0
        for chance, x in sorted(outcomes.items()):
            lucky += x
            if lucky > FLUKES * sum(bool(s["watched"]) for s in found):  # a story nobody was watching can't be flagged
                break
            cutoff = chance
        for s, under in rows:
            if under["chance"] <= cutoff and not (s["under"] and s["under"]["chance"] <= under["chance"]):
                s["under"] = under


def card(arts, near, lean_of, watch, now):
    """A story from its articles and the outlets with only something similar; None if it isn't shown at all."""
    arts = sorted(arts, key=lambda a: a["at"])
    ran = {a["source"] for a in arts}
    # From the second outlet on: one loose early match must not move the 6 hours, or who we were watching, back by days.
    first = {}
    for a in arts:
        first.setdefault(a["source"], a["at"])
    start = sorted(first.values())[:2][-1]
    if len(ran) < SHOWN or arts[-1]["at"] < now - 24 * HOUR:
        return None
    watched = {s for s, since, until in watch if since <= start and until >= start + GRACE}
    status = {s: "covered" if s in ran else "similar" if s in near else "absent" if s in watched else "unknown"
              for s in lean_of}
    return {"start": start, "status": status, "watched": watched, "young": now < start + GRACE, "near": near,
            "articles": [a | {"wire": copies_wire(a, arts[:n])} for n, a in enumerate(arts)]}


# Words each side added: words an outlet put in its headlines that fewer than RARE of the card's other outlets used.
# Our own rule, not a published method. Each outlet counts by the share of its headlines with the word, so one that
# ran many headlines doesn't outweigh the rest. No score: on 2026-12-21..23 a number for how differently each side
# worded a story could not be told apart from chance.
RARE = 0.15
PARTICLE = re.compile(r"(으로서|으로|에서|에게|에는|에선|까지|부터|이라며|이라고|라며|라고|하고|이며|과|와|은|는|이|가|을|를|에|의|도|로|만)$")
# Words that say nothing about how a story was told: time, place-holders, common verbs. Our own list, from the words
# that came up on 2026-12-16..23 cards. Outlet names are left out too (stories() passes them).
FILLER = set("오늘 내일 어제 모레 올해 내년 작년 지난해 이번 이번엔 지난 당일 하루 직후 직전 만에 전에 이후 이전 앞서 계속 다시 "
             "어디 누구 무슨 무엇 어떤 어떻게 다른 여러 모두 모든 함께 일부 있다 있어 없다 없는 같다 상황 가능 vs".split())


def added_words(arts, lean_of, names=None, outlets=()):
    """-> {side: [(word as published, [outlets that added it])]}, heaviest first (see RARE)"""
    skip = FILLER | {o.lower() for o in outlets}
    heads, shown = defaultdict(list), {}
    for a in arts:
        words = set()
        for w in re.findall(r"\w+", bare(a["title"])):
            if len(w) < 2 or re.search(r"[\d_]", w):
                continue
            trimmed = PARTICLE.sub("", w)
            w = trimmed if len(trimmed) >= 2 else w
            key = re.sub(r"\s", "", hangul(w, names))
            if key.lower() in skip:
                continue
            shown.setdefault(key, w)
            words.add(key)
        heads[a["source"]].append(words)
    use = {i: {w: n / len(ws) for w, n in Counter(w for s in ws for w in s).items()} for i, ws in heads.items()}
    weight, who = defaultdict(float), defaultdict(list)
    for i, used in use.items():
        others = len(use) - 1
        for w, u in used.items():
            c = sum(w in use[j] for j in use if j != i) / others if others else 0
            if c < RARE:
                weight[lean_of[i], w] += u * (1 - c)
                who[lean_of[i], w].append(i)
    return {side: [(shown[w], who[side, w]) for (_, w) in sorted((k for k in weight if k[0] == side),
                                                                key=lambda k: (-weight[k], shown[k[1]]))]
            for side in SIDES}


# Two cards that would pick the same title and share at least this share of the smaller card's articles are one event.
# Our own rule, checked on 2026-12-21..23: 9 of the 12 pairs of cards that picked the same title shared half or more.
JOIN = 0.5


def join_same(found, title_of, rebuild):
    """Merge cards that would show the same title (same article, or the same words once labels are off) and share
    JOIN of the smaller card's articles, until none are left. rebuild(articles, near) -> the merged card or None."""
    def entry(s):
        t = title_of(s)
        return s, t["link"], bare(t["title"]) or t["title"], {a["link"] for a in s["articles"]}
    cards = [entry(s) for s in found]
    while True:
        cards.sort(key=lambda c: -len(c[3]))
        pair = next(((x, y) for n, x in enumerate(cards) for y in cards[n + 1:]
                     if (x[1] == y[1] or x[2] == y[2]) and len(x[3] & y[3]) >= JOIN * min(len(x[3]), len(y[3]))), None)
        if not pair:
            return [c[0] for c in cards]
        (a, *_), (b, *_) = pair
        merged = rebuild(list({x["link"]: x for x in a["articles"] + b["articles"]}.values()), a["near"] | b["near"])
        cards = [c for c in cards if c is not pair[0] and c is not pair[1]] + [entry(merged) if merged else pair[0]]


def alike(a, b, vec_of):
    """Cosine similarity of two cards, each the sum of its articles' vectors"""
    def total(s):
        out = Counter()
        for x in s["articles"]:
            out.update(vec_of[x["link"]])
        return out
    x, y = total(a), total(b)
    size = math.sqrt(sum(n * n for n in x.values()) * sum(n * n for n in y.values()))
    return sum(n * y[g] for g, n in x.items() if g in y) / size if size else 0


# Cards that pick different titles are still one event when they share an article and are at least this alike. Our own
# rule, checked by headline on 2026-12-21..23: at 0.8 all 8 merges of the 12-23 page were one event; at 0.65 it also merged
# 서울대's student assembly with 단국대's.
ALIKE = 0.8


def join_alike(found, similarity, rebuild):
    """Merge cards that share an article and are ALIKE, the most alike pair first, until none are left. A merged card
    is compared afresh, so a chain of cards each a little like the next does not collapse into one."""
    cards = [(s, {a["link"] for a in s["articles"]}) for s in found]
    known = {}  # {pair of cards: similarity}, so that a merge only costs comparisons with the new card

    def score(x, y):
        key = (id(x[1]), id(y[1]))
        if key not in known:
            known[key] = similarity(x[0], y[0]) if x[1] & y[1] else 0
        return known[key]
    every = list(cards)  # keeps merged cards alive: known goes by id
    while True:
        best, x, y = max(((score(x, y), x, y) for n, x in enumerate(cards) for y in cards[n + 1:]),
                         key=lambda p: p[0], default=(0, None, None))
        if best < ALIKE:
            return [s for s, _ in cards]
        a, b = x[0], y[0]
        merged = rebuild(list({z["link"]: z for z in a["articles"] + b["articles"]}.values()), a["near"] | b["near"])
        merged = merged or max(a, b, key=lambda s: len(s["articles"]))
        cards = [c for c in cards if c is not x and c is not y] + [(merged, {z["link"] for z in merged["articles"]})]
        every.append(cards[-1])


# One event can still be two cards told in different words. An outlet that ran the other card did not skip the event,
# so it is "similar" here, not "absent": otherwise each card can blame the side that is on the other one. Cards count
# as the same event when their articles are at least this alike and they began within GRACE of each other. Our own rule.
TWIN = 0.5


def excuse_twins(found, similarity):
    """Turn "absent" into "similar" for outlets that ran the same event on another card (see TWIN)."""
    ran = [{i for i, state in s["status"].items() if state == "covered"} for s in found]
    for n, a in enumerate(found):
        for m in range(n):
            b = found[m]
            if abs(a["start"] - b["start"]) <= GRACE and similarity(a, b) >= TWIN:
                for s, other in ((a, ran[m]), (b, ran[n])):
                    s["status"].update({i: "similar" for i in other if s["status"][i] == "absent"})


def stories(db, sources, now):
    """Politics/society feeds define the stories; whole-site sitemaps then show who else ran them."""
    lean_of = {s["id"]: SIDE[s["lean"]] for s in sources}
    articles = [dict(zip(("link", "source", "title", "text", "at", "topical"), r)) for r in db.execute(
        "SELECT * FROM articles WHERE at > ? ORDER BY topical DESC, at, link", (now - WINDOW,))
        if r[1] in lean_of and not OFFTOPIC.search(r[2])]
    watch = db.execute("SELECT source, since, until FROM watch").fetchall()
    names = learn_names(articles)
    keyed = [a | {"title": hangul(a["title"], names), "text": hangul(a["text"] or "", names)} for a in articles]
    vecs = vectors(keyed)
    n_topical = sum(a["topical"] for a in articles)
    groups = [g for g in group(vecs[:n_topical]) if len({articles[i]["source"] for i in g[0]}) >= 2]

    index = defaultdict(dict)
    for k, (_, total) in enumerate(groups):
        norm = math.sqrt(sum(x * x for x in total.values())) or 1
        for g, x in total.items():
            index[g][k] = x / norm
    near = defaultdict(set)
    heads = vectors([a | {"text": ""} for a in keyed])  # headlines alone tell the same event from the same topic
    core = [list(members) for members, _ in groups]  # the story's own headlines, before loose matches join below
    for i, v in enumerate(vecs):
        for k, x in similar(v, index).items():
            if x >= NEAR and articles[i]["source"] not in near[k] and any(
                    sum(y * heads[j].get(g, 0) for g, y in heads[i].items()) >= HEADLINE for j in core[k]):
                near[k].add(articles[i]["source"])
            # One event can end up as two groups, so an article counts for every story it matches.
            if x >= SAME and i not in groups[k][0]:
                groups[k][0].append(i)

    out = [s for s in (card([articles[i] for i in members], near[k], lean_of, watch, now)
                       for k, (members, _) in enumerate(groups)) if s]
    # One event can come out as two stories with nearly the same articles: keep the bigger one.
    kept = []
    for s in sorted(out, key=lambda s: -len(s["articles"])):
        links = {a["link"] for a in s["articles"]}
        if all(len(links & other) < 0.9 * len(links) for _, other in kept):
            kept.append((s, links))
    def rebuild(arts, near):
        return card(arts, near, lean_of, watch, now)
    vec_of = {a["link"]: v for a, v in zip(articles, vecs)}
    out = join_same([s for s, _ in kept], lambda s: pick_title(s["articles"], lean_of, names), rebuild)
    out = join_alike(out, lambda a, b: alike(a, b, vec_of), rebuild)
    used = set()  # bigger stories choose first, and no title appears twice
    for s in sorted(out, key=lambda s: -len(s["articles"])):
        s["lead"] = pick_title(s["articles"], lean_of, names, used)
        used.add(bare(s["lead"]["title"]))
        s["added"] = added_words(s["articles"], lean_of, names, [o["name"] for o in sources])
    excuse_twins(out, lambda a, b: alike(a, b, vec_of))
    mark_undercovered(out, lean_of)
    return sorted(out, key=lambda s: (-list(s["status"].values()).count("covered"), -s["start"]))


# ---------- page ----------

e = html.escape


ARCS = (0.6, 0.8, 1)  # rows of seats, as a share of the chamber's radius


def seats(sizes):
    """Seat plan like a parliament's: one block per side on three arcs, with an aisle between blocks.
    -> for each block, its places [(angle, radius)] from the left, and the angles of its two edges"""
    arcs, aisle = ARCS, 0.16
    spaces = [max(size - len(arcs), 1) for size in sizes]  # seats sit flush with the edges: n seats, n - 1 spaces
    aisles = [(n > 0) + (n < len(sizes) - 1) for n in range(len(sizes))]
    gap = (math.pi * sum(arcs) - len(arcs) * aisle * sum(aisles)) / sum(spaces)
    blocks, left = [], math.pi
    for n, (size, space, sides) in enumerate(zip(sizes, spaces, aisles)):
        right = left - (space * gap + len(arcs) * aisle * sides) / sum(arcs)
        room = [max(r * (left - right) - aisle * sides, 0) for r in arcs]
        counts = [0] * len(arcs)
        for _ in range(size):  # each seat goes to the arc where it leaves the widest spacing
            k = max(range(len(arcs)), key=lambda k: room[k] / counts[k] if counts[k] else math.inf)
            counts[k] += 1
        places = [(left - (aisle * (n > 0) + room[k] * (m / (counts[k] - 1) if counts[k] > 1 else 0.5)) / r, r)
                  for k, r in enumerate(arcs) for m in range(counts[k])]
        blocks.append((sorted(places, key=lambda p: (-p[0], -p[1])), left, right))
        left = right
    return blocks


def chart(story, sources, big=False):
    """One square per outlet, always in the same seat. The side that covered less sits in the dark."""
    radius, half, base, margin = (340, 9, 40, 44) if big else (50, 4, 6, 7)
    inner = half * 0.4
    under = story["under"] and story["under"]["side"]
    sides = [[s for s in sources if s["lean"] == lean] for lean in LEANS]
    w = radius + margin
    dark = ""
    first = {a["source"]: a for a in reversed(story["articles"])}
    body = ""
    blocks = seats([len(side) for side in sides])
    for n, (lean, side, (places, left, right)) in enumerate(zip(LEANS, sides, blocks)):
        shade = " shade" if SIDE[lean] == under else ""
        if lean == under:
            # A piece of the ring over both blocks of that side: along the outer wall, across, back along the inner wall.
            edge, way = (blocks[n + 1][2], -1) if n == 0 else (blocks[n - 1][1], 1)
            hole = round(radius * ARCS[0] - margin * 1.15)  # outlet names hang towards the middle
            dark = (f'<path class="blind" d="M{way * w} {base}V0A{w} {w} 0 0 {int(way < 0)} '
                    f'{w * math.cos(edge):.1f} {-w * math.sin(edge):.1f}L{hole * math.cos(edge):.1f} {-hole * math.sin(edge):.1f}'
                    f'A{hole} {hole} 0 0 {int(way > 0)} {way * hole} 0V{base}z"/>')
        paths = defaultdict(str)
        for s, (angle, r) in zip(side, places):
            state = story["status"][s["id"]]
            out_x, out_y = math.cos(angle), -math.sin(angle)  # points from the middle of the chamber to this seat
            x, y = radius * r * out_x, radius * r * out_y
            h = {"covered": half, "absent": half * 0.86, "similar": inner, "unknown": inner / 2}[state]
            u, v = 2 * h * out_x, 2 * h * out_y
            # Turned to face the middle: one pair of sides runs along the arc, the other across it.
            square = f"M{x - (u - v) / 2:.2f} {y - (u + v) / 2:.2f}l{-v:.2f} {u:.2f} {u:.2f} {v:.2f} {v:.2f} {-u:.2f}z"
            css = "ran" if state == "covered" else state
            if not big:
                paths[css] += square
                continue
            seat = f'<path class="{css}" d="{square}"/><text x="{x:.1f}" y="{y + 28:.1f}">{e(s["name"])}</text>'
            if s["id"] in first:
                seat = f'<a href="{e(first[s["id"]]["link"])}" target="_blank" rel="noopener noreferrer">{seat}</a>'
            body += f'<g class="{lean}{shade}">{seat}</g>'
        if paths:
            body += f'<g class="{lean}{shade}">' + "".join(
                f'<path class="{css}" d="{d}"/>' for css, d in paths.items()) + "</g>"
    label = ", ".join(f"{lean} {ran}/{known}" for lean, ran, known in tally(story, sources))
    return (f'<svg viewBox="{-w} {-w} {2 * w} {w + base}" stroke-width="{2 if big else 1}" '
            f'role="{"group" if big else "img"}" aria-label="보도한 매체 수: {label}">{dark}{body}</svg>')


def tally(story, sources):
    """-> [(lean, outlets that ran it, outlets we can judge)]"""
    out = []
    for side in SIDES:
        states = [story["status"][s["id"]] for s in sources if SIDE[s["lean"]] == side]
        out.append((side, states.count("covered"), states.count("covered") + states.count("absent")))
    return out


def clock(t):
    d = datetime.fromtimestamp(t, KST)
    return f"{d.month}월 {d.day}일 {d:%H:%M}"


def panel(story, sources):
    """Every headline side by side, then who did not run it."""
    out = ""
    for lean in SIDES:
        names = {s["id"]: s["name"] for s in sources if SIDE[s["lean"]] == lean}
        items = "".join(
            f'<li><a href="{e(a["link"])}" target="_blank" rel="noopener noreferrer">{e(a["title"])}</a><br>'
            f'<span class="soft">{e(names[a["source"]])}, {clock(a["at"])}'
            f'{" (통신사 제목과 거의 같음)" if a["wire"] else ""}</span></li>'
            for a in sorted(story["articles"], key=lambda a: list(story["status"]).index(a["source"]))
            if a["source"] in names)
        added = story.get("added", {}).get(lean)
        rest = "" if not added else '<dt>덧붙인 말</dt><dd class="soft">{}</dd>'.format(", ".join(
            f'{e(w)} ({e(", ".join(names.get(i, i) for i in who))})' for w, who in added))
        for state, title in (("absent", "보도 안 함"), ("similar", "비슷한 기사만 있음"), ("unknown", "판단할 수 없음")):
            who = [name for i, name in names.items() if story["status"][i] == state]
            rest += f'<dt>{title}</dt><dd class="soft">{e(", ".join(who))}</dd>' if who else ""
        out += f'<section class="{lean}"><h4>{lean}</h4><ul>{items}</ul><dl>{rest}</dl></section>'
    return f'<div class="panel">{out}</div>'


def why(u):
    ran = f'{u["ran"]}곳만 썼습니다' if u["ran"] else "한 곳도 쓰지 않았습니다"
    return (f'{u["side"]} 매체 {u["of"]}곳 가운데 {ran}. 평소 보도량대로라면 {u["expected"]:.1f}곳이 썼을 이야기입니다. '
            f'성향과 무관하게 이만큼 벌어질 확률은 {max(u["chance"], 0.01):.0%}&#8288;입니다.')


def legend():
    """Colour of each lean, then what each kind of square means."""
    def swatch(css, h, text, lean="중도"):
        return (f'<span class="{lean}"><svg viewBox="-9 -9 18 18" stroke-width="2" aria-hidden="true"><path class="{css}" '
                f'd="M{-h} {-h}h{2 * h}v{2 * h}h{-2 * h}z"/></svg>{text}</span>')
    states = (("ran", 9, "보도함"), ("absent", 8, "보도 안 함"), ("similar", 4, "비슷한 기사만 있음"), ("unknown", 2, "판단할 수 없음"))
    return (f'<figcaption class="soft"><span class="key">{"".join(swatch("ran", 9, lean, lean) for lean in LEANS)}</span>'
            f'<span class="key">{"".join(swatch(*state) for state in states)}</span></figcaption>')


def show(story, sources):
    """A row; opened, it shows the chamber with every outlet named, then every headline side by side."""
    u = story["under"]
    flag = f'<p class="flag">{u["side"]} 매체가 덜 다룬</p>' if u else ""
    # While a story is young nobody counts as silent, so "3/3" would look like full coverage: show the bare count.
    counts = "".join(f'<span class="{lean}"><i>{lean}</i><b>{ran if known or story["young"] else "–"}</b>'
                     f'{f"/{known}" if known and not story["young"] else ""}</span>'
                     for lean, ran, known in tally(story, sources))
    ran = [i for i, state in story["status"].items() if state == "covered"]
    k = story.get("skew", 0)
    side = "보수" if k > 0 else "진보" if k < 0 else "중도"
    everyone = all(state == "covered" for state in story["status"].values())  # then 치우침 is 0 by definition
    meter = "" if story["young"] or everyone else (
        f'<span class="skew {side}">치우침<i style="--s:{abs(k)}%" aria-hidden="true"></i>'
        f'{f"{side} 쪽 {abs(k)}" if k else "0"}</span>')
    lead = story["lead"]
    source = "제목: " + e(next((s["name"] for s in sources if s["id"] == lead["source"]), lead["source"]))
    meter = " · " + meter if meter else ""
    lines = (f'<p class="soft">{why(u)}</p><p class="soft">{source}{meter}</p>' if u else
             f'<p class="soft">{source} · {clock(story["articles"][0]["at"])} 첫 보도, 기사 {len(story["articles"])}건{meter}</p>')
    if "added" in story:
        lines += '<p class="soft added">덧붙인 말 ' + " · ".join(
            f'<b class="{side}">{side}</b> {e(", ".join(w for w, _ in story["added"].get(side, [])[:3])) or "–"}'
            for side in SIDES) + "</p>"
    data = f'data-under="{u["side"] if u else ""}" data-src="{e(" ".join(ran))}"'
    return (f'<details class="row{" under" if u else ""}" {data}><summary>{chart(story, sources)}'
            f'<div>{flag}<h3>{e(bare(lead["title"]) or lead["title"])}</h3>{lines}</div>'
            f'<div class="tally">{counts}</div></summary>'
            f'<figure class="zoom">{chart(story, sources, big=True)}<div class="tally">{counts}</div>{LEGEND}</figure>'
            f'{panel(story, sources)}</details>')


def reach(story, sources):
    """Share of outlets that ran it, with the three sides weighing the same however many outlets each has."""
    size, ran = Counter(SIDE[s["lean"]] for s in sources), Counter()
    for s in sources:
        ran[SIDE[s["lean"]]] += story["status"][s["id"]] == "covered"
    return sum(ran[side] / size[side] for side in size) / len(size)


LEGEND = legend()


def render(found, sources, watch, n_articles, now):
    """주요 뉴스 (nearly every outlet ran it), then what one side covered less, the newest, and the rest by 치우침."""
    groups = defaultdict(list)
    for s in found:
        r = reach(s, sources)
        groups["under" if s["under"] else "top" if r >= TOP else "new" if s["young"] else "main" if r > MAIN else None
               ].append(s)
    groups["top"].sort(key=lambda s: -s["start"])
    groups["under"].sort(key=lambda s: s["under"]["chance"])
    groups["new"].sort(key=lambda s: -s["start"])
    groups["main"].sort(key=lambda s: -abs(s.get("skew", 0)))
    names = "".join(f'<span class="{side}">{side}</span>' for side in SIDES)

    def part(text, note, rows):
        rows = [show(s, sources) for s in rows]
        return "" if not rows else (f'<section class="part"><div class="head"><h2>{text}</h2><div class="tally" aria-hidden="true">'
                         f'{names}</div></div>{f"<p class=soft>{note}</p>" if note else ""}{"".join(rows)}</section>')
    stories = (part("주요 뉴스", f"진보·중도·보수를 같은 무게로 쳐서, 매체 {len(sources)}곳 중 "
                    f"{round(TOP * len(sources))}곳 이상이 다룬 이야기입니다.", groups["top"])
               + part("한쪽이 덜 다룬 이야기", "", groups["under"])
               + part("방금 나온 이야기", f"첫 보도 뒤 {GRACE // HOUR}시간이 안 된 이야기입니다. 안 쓴 매체는 아직 가리지 않습니다.",
                      groups["new"])
               + part("한쪽으로 치우친 순", "치우침은 매체마다의 평소 보도량에 견줘 한쪽 매체들이 이 이야기를 얼마나 더 다뤘는지를 "
                      "0부터 100까지로 나타냅니다. 판단할 수 있는 매체가 적으면 0 쪽으로 줄여 잡습니다.", groups["main"]))
    shown = [s for k in ("top", "under", "new", "main") for s in groups[k]]
    latest = {src: (since, until) for src, since, until in sorted(watch, key=lambda w: w[2])}
    values = {
        "stamp": now, "updated": clock(now), "shown": SHOWN, "n_sources": len(sources), "n_articles": f"{n_articles:,}",
        "n_stories": len(shown),
        **{key: sum(s["under"]["side"] == side for s in groups["under"])
           for key, side in (("n_left", "진보"), ("n_right", "보수"))},
        "options": "".join(f'<option value="{e(s["id"])}">{e(s["name"])}</option>' for s in sources),
        "stories": stories,
        "watch": "".join(f'<tr><td>{e(s["name"])}<td>{s["lean"]}<td>{e(s["basis"])}<td>' + (
            "{}부터 {}까지".format(*map(clock, latest[s["id"]])) if s["id"] in latest else "수집 실패") for s in sources),
    }
    page = (ROOT / "page.html").read_text(encoding="utf-8")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(values[m[1]]), page)


def update(db, sources, out):
    ingest(db, sources)
    now = int(time.time())
    found = stories(db, sources, now)
    n = db.execute("SELECT count(*) FROM articles WHERE at > ?", (now - WINDOW,)).fetchone()[0]
    out.write_text(render(found, sources, db.execute("SELECT * FROM watch").fetchall(), n, now), encoding="utf-8")
    (out.parent / "stamp.js").write_text(f"stamp({now})")  # tells an open page that it is out of date
    print(f"{clock(now)}  {len(found)} stories, {sum(bool(s['under']) for s in found)} undercovered by one side -> {out}",
          flush=True)


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def update_code():
    """Replace this folder's program with the latest from GitHub. data/ is left alone, and so is a sources.csv
    the user has edited: the new one is then saved beside it as sources.csv.new."""
    archive = tarfile.open(fileobj=io.BytesIO(get(CODE, limit=50_000_000)), mode="r:*")
    changed, kept = [], False
    base = ROOT / "data" / "sources.base"  # fingerprint of sources.csv as it last came from GitHub
    for member in archive.getmembers():
        parts = Path(member.name).parts[1:]  # drop the "sagak-main/" the archive wraps everything in
        if not member.isfile() or not parts or ".." in parts or parts[0] == "data" or Path(member.name).is_absolute():
            continue
        new, target = archive.extractfile(member).read(), ROOT.joinpath(*parts)
        if (parts == ("sources.csv",) and target.exists() and target.read_bytes() != new and base.exists()
                and fingerprint(target) != base.read_text().strip()):
            target, kept = ROOT / "sources.csv.new", True  # edited here since: keep the edits
        if target.exists() and target.read_bytes() == new:
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        (temporary := target.with_name(target.name + ".part")).write_bytes(new)
        os.replace(temporary, target)  # never leave a half-written file behind
        changed.append(target.relative_to(ROOT).as_posix())
    if not kept and (ROOT / "data").exists():
        base.write_text(fingerprint(ROOT / "sources.csv"))
    print(f"Updated: {', '.join(changed)}" if changed else "Already up to date.")
    if kept:
        print("sources.csv was edited here, so it was kept. The new one is in sources.csv.new.")


def load_sources(path):
    """sources.csv -> the outlets that are on. A sources.csv from before the "opinion" column still loads."""
    with open(path, encoding="utf-8") as f:
        rows = csv.DictReader(f)
        sources = [s for s in rows if not s["id"].startswith("#")]  # "#" turns an outlet off
        columns = rows.fieldnames or []
    if bad := [s["id"] for s in sources if s["lean"] not in LEANS]:
        sys.exit(f"sources.csv: lean must be one of {', '.join(LEANS)}: {', '.join(bad)}")
    if "opinion" not in columns:
        print("sources.csv has no opinion column, so opinion pages are known by their labels only. "
              "The latest sources.csv (sources.csv.new after --update) has it.", file=sys.stderr)
    for s in sources:
        s["opinion"] = s.get("opinion") or ""
        try:
            re.compile(s["opinion"])
        except re.error as error:
            sys.exit(f"sources.csv: opinion for {s['id']} is not a valid regular expression: {error}")
    return sources


def main():
    args = argparse.ArgumentParser(description="Which Korean outlets covered a story, and which side covered it less.")
    args.add_argument("--watch", type=float, nargs="?", const=10, metavar="MINUTES",
                      help="keep running and update every MINUTES (default 10, at least 5)")
    args.add_argument("--open", action="store_true", help="open the page in your browser once it is built")
    args.add_argument("--update", action="store_true",
                      help="install the latest version from GitHub (keeps data/ and an edited sources.csv), then stop")
    options = args.parse_args()
    if options.update:
        return update_code()
    minutes = options.watch
    sources = load_sources(ROOT / "sources.csv")
    out = ROOT / "data" / "index.html"
    shutil.copytree(ROOT / "fonts", out.parent / "fonts", dirs_exist_ok=True)
    if not (base := out.parent / "sources.base").exists():  # sources.csv as installed, so --update can tell edits
        base.write_text(fingerprint(ROOT / "sources.csv"))
    db = open_db(ROOT / "data" / "sagak.db")
    update(db, sources, out)
    if options.open:
        webbrowser.open(out.resolve().as_uri())
    while minutes is not None:
        time.sleep(60 * max(minutes, 5))  # these are other people's servers
        update(db, sources, out)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
