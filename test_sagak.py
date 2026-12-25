import itertools
import math
import random
import sys
import time
import unittest
import unittest.mock
from collections import Counter
from datetime import datetime, timezone

import sagak
from sagak import HOUR

NOW = 1_800_000_000
SOURCES = [{"id": i, "name": i, "lean": lean, "basis": "", "feeds": ""} for lean, ids in
           {"진보": "L1 L2 L3 L4", "중도": "yna", "보수": "R1 R2 R3 R4"}.items() for i in ids.split()]
STORY = "서울북부지방법원장 사의 표명"
OTHER = ["프로야구 개막전 매진", "제주 감귤 수확 시작", "부산 지하철 노선 연장", "강릉 폭설 도로 통제"]


def item(n, title, at, text=""):
    return (f"https://example.com/{n}", title, text, at)


LEAN = {s["id"]: sagak.SIDE[s["lean"]] for s in SOURCES}


def arts(*rows):
    """(source, title[, minutes]) -> article dicts, published `minutes` (default: row number) after NOW - 10 h"""
    return [{"link": f"https://e.kr/{n}", "source": r[0], "title": r[1], "text": "",
             "at": NOW - 10 * HOUR + 60 * (r[2] if len(r) > 2 else n)} for n, r in enumerate(rows)]


class Parsing(unittest.TestCase):
    def test_every_date_format_seen_in_the_feeds(self):
        want = datetime(2026, 12, 16, 20, 0, 0, tzinfo=timezone.utc).timestamp()
        for s in ("Thu, 17 Dec 2026 05:00:00 +0900", "Thu, 17 Dec 2026 05:00:00 +09:00", "Thu,17 Dec 2026 05:00:00 +0900",
                  "Thu, 17 12 2026 05:00:00 +0900", "2026-12-17T05:00:00+09:00", "2026-12-17 05:00:00",
                  "2026-12-16T20:00:00.000Z", "Wed, 16 Dec 2026 20:00:00 +0000", "Wed, 16 Dec 2026 20:00:00 GMT"):
            self.assertEqual(sagak.when(s), want, s)
        for s in (None, "", "어제"):
            self.assertIsNone(sagak.when(s))

    def test_feed_items(self):
        xml = """<rss><channel>
          <item><title>탄핵 유감quot; 외치는 &lt;b&gt;판사들&lt;/b&gt;</title><link>https://a.kr/1?utm_source=x&amp;utm_medium=rss</link></item>
          <item><title>bad</title><link>javascript:alert(1)</link></item></channel></rss>""".encode()
        self.assertEqual(sagak.parse_feed(xml), (False, [("https://a.kr/1", '탄핵 유감" 외치는 판사들', "", None)]))

    def test_news_sitemap(self):
        xml = """<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
          xmlns:news="http://www.google.com/schemas/sitemap-news/0.9"><url><loc>https://a.kr/2/</loc><news:news>
          <news:publication><news:name>가</news:name></news:publication>
          <news:publication_date>2027-01-15T17:00:00+09:00</news:publication_date>
          <news:title>&lt;![CDATA[권익위 "회피 의무 없어"]]&gt;</news:title></news:news></url></urlset>""".encode()
        self.assertEqual(sagak.parse_feed(xml), (True, [("https://a.kr/2", '권익위 "회피 의무 없어"', "", NOW)]))


class Hanja(unittest.TestCase):
    def test_hanja_is_compared_as_hangul(self):
        h = sagak.hangul
        self.assertEqual(h("李대통령").split(), ["이", "대통령"])
        self.assertEqual(h("李대통령"), h("李대통령"))  # the lookalike 李 some outlets send
        self.assertEqual(h("韓美 정상").split(), ["한미", "정상"])  # a compound is read, never expanded
        self.assertEqual(h("北 미사일").split(), ["북", "북한", "미사일"])  # both ways Korean headlines write it
        self.assertEqual(h("軍 원로").split(), ["군", "원로"])
        self.assertEqual(h("전년比 40%").split(), ["전년", "비", "40%"])  # 比 is ambiguous: reading only
        self.assertEqual(h("曺탄핵", {"曺": "조희대"}).split(), ["조", "조희대", "탄핵"])
        self.assertEqual(h("曺尹 회동", {"曺": "조희대"}).split(), ["조윤", "회동"])
        self.assertEqual(h("시(詩)와 사색").split(), ["시(", "시", ")와", "사색"])
        self.assertIn("㪌", h("㪌"))  # not in the table: left as it is

    def test_a_surname_learns_who_it_means_from_the_texts(self):
        def said(*pairs):
            return [{"title": t, "text": x} for t, x in pairs]
        about = "조희대 대법원장의 탄핵소추안을 두고 여야가 맞섰다."
        three = said(("曺 탄핵 공방", about), ("與 '曺탄핵' 강행", "국회는 조희대 대법원장 탄핵을 표결한다."),
                     ("曺 측 답변서 제출", "조희대는 답변서를 냈다고 밝혔다. 조만간 심리가 열린다."))
        self.assertEqual(sagak.learn_names(three), {"曺": "조희대"})
        self.assertEqual(sagak.learn_names(three[:2]), {})  # too few to tell
        self.assertEqual(sagak.learn_names([a | {"text": ""} for a in three]), {})  # sitemap entries have no text
        split = said(*[("金여사 일정", f"{n} 여사가 일정을 소화했다고 대변인이 밝혔다.") for n in ("김혜경", "김혜경", "김건희", "김건희")])
        self.assertEqual(sagak.learn_names(split), {})  # the texts do not agree
        self.assertEqual(sagak.learn_names(said(*[("韓 임명 강행", "한준호 장관 임명을 두고 국회가 맞섰다.")] * 3)), {})
        self.assertEqual(sagak.learn_names(said(*[("曺尹 회동", about)] * 3)), {})  # a compound is not a surname
        byline = said(*[("曺 탄핵 표결 연기", "(서울=연합뉴스) 조다운 기자 = 대법원장 탄핵 표결이 미뤄졌다.")] * 3)
        self.assertEqual(sagak.learn_names(byline), {})  # the reporter's name is not who the headline is about
        pair = said(*[("曺 탄핵 표결 연기", "(광주·서울=연합뉴스) 조다운 정연솔 기자 = 대법원장 탄핵 표결이 미뤄졌다.")] * 3)
        self.assertEqual(sagak.learn_names(pair), {})  # bylines can name two or three reporters
        thin = said(*[("金 '曺탄핵' 사과 요구", f"{n} 앞에서 박지원 의원이 사과를 요구했다고 전해졌다.")
                      for n in ("김혜경 여사", "김혜경 여사", "김민석 총리")])
        self.assertEqual(sagak.learn_names(thin), {})  # two texts are too few to name anyone

    def test_every_surname_has_a_reading(self):
        self.assertLessEqual(sagak.SURNAMES, set(sagak.READ))  # learn_names would stop every update otherwise
        self.assertEqual(sagak.hangul("強행").split(), ["강", "행"])  # the form Korean headlines use

    def test_a_learned_name_puts_the_headline_in_its_story(self):
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        rows = [(i, "조희대 탄핵 비난 성명", "") for i in ("yna", "R1", "R2", "R3")]
        rows += [(i, "한동훈 탄핵 비난 성명", "") for i in ("L1", "L2", "L3", "L4")] + [("R4", "曺탄핵 비난 성명", "")]
        rows += [(i, "曺, 국회에 답변서 제출", "조희대 대법원장이 국회에 답변서를 제출했다.") for i in ("L1", "L2", "R1")]
        for n, (source, title, text) in enumerate(rows):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,1)", (f"https://e.kr/{n}", source, title, text, NOW - 10 * HOUR + n))
        for s in SOURCES:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 20 * HOUR, NOW))
        with unittest.mock.patch.object(sagak, "SHOWN", 4):
            status = {s["lead"]["title"]: s["status"]["R4"] for s in sagak.stories(db, SOURCES, NOW)}
        self.assertEqual(status, {"조희대 탄핵 비난 성명": "covered", "한동훈 탄핵 비난 성명": "absent"})

    def test_a_hanja_headline_counts_for_the_story_in_hangul(self):
        # R4 writes 北/美 where the others write 북한/미국; every other word is shared with a second story.
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        rows = [(i, "북한, 미국 비난 성명") for i in ("yna", "R1", "R2", "R3")]
        rows += [(i, "중국, 일본 비난 성명") for i in ("L1", "L2", "L3", "L4")] + [("R4", "北, 美 비난 성명")]
        for n, (source, title) in enumerate(rows):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,1)", (f"https://e.kr/{n}", source, title, "", NOW - 10 * HOUR + n))
        for s in SOURCES:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 20 * HOUR, NOW))
        with unittest.mock.patch.object(sagak, "SHOWN", 4):
            status = {s["lead"]["title"]: s["status"]["R4"] for s in sagak.stories(db, SOURCES, NOW)}
        self.assertEqual(status, {"북한, 미국 비난 성명": "covered", "중국, 일본 비난 성명": "absent"})


class Watching(unittest.TestCase):
    def setUp(self):
        self.db = sagak.open_db(":memory:")
        self.addCleanup(self.db.close)

    def spans(self):
        return self.db.execute("SELECT since, until FROM watch ORDER BY since").fetchall()

    def test_overlapping_fetches_join_and_gaps_split(self):
        sagak.store(self.db, "a", [(False, [item(1, "x", NOW - 5 * HOUR)])], True, NOW)
        sagak.store(self.db, "a", [(False, [item(2, "y", NOW - HOUR)])], True, NOW + 3 * HOUR)
        self.assertEqual(self.spans(), [(NOW - 5 * HOUR, NOW + 3 * HOUR)])
        sagak.store(self.db, "a", [(False, [item(3, "z", NOW + 9 * HOUR)])], True, NOW + 10 * HOUR)
        self.assertEqual(len(self.spans()), 2)

    def test_shallowest_feed_decides_and_failed_fetch_proves_nothing(self):
        feeds = [(False, [item(1, "x", NOW - 40 * HOUR)]), (False, [item(2, "y", NOW - 2 * HOUR)])]
        sagak.store(self.db, "a", feeds, False, NOW)
        self.assertEqual(self.spans(), [])
        sagak.store(self.db, "a", feeds, True, NOW)
        self.assertEqual(self.spans(), [(NOW - 2 * HOUR, NOW)])

    def test_sitemap_sets_the_reach_and_supplies_missing_dates(self):
        sagak.store(self.db, "a", [(False, [item(1, "x", None, "본문")]), (True, [item(1, "x", NOW - 30 * HOUR)])], True, NOW)
        self.assertEqual(self.spans(), [(NOW - 30 * HOUR, NOW)])
        self.assertEqual(self.db.execute("SELECT text, at, topical FROM articles").fetchall(), [("본문", NOW - 30 * HOUR, 1)])


class FactsOnly(unittest.TestCase):
    def test_opinion_is_known_by_its_label_or_the_outlets_address(self):
        o = sagak.opinion
        for title in ("[사설] 탄핵 정국의 출구", "탄핵 정국의 출구 [사설]", "[윤정호의 앵커칼럼] 출구",
                      "[국민만평-서민호 화백] 12월 22일", "[AD] 겨울 세일", "[기자의 눈] 거짓말 장관",
                      "86그룹과 선택적 침묵[오후여담]", "[여의춘추] 일할 권리", "K배당은 발상[포럼]", "고려대 [지평선]",
                      "與 입법[뉴스와 시각]", "권력의 윤리 [뉴스룸에서]", "빛의 공간[그림 에세이]", "호랑이들 [노원명 에세이]"):
            self.assertTrue(o(title), title)
        self.assertTrue(o("탄핵소추, 그 이후", "https://www.hani.co.kr/arti/opinion/column/1.html", r"/arti/(opinion|cartoon)/"))
        self.assertTrue(o("[광화문에서/이상헌]중도층", "https://www.donga.com/news/Opinion/article/all/1", r"/news/Opinion/"))
        self.assertFalse(o("벌써 일년 [포토에세이]", "https://www.hani.co.kr/arti/opinion/dica/1.html", r"/arti/opinion/"))
        for title, link in (("李대통령 지지율 29.3%", "https://www.chosun.com/politics/opinion-poll/2026/12/21/X"),
                            ("[뉴스광장 헤드라인] 탄핵 정국", "https://news.kbs.co.kr/news/view.do?ncd=1"),
                            ("[인터뷰] 조희대 대법원장", ""), ("사설 업체 직원 입건", ""), ("[르포] 한준호 사무소 앞", ""),
                            ("[포토에세이] 눈사람의 눈꽃단장", ""), ("벌써 일년 [포토에세이]", ""), ("[영상에세이] 청계천", ""),
                            ("[2026 영남미래포럼] 개막", "")):
            self.assertFalse(o(title, link), title)

    def test_opinion_is_never_stored_and_old_opinion_is_removed(self):
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        feeds = [(False, [item(1, "[칼럼] 탄핵의 정치학", NOW - 3 * HOUR), item(2, "탄핵 표결 연기", NOW - 2 * HOUR)]),
                 (True, [item(3, "[사설] 탄핵 정국의 출구", NOW - 30 * HOUR),
                         ("https://www.hani.co.kr/arti/opinion/column/4.html", "탄핵소추, 그 이후", "", NOW - HOUR)])]
        sagak.store(db, "hani", feeds, True, NOW, r"/arti/opinion/")
        self.assertEqual([t for (t,) in db.execute("SELECT title FROM articles")], ["탄핵 표결 연기"])
        self.assertEqual(db.execute("SELECT since FROM watch").fetchone()[0], NOW - 30 * HOUR)  # every listed item counts
        db.execute("INSERT INTO articles VALUES('https://e.kr/9','R1','[칼럼] 지난주 칼럼','',?,0)", (NOW,))
        db.execute("INSERT INTO articles VALUES('https://www.hani.co.kr/arti/opinion/column/8.html','hani','제목','',?,0)", (NOW,))
        self.assertEqual(sagak.forget_opinion(db, [{"id": "R1", "opinion": ""}, {"id": "hani", "opinion": r"/arti/opinion/"}]), 2)
        self.assertEqual(db.execute("SELECT count(*) FROM articles").fetchone()[0], 1)

    def test_sources_without_the_opinion_column_still_load(self):
        import tempfile, pathlib
        path = pathlib.Path(tempfile.mkdtemp()) / "sources.csv"
        path.write_text("id,name,lean,basis,feeds\nhani,한겨레,진보,[1],https://a.kr/rss\n#off,끈 곳,보수,,https://b.kr\n", encoding="utf-8")
        import io
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual([(s["id"], s["opinion"]) for s in sagak.load_sources(path)], [("hani", "")])
        self.assertIn("opinion", err.getvalue())  # says why 한겨레 etc. opinion pages now get through
        path.write_text("id,name,lean,basis,feeds,opinion\nhani,한겨레,진보,[1],https://a.kr/rss,/arti/(opinion\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            sagak.load_sources(path)  # a broken rule stops at the start, not in the middle of an update
        path.write_text("", encoding="utf-8")
        with unittest.mock.patch("sys.stderr", new_callable=io.StringIO):
            self.assertEqual(sagak.load_sources(path), [])
        self.assertEqual({s["id"]: s["opinion"] for s in sagak.load_sources(sagak.ROOT / "sources.csv")}["donga"], r"/news/Opinion/")


class Titles(unittest.TestCase):
    def test_labels_come_off_both_ends_only(self):
        b = sagak.bare
        self.assertEqual(b("[속보] 서울대 학생총회 개의"), "서울대 학생총회 개의")
        self.assertEqual(b("[단독][영상] 서울대 학생총회 개의(종합2보)"), "서울대 학생총회 개의")
        self.assertEqual(b('김민석 "소통 희망" [짤e몽땅]'), '김민석 "소통 희망"')
        self.assertEqual(b("<오후 8시 기준> 투표율 30%"), "투표율 30%")
        self.assertEqual(b("시(詩)와 사색"), "시(詩)와 사색")
        self.assertEqual(b("코스피 회복(0.5%)"), "코스피 회복(0.5%)")  # only known words in end parentheses
        self.assertEqual(b("[포토]"), "")
        self.assertEqual(b("선반 붕괴…2명 고립(종합 2보)"), "선반 붕괴…2명 고립")
        self.assertEqual(b("지역대학 소집 잇따라(전국종합)"), "지역대학 소집 잇따라")
        self.assertEqual(b("■ 12월 23일 (수) 경제 캘린더"), "12월 23일 (수) 경제 캘린더")
        self.assertEqual(b("[" + "가" * 28 + "] 제목"), "제목")  # as long as the labels opinion() reads

    def test_the_title_uses_words_every_side_used(self):
        plain = "김민석 총리, 대학생들에 만남 제안"
        rows = [(i, plain) for i in ("L1", "L2", "yna", "R1", "R2")] + [("R3", "몸 낮춘 김민석, 대학생들에 백기", 99)]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["title"], plain)
        self.assertEqual(sagak.pick_title(arts(*[r for r in rows if r[0] != "yna"]), LEAN)["title"], plain)
        use = {"L1": {"백기": 1.0}, "L2": {}, "R1": {"백기": 1.0}}
        self.assertEqual(sagak.shared(use, LEAN, "백기"), 0.5)
        self.assertEqual(sagak.shared(use, LEAN, "백기", skip="L1"), 0)  # a headline doesn't vouch for itself

    def test_a_headline_missing_the_key_fact_loses(self):
        full = "서울대 학생총회 탄핵 규탄 결의안 가결"
        rows = [(i, full) for i in ("L1", "L2", "L3", "yna", "R1", "R2", "R3")] + [(i, "부산대 학생총회 탄핵 규탄", 99) for i in ("L4", "R4")]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["title"], full)

    def test_the_newest_of_the_near_best_wins(self):
        early, late = "서울대 학생총회 개의…탄핵 규탄 결의 논의", "서울대 학생총회 탄핵 규탄 결의 가결"
        rows = [(i, early, 1) for i in ("L1", "L2", "yna", "R1", "R2", "R3")] + [(i, late, 60) for i in ("L3", "L4", "yna", "R4")]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["title"], late)

    def test_a_side_with_more_outlets_gets_no_more_tries_at_being_newest(self):
        plain, later = "서울대 학생총회 탄핵 규탄 결의안 가결", "서울대 학생총회 끝내 탄핵 규탄 결의안 가결"
        rows = [(i, plain, 1) for i in ("L1", "L2", "L3", "L4", "yna", "R1")] + [(i, later, 30) for i in ("R2", "R3", "R4")]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["title"], plain)  # only 보수 ran the newer wording

    def test_a_side_with_one_outlet_does_not_choose_for_everyone(self):
        plain, own = "김민석 총리, 대학생들에 만남 제안", "김민석, 대학생과 만남 추진"
        rows = [(i, plain) for i in ("L1", "L2", "L3", "L4", "yna")] + [("R1", own, 99)]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["title"], plain)
        self.assertEqual(sagak.shared({"L1": {"총리": 1.0}, "L2": {"총리": 1.0}, "R1": {}}, LEAN, "총리"), 1.0)

    def test_hanja_loses_only_an_exact_tie(self):
        rows = [("L1", "權 의원 사퇴", 5), ("L2", "권 의원 사퇴", 1), ("R1", "권 의원 사퇴", 5), ("R2", "권 의원 사퇴", 1), ("yna", "권 의원 사퇴", 1)]
        self.assertEqual(sagak.pick_title(arts(*rows), LEAN)["source"], "R1")

    def test_no_title_twice(self):
        rows = [(i, "서울대 학생총회 탄핵 규탄 가결") for i in ("L1", "yna", "R1")] + [(i, "서울대 학생총회 가결") for i in ("L2", "R2")]
        a = arts(*rows)
        first = sagak.pick_title(a, LEAN)
        second = sagak.pick_title(a, LEAN, used={sagak.bare(first["title"])})
        self.assertNotEqual(sagak.bare(second["title"]), sagak.bare(first["title"]))
        self.assertIn(sagak.pick_title(a, LEAN, used={sagak.bare(x["title"]) for x in a}), a)  # none left: still one

    def test_an_outlet_running_many_headlines_counts_once(self):
        rows = [("R1", "서울대 총회 들불")] + [("R1", f"서울대 총회 소식 {n}") for n in range(9)] + [("L1", "서울대 총회")]
        use = sagak.usage(arts(*rows))
        self.assertAlmostEqual(use["R1"]["들불"], 0.1)
        self.assertAlmostEqual(use["R1"]["서울"], 1.0)
        self.assertIn('"소통', sagak.pieces('김민석 "소통 희망"'))

    def test_each_side_shows_the_words_only_it_added(self):
        rows = [("L1", "김민석, 학생들 만나 소통…경청하겠다"), ("yna", "몸 낮춘 김민석, 학생들 만나 소통"),
                ("R1", "김민석 학생들 만나 소통…선긋기에"), ("R2", "김민석 학생들 만나 소통 2714명")]
        rows += [(i, "김민석 학생들 만나 소통") for i in ("L2", "L3", "L4", "R3", "R4")]
        added = sagak.added_words(arts(*rows), LEAN)
        self.assertEqual({side: [w for w, _ in ws] for side, ws in added.items()},
                         {"진보": ["경청하겠다"], "중도": ["낮춘"], "보수": ["선긋기"]})
        self.assertEqual(added["보수"][0][1], ["R1"])
        self.assertEqual(sagak.added_words(arts(*[r for r in rows if r[0] != "yna"]), LEAN)["중도"], [])
        rows[2] = ("R1", "김민석 학생들 만나 소통…曺탄핵")
        self.assertEqual(sagak.added_words(arts(*rows), LEAN)["보수"], [("曺탄핵", ["R1"])])  # shown as published

    def test_filler_words_and_outlet_names_are_not_added_words(self):
        rows = [("L1", "김민석 오늘 학생들 만나 소통…YTN 경청하겠다")]
        rows += [(i, "김민석 학생들 만나 소통") for i in ("L2", "L3", "yna", "R1", "R2", "R3")]
        self.assertEqual(sagak.added_words(arts(*rows), LEAN, outlets=["YTN"])["진보"], [("경청하겠다", ["L1"])])

    def test_a_word_two_outlets_share_is_added_only_where_others_are_few(self):
        rows = [(i, "김민석 학생들 만나 소통 백기") for i in ("R1", "R2")] + [(i, "김민석 학생들 만나 소통") for i in
                                                                    ("L1", "L2", "L3", "L4", "yna", "R3", "R4")]
        self.assertEqual(sagak.added_words(arts(*rows), LEAN)["보수"], [("백기", ["R1", "R2"])])  # 1 of 8 others
        rows += [("L1", "김민석 백기")]
        self.assertEqual(sagak.added_words(arts(*rows), LEAN)["보수"], [])  # now 2 of 8 others: not rare

    def test_a_merged_card_is_rebuilt_from_both(self):
        watch = [(s["id"], NOW - 20 * HOUR, NOW) for s in SOURCES]
        rows = arts(*[(i, "서울대 학생총회 탄핵 규탄 결의안 가결", n) for n, i in
                      enumerate(("L3", "L1", "L2", "yna", "R1", "R2", "R3", "L3", "L2", "R4"))])
        a = sagak.card(rows[:7], set(), LEAN, watch, NOW)                          # L3 first, yna only here
        b = sagak.card(rows[1:3] + rows[4:], {"L4"}, LEAN, watch, NOW)  # R4 only here; L4 similar
        out = sagak.join_same([a, b], lambda s: sagak.pick_title(s["articles"], LEAN),
                              lambda arts, near: sagak.card(arts, near, LEAN, watch, NOW))
        self.assertEqual(len(out), 1)
        self.assertLess(a["start"], b["start"])
        self.assertEqual(out[0]["start"], a["start"])
        self.assertEqual({i: out[0]["status"][i] for i in ("yna", "R4", "L4")}, {"yna": "covered", "R4": "covered", "L4": "similar"})
        self.assertEqual(len(out[0]["articles"]), 10)

    def test_cards_that_would_show_the_same_title_become_one(self):
        def story(links, title, near=()):
            return {"articles": [{"link": c, "title": title} for c in links], "near": set(near)}
        a, b = story("123456", "가결", ["L1"]), story("456789", "[속보] 가결", ["R1"])  # 3 of 6 shared
        c, d = story("6wxyzv", "가결"), story("54321", "다른 제목")                    # 1 of 6; a different title
        out = sagak.join_same([a, b, c, d], lambda s: s["articles"][0], lambda arts, near: {"articles": arts, "near": near})
        self.assertEqual(sorted(len(s["articles"]) for s in out), [5, 6, 9])
        self.assertIn({"L1", "R1"}, [s["near"] for s in out])


class Alike(unittest.TestCase):
    def join(self, scores, *cards):
        """`scores` = {the two cards' links: similarity}; -> the links on each card left"""
        found = [{"articles": [{"link": c} for c in links], "near": {links[0]}} for links in cards]
        links = lambda s: "".join(sorted(a["link"] for a in s["articles"]))
        out = sagak.join_alike(found, lambda a, b: scores.get(frozenset((links(a), links(b))), 0),
                               lambda arts, near: {"articles": arts, "near": near})
        return sorted(links(s) for s in out), out

    def test_alike_cards_that_share_an_article_become_one(self):
        left, out = self.join({frozenset(("abc", "cde")): sagak.ALIKE, frozenset(("cde", "exy")): sagak.ALIKE - 0.01},
                              "abc", "cde", "exy")
        self.assertEqual(left, ["abcde", "exy"])
        self.assertIn({"a", "c"}, [s["near"] for s in out])

    def test_alike_cards_with_no_article_in_common_stay_apart(self):
        self.assertEqual(self.join({frozenset(("ab", "cd")): 1}, "ab", "cd")[0], ["ab", "cd"])

    def test_a_merged_card_is_compared_afresh(self):
        close, closer = sagak.ALIKE, sagak.ALIKE + 0.1
        chain = {frozenset(("ab", "bc")): closer, frozenset(("bc", "cd")): close}
        self.assertEqual(self.join(chain, "ab", "bc", "cd")[0], ["abc", "cd"])  # ab-cd were never alike
        self.assertEqual(self.join(chain | {frozenset(("abc", "cd")): close}, "ab", "bc", "cd")[0], ["abcd"])


class Twins(unittest.TestCase):
    def story(self, start, **status):
        return {"start": start, "status": status}

    def test_running_the_same_event_on_another_card_is_not_silence(self):
        a = self.story(0, L1="covered", L2="absent", R1="absent", R2="absent")
        b = self.story(HOUR, L1="absent", L2="unknown", R1="covered", R2="absent")
        sagak.excuse_twins([a, b], lambda *_: sagak.TWIN)
        self.assertEqual(a["status"], {"L1": "covered", "L2": "absent", "R1": "similar", "R2": "absent"})
        self.assertEqual(b["status"], {"L1": "similar", "L2": "unknown", "R1": "covered", "R2": "absent"})

    def test_unlike_or_later_cards_excuse_nobody(self):
        for start, similarity in ((HOUR, sagak.TWIN - 0.01), (sagak.GRACE + 1, 1)):
            a, b = self.story(0, L1="covered", R1="absent"), self.story(start, L1="absent", R1="covered")
            sagak.excuse_twins([a, b], lambda *_: similarity)
            self.assertEqual((a["status"]["R1"], b["status"]["L1"]), ("absent", "absent"))

    def test_cards_are_compared_by_all_their_articles(self):
        def card(*links):
            return {"articles": [{"link": c} for c in links]}
        vec_of = {"a": {"x": 1.0}, "b": {"y": 1.0}, "c": {"z": 1.0}}
        self.assertAlmostEqual(sagak.alike(card("a", "b"), card("a", "b"), vec_of), 1)
        self.assertAlmostEqual(sagak.alike(card("a", "b"), card("a"), vec_of), math.sqrt(0.5))
        self.assertEqual(sagak.alike(card("a"), card("c"), vec_of), 0)


class Seen(unittest.TestCase):
    def test_an_article_seen_again_gets_its_summary_and_new_headline(self):
        db = sagak.open_db(":memory:")
        def see(title, text, sitemap):
            sagak.store(db, "L1", [(sitemap, [("https://e.kr/1", title, text, NOW)])], True, NOW)
            return db.execute("SELECT title, text, topical FROM articles").fetchall()
        self.assertEqual(see("논의", "", True), [("논의", "", 0)])
        self.assertEqual(see("가결", "본회의에서 가결됐다", False), [("가결", "본회의에서 가결됐다", 1)])
        self.assertEqual(see("가결", "", True), [("가결", "본회의에서 가결됐다", 1)])  # a sitemap has no summary to give


class Undercovered(unittest.TestCase):
    def day(self, left=6, right=8, rates=None, stories=150, seed=1, slant=()):
        """A simulated day. Outlets run stories by habit and story size; `slant` = {story: side that skips it}."""
        rng = random.Random(seed)
        lean = {f"L{n}": "진보" for n in range(left)} | {f"R{n}": "보수" for n in range(right)} | {"yna": "중도"}
        rates = rates or {}
        found = []
        for n in range(stories):
            size = rng.uniform(-2, 2)
            status = {}
            for i in lean:
                odds = math.exp(size) * rates.get(i, 0.6) * (0.02 if dict(slant).get(n) == lean[i] else 1)
                status[i] = "covered" if rng.random() < odds / (1 + odds) else "absent"
            found.append({"status": status, "watched": set(lean)})
        sagak.mark_undercovered(found, lean)
        return found, lean

    def test_skew_points_to_the_side_that_ran_it_more_and_needs_evidence(self):
        five = [1.0] * 5
        self.assertGreater(sagak.skew(five, five, 5, 0), 50)      # all five that ran it were 보수
        self.assertEqual(sagak.skew(five, five, 5, 0), -sagak.skew(five, five, 5, 5))
        self.assertEqual(sagak.skew(five, five, 4, 2), 0)         # an even split
        self.assertEqual(sagak.skew([], five, 3, 0), 0)           # no 진보 outlet to judge: no evidence
        self.assertLess(sagak.skew([1.0], [1.0], 1, 0), sagak.skew(five, five, 5, 0))  # 1 outlet says less than 10
        # An outlet that rarely runs anything says little by skipping it.
        self.assertLess(sagak.skew([0.05] * 5, five, 5, 0), sagak.skew(five, five, 5, 0))

    def test_lean_tiers_count_on_their_side(self):
        sources = [s | {"lean": {"L1": "중도진보", "R1": "중도보수"}.get(s["id"], s["lean"])} for s in SOURCES]
        status = {s["id"]: "covered" if s["id"] in ("L1", "R1", "R2") else "absent" for s in SOURCES}
        story = {"status": status}
        self.assertEqual(sagak.tally(story, sources), [("진보", 1, 4), ("중도", 0, 1), ("보수", 2, 4)])

    def test_ways_counts_every_combination(self):
        w = [0.2, 0.5, 1.5, 3]
        for k, total in enumerate(sagak.ways(w)):
            self.assertAlmostEqual(total, sum(math.prod(c) for c in itertools.combinations(w, k)))

    def test_fitted_strengths_reproduce_what_each_outlet_ran(self):
        found, lean = self.day(rates={"L0": 3, "L1": 0.1, "R0": 2})
        games = [{i: v == "covered" for i, v in s["status"].items()} for s in found]
        weight = sagak.strengths(games)
        for i in lean:
            expected = 0
            for g in games:
                n = sum(g.values())
                others = sagak.ways(weight[k] for k in g if k != i)
                expected += n and weight[i] * others[n - 1] / sagak.ways(weight.values())[n]
            self.assertAlmostEqual(expected, sum(g[i] for g in games), delta=0.5)

    def test_both_sides_are_flagged_by_luck_equally_often(self):
        # Three active outlets against ten: with no slant at all, neither side may collect more flags.
        rates = {f"R{n}": 0.2 + 0.1 * n for n in range(10)} | {"L0": 1, "L1": 0.3}
        flags = Counter(s["under"]["side"] for seed in range(30)
                        for s in self.day(left=3, right=10, rates=rates, stories=100, seed=seed)[0] if s["under"])
        budget = 30 * 100 * sagak.FLUKES  # 18 flags per side
        self.assertLess(flags["진보"], budget * 1.5)
        self.assertLess(flags["보수"], budget * 1.5)
        self.assertLess(abs(flags["진보"] - flags["보수"]), budget)

    def test_planted_slant_is_found_on_either_side(self):
        for side in ("진보", "보수"):
            found, _ = self.day(left=9, right=9, rates={}, slant={n: side for n in range(0, 150, 10)})
            marked = [n for n, s in enumerate(found) if s["under"] and s["under"]["side"] == side]
            self.assertGreaterEqual(sum(n % 10 == 0 for n in marked), 2, side)
            self.assertGreater(sum(n % 10 == 0 for n in marked), len(marked) / 2, side)

    def test_an_outlet_watched_too_late_can_clear_a_side_but_not_mark_it(self):
        lean = {i: "진보" if i[0] == "L" else "보수" for i in ("L1", "L2", "L3", "R1", "R2", "R3")}
        status = dict.fromkeys(("R1", "R2", "R3"), "covered") | dict.fromkeys(("L1", "L2"), "absent")
        seen = []
        for last in ("unknown", "covered"):  # L3 is never in "watched"
            found = [{"status": status | {"L3": last}, "watched": set(status)}]
            with unittest.mock.patch.object(sagak, "FLUKES", 9):
                sagak.mark_undercovered(found, lean)
            seen.append(found[0]["under"])
        self.assertEqual([(u["side"], u["ran"], u["of"]) for u in seen], [("진보", 0, 2), ("진보", 1, 3)])
        self.assertGreater(seen[1]["chance"], seen[0]["chance"])

    def found(self, left_watched=True, extra=(), age=10 * HOUR, shown=5):
        """The test story is run by 5 outlets (yna, R1-R4), first reported `age` ago."""
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        rows = [(s["id"], OTHER[n] if s["lean"] == "진보" else STORY, s["lean"] != "보수") for n, s in enumerate(SOURCES)]
        rows += [("R1", STORY, True), *extra]
        for n, (source, title, topical) in enumerate(rows):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,?)",
                       (f"https://e.kr/{n}", source, title, "", NOW - age + n, topical))
        for s in SOURCES:
            if left_watched or s["lean"] != "진보":
                db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 20 * HOUR, NOW))
        with unittest.mock.patch.object(sagak, "SHOWN", shown):
            return sagak.stories(db, SOURCES, NOW), db

    def run_day(self, left_watched=True, extra=()):
        (story,), db = self.found(left_watched, extra)
        return story, db

    def test_off_topic_items_never_make_a_story(self):
        weather = [(i, "[날씨] 내일 전국 비·눈…강원 산지 대설", True) for i in ("yna", "R2", "R3", "L1", "L2", "L3")]
        obituaries = [(i, "[부고] 홍길동씨 별세 외", True) for i in ("yna", "R2", "R3", "L1", "L2", "L3")]
        self.assertEqual([s["lead"]["title"] for s in self.found(extra=weather + obituaries)[0]], [STORY])

    def test_a_different_story_on_the_same_topic_is_not_similar(self):
        # L1 only ran a rally story whose text mentions the resignation: related, but not the same event.
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        about = "탄핵 소추에 반발한 서울북부지방법원장이 사의를 표명했다. 법원 내부가 술렁이고 있다."
        rows = [(i, STORY, about) for i in ("yna", "R1", "R2", "R3", "R4")]
        rows += [("L1", "주말 광화문 집회에 수만 명", "주말 광화문 집회에 수만 명이 모였다. 탄핵 소추에 반발한 목소리도 나왔다")]
        rows += [(f"L{n}", OTHER[n - 2], "") for n in (2, 3, 4)]
        for n, (source, title, text) in enumerate(rows):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,1)", (f"https://e.kr/{n}", source, title, text, NOW - 10 * HOUR + n))
        for s in SOURCES:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 20 * HOUR, NOW))
        seen = []
        for headline in (0, sagak.HEADLINE):
            with unittest.mock.patch.object(sagak, "HEADLINE", headline), unittest.mock.patch.object(sagak, "SHOWN", 5):
                (story,) = sagak.stories(db, SOURCES, NOW)
            seen.append(story["status"]["L1"])
        self.assertEqual(seen, ["similar", "absent"])

    def test_a_story_needs_enough_outlets_new_or_old(self):
        self.assertEqual(len(self.found(shown=6)[0]), 0)
        self.assertEqual(len(self.found(shown=6, age=2 * HOUR)[0]), 0)
        self.assertEqual(len(self.found(shown=5, age=2 * HOUR)[0]), 1)

    def test_sections(self):
        story, db = self.run_day()  # 진보 0/4, 중도 1/1, 보수 4/4: more than half, sides weighing the same
        everyone = story | {"status": dict.fromkeys(story["status"], "covered")}
        thin = story | {"status": story["status"] | {"R1": "absent", "R2": "absent", "R3": "absent"}}
        flagged = thin | {"under": {"side": "보수", "ran": 1, "of": 4, "expected": 2.5, "chance": 0.01}}
        stories = [s | {"lead": s["lead"] | {"title": t}} for s, t in
                   ((story, "〔절반〕"), (everyone, "〔모두〕"), (thin, "〔얇음〕"), (flagged, "〔덜다룸〕"))]
        page = sagak.render(stories, SOURCES, db.execute("SELECT * FROM watch").fetchall(), 9, NOW)
        self.assertLess(page.index("주요 뉴스"), page.index("〔모두〕"))
        self.assertLess(page.index("〔모두〕"), page.index("〔덜다룸〕"))
        self.assertLess(page.index("〔덜다룸〕"), page.index("〔절반〕"))
        self.assertNotIn("〔얇음〕", page)  # 중도 1/1 and 보수 1/4 is not more than half
        self.assertIn("전체 <b>3</b>", page)
        self.assertEqual(page.count('class="zoom"'), 3)  # every story has its big chart, inside the row
        self.assertNotIn("<details open", page)           # and none is opened until clicked

    def test_status_from_database(self):
        for left_watched, want in ((True, "absent"), (False, "unknown")):
            status = self.run_day(left_watched)[0]["status"]
            # R2 is known only from its whole-site sitemap and still counts.
            self.assertEqual((status["L1"], status["R1"], status["R2"]), (want, "covered", "covered"))

    def test_sitemap_articles_never_start_a_story(self):
        sports = [(i, "한국시리즈 7차전 우승 확정", False) for i in ("R1", "R2", "R3", "L1")]
        self.assertEqual(self.run_day(extra=sports)[0]["lead"]["title"], STORY)

    def test_wire_copy_is_marked(self):
        a = {"source": "R1", "title": "[속보] " + STORY}
        self.assertTrue(sagak.copies_wire(a, [{"source": "yna", "title": STORY + "(종합)"}]))
        self.assertFalse(sagak.copies_wire(a, [{"source": "R2", "title": STORY}]))

    def test_every_outlet_gets_its_own_seat_inside_its_block(self):
        for sizes in ([4, 1, 4], [9, 8, 12], [20, 20, 20], [4, 3, 7, 4, 7], [4, 4, 7, 4, 7]):
            blocks = sagak.seats(sizes)
            self.assertEqual([len(places) for places, _, _ in blocks], sizes)
            spots = [(r * math.cos(a), r * math.sin(a)) for places, _, _ in blocks for a, r in places]
            self.assertGreater(min(math.dist(p, q) for p, q in itertools.combinations(spots, 2)), 0.05)
            self.assertAlmostEqual(blocks[-1][2], 0)
            for places, left, right in blocks:
                self.assertTrue(all(left >= a >= right - 1e-9 for a, _ in places))

    def test_crawl_delay_is_kept_and_a_bad_reply_is_only_an_error(self):
        site = {"https://slow.kr/robots.txt": b"User-agent: *\nCrawl-delay: 3600", "https://slow.kr/rss": b"not xml"}
        with unittest.mock.patch.object(sagak, "get", site.__getitem__):
            sagak.robots.cache_clear()
            source = {"feeds": "https://slow.kr/rss"}
            self.assertEqual(sagak.fetch(source, asked=time.time() - 600), (None, None))
            feeds, error = sagak.fetch(source, asked=time.time() - 3700)
        self.assertEqual(feeds, [])
        self.assertIn("ParseError", error)

    def test_windows_fetches_a_missing_root_certificate_then_retries(self):
        import io, ssl, urllib.error, urllib.request
        contexts, fresh = [], ssl.create_default_context()  # stands in for the Windows store, read again

        def urlopen(request, timeout, context=None):
            contexts.append(context)
            if context is None:  # the store Python loaded first lacks the root
                raise urllib.error.URLError(ssl.SSLCertVerificationError("unable to get local issuer certificate"))
            reply = io.BytesIO(b"<rss/>")
            reply.headers = {}
            return reply
        for platform, curl_runs in (("win32", 1), ("darwin", 0)):
            sagak.fetch_windows_root.cache_clear()
            contexts.clear()
            with unittest.mock.patch.object(sys, "platform", platform), \
                    unittest.mock.patch.object(urllib.request, "urlopen", urlopen), \
                    unittest.mock.patch.object(sagak.subprocess, "run") as run, \
                    unittest.mock.patch.object(ssl, "create_default_context", return_value=fresh):
                if curl_runs:
                    self.assertEqual(sagak.get("https://www.kmib.co.kr/rss/data/kmibPolRss.xml"), b"<rss/>")
                    self.assertEqual(sagak.get("https://www.kmib.co.kr/rss/data/kmibSocRss.xml"), b"<rss/>")
                    self.assertIs(contexts[1], fresh)  # retried with the store read again
                else:
                    with self.assertRaises(urllib.error.URLError):
                        sagak.get("https://www.kmib.co.kr/rss/data/kmibPolRss.xml")
            self.assertEqual(run.call_count, curl_runs)  # once per site, and only on Windows
            if curl_runs:
                self.assertIn("https://www.kmib.co.kr/robots.txt", run.call_args[0][0])
                self.assertEqual(run.call_args[0][0][0], "curl.exe")

    def test_update_replaces_the_program_and_keeps_data_and_edited_labels(self):
        import contextlib, hashlib, io, tarfile, tempfile
        from pathlib import Path

        def archive(files):
            buf = io.BytesIO()
            with tarfile.open(fileobj=buf, mode="w:gz") as tar:
                for name, body in files.items():
                    info = tarfile.TarInfo("sagak-main/" + name)
                    info.size = len(body)
                    tar.addfile(info, io.BytesIO(body))
            return buf.getvalue()
        latest = archive({"sagak.py": b"new", "sources.csv": b"labels v2", "fonts/a.woff2": b"font",
                          "../escape": b"no", "data/sagak.db": b"no"})

        def run(root):
            out = io.StringIO()
            with unittest.mock.patch.object(sagak, "ROOT", root), \
                    unittest.mock.patch.object(sagak, "get", return_value=latest), contextlib.redirect_stdout(out):
                sagak.update_code()
            return out.getvalue()
        for edited in (False, True):
            with tempfile.TemporaryDirectory() as folder:
                root = Path(folder) / "sagak-main"
                (root / "data").mkdir(parents=True)
                (root / "sagak.py").write_bytes(b"old")
                (root / "data" / "sagak.db").write_bytes(b"articles")
                (root / "data" / "sources.base").write_text(hashlib.sha256(b"labels v1").hexdigest())
                (root / "sources.csv").write_bytes(b"my labels" if edited else b"labels v1")
                said = run(root)
                self.assertEqual((root / "sagak.py").read_bytes(), b"new")
                self.assertEqual((root / "fonts" / "a.woff2").read_bytes(), b"font")
                self.assertEqual((root / "data" / "sagak.db").read_bytes(), b"articles")  # data/ is never touched
                self.assertFalse((Path(folder) / "escape").exists())
                if edited:
                    self.assertEqual((root / "sources.csv").read_bytes(), b"my labels")
                    self.assertEqual((root / "sources.csv.new").read_bytes(), b"labels v2")
                    self.assertIn("Updated: sagak.py, sources.csv.new, fonts/a.woff2", said)
                    again = run(root)  # nothing new upstream: say so, and still point at the waiting file
                    self.assertTrue(again.startswith("Already up to date."))
                    self.assertIn("sources.csv.new", again)
                else:
                    self.assertEqual((root / "sources.csv").read_bytes(), b"labels v2")
                    self.assertFalse((root / "sources.csv.new").exists())
                    self.assertEqual(run(root).strip(), "Already up to date.")
                self.assertFalse(list(root.rglob("*.part")))

    def test_robots_longest_rule_wins(self):
        def ok(text, url):
            return sagak.Robots(text).allowed(url)
        dailian = "User-Agent: *\nDisallow: / \nAllow : /sitemap/\nCrawl-delay: 3600"  # 데일리안's, as served
        self.assertTrue(ok(dailian, "https://center.dailian.co.kr/sitemap/newssitemap.xml"))
        self.assertFalse(ok(dailian, "https://center.dailian.co.kr/news/view/1"))
        self.assertEqual(sagak.Robots(dailian).delay, 3600)
        self.assertTrue(ok("User-agent: *\nDisallow: /a\nAllow: /a", "https://x.kr/a/1"))  # a tie goes to allow
        self.assertFalse(ok("User-agent: *\nAllow: /\nDisallow: /rss/", "https://x.kr/rss/p.xml"))
        self.assertFalse(ok("User-agent: sagak\nDisallow: /\n\nUser-agent: *\nAllow: /", "https://x.kr/"))
        self.assertTrue(ok("User-agent: Bingbot\nUser-agent: Yandex\nDisallow: /\n\nUser-agent: *\nDisallow: /login", "https://x.kr/"))
        self.assertFalse(ok("User-agent: *\nDisallow: /*.xml$", "https://x.kr/feed.xml"))
        self.assertTrue(ok("User-agent: *\nDisallow: /*.xml$", "https://x.kr/feed.xml?page=2"))
        self.assertTrue(ok("User-agent: *\nDisallow: /", "https://x.kr/robots.txt"))
        self.assertTrue(ok("", "https://x.kr/anything"))

    def test_open_shows_the_page_after_the_first_update(self):
        with unittest.mock.patch.object(sys, "argv", ["sagak.py", "--open"]), \
                unittest.mock.patch.object(sagak, "update") as update, \
                unittest.mock.patch.object(sagak, "open_db", return_value=None), \
                unittest.mock.patch.object(sagak.webbrowser, "open") as browser:
            sagak.main()
        update.assert_called_once()
        browser.assert_called_once()
        self.assertTrue(browser.call_args[0][0].startswith("file://"))
        self.assertTrue(browser.call_args[0][0].endswith("/data/index.html"))

    def test_a_skipped_visit_leaves_the_watched_span_alone(self):
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        db.execute("INSERT INTO watch VALUES('a', 1, 2)")
        with unittest.mock.patch.object(sagak, "fetch", lambda source, asked: (None, None)):
            sagak.ingest(db, [{"id": "a", "name": "a"}])
        self.assertEqual(db.execute("SELECT * FROM watch").fetchall(), [("a", 1, 2)])
        self.assertEqual(db.execute("SELECT * FROM asked").fetchall(), [])

    def test_a_young_story_shows_no_verdict(self):
        story, db = self.run_day()
        pages = []
        for young in (False, True):
            story["young"] = young
            pages.append(sagak.render([story, story], SOURCES, db.execute("SELECT * FROM watch").fetchall(), 9, NOW))
        ran, known = sagak.tally(story, SOURCES)[2][1:]
        self.assertIn(f"<b>{ran}</b>/{known}", pages[0])
        self.assertIn(f"<b>{ran}</b></span>", pages[1])
        self.assertNotIn(f"<b>{ran}</b>/", pages[1])

    def test_the_list_is_sorted_by_skew(self):
        story, db = self.run_day()
        stories = [story | {"under": None, "skew": k, "lead": story["lead"] | {"title": f"이야기 {k}"}} for k in (10, -60, 30)]
        page = sagak.render(stories, SOURCES, db.execute("SELECT * FROM watch").fetchall(), 9, NOW)
        rest = page.split("한쪽으로 치우친 순")[1]
        self.assertLess(rest.index("이야기 30"), rest.index("이야기 10"))
        self.assertIn("진보 쪽 60", page)

    def test_page_escapes_feed_text(self):
        story, db = self.run_day()
        story["lead"]["title"] = "제목 <script>alert(1)</script> 끝"
        story["under"] = {"side": "진보", "ran": 0, "of": 4, "expected": 2.1, "chance": 0.04}
        page = sagak.render([story], SOURCES, db.execute("SELECT * FROM watch").fetchall(), 9, NOW)
        self.assertNotIn("<script>alert", page)
        self.assertNotIn("{{", page)
        self.assertIn("진보 매체가 덜 다룬 <b>1</b>", page)
        self.assertIn("진보 매체 4곳 가운데 한 곳도 쓰지 않았습니다. 평소 보도량대로라면 2.1곳", page)

    def test_card_title_has_no_label_and_names_its_outlet(self):
        story, db = self.run_day()
        watch = db.execute("SELECT * FROM watch").fetchall()
        story["lead"] = story["lead"] | {"title": "[속보] 서울북부지방법원장 사의 표명(종합)", "source": "yna"}
        page = sagak.render([story], SOURCES, watch, 9, NOW)
        self.assertIn("<h3>서울북부지방법원장 사의 표명</h3>", page)
        self.assertIn("제목: yna", page)
        story["lead"]["title"] = "[포토]"
        self.assertIn("<h3>[포토]</h3>", sagak.render([story], SOURCES, watch, 9, NOW))  # nothing left: as published

    def test_card_lists_the_words_each_side_added(self):
        story, db = self.run_day()
        story["added"] = {"진보": [("경청하겠다", ["L1"])], "중도": [], "보수": [("선긋기", ["R1"]), ("부족", ["R2", "R3"])]}
        page = sagak.render([story], SOURCES, db.execute("SELECT * FROM watch").fetchall(), 9, NOW)
        self.assertIn('덧붙인 말 <b class="진보">진보</b> 경청하겠다 · <b class="중도">중도</b> – · '
                      '<b class="보수">보수</b> 선긋기, 부족</p>', page)
        self.assertIn('<dt>덧붙인 말</dt><dd class="soft">선긋기 (R1), 부족 (R2, R3)</dd>', page)
        self.assertEqual(page.count("<dt>덧붙인 말</dt>"), 2)  # 중도 added nothing: no empty entry

    def test_clean_link_preserves_query_and_pressian_ref(self):
        self.assertEqual(sagak.clean_link("https://a.kr/v?utm_source=x&id=5"), "https://a.kr/v?id=5")
        self.assertEqual(sagak.clean_link("https://a.kr/v?id=5&utm_medium=rss#top"), "https://a.kr/v?id=5#top")
        self.assertEqual(sagak.clean_link("https://a.kr/v?utm_source=x&plink=RSS"), "https://a.kr/v")
        self.assertEqual(sagak.clean_link("https://www.pressian.com/pages/articles/2026121910354367635&ref=rss"),
                         "https://www.pressian.com/pages/articles/2026121910354367635")
        self.assertEqual(sagak.clean_link("https://news.sbs.co.kr/news/endPage.do?news_id=N100&plink=RSSREADER&cooper=SBSNEWSRSS"),
                         "https://news.sbs.co.kr/news/endPage.do?news_id=N100")

    def test_offtopic_boundaries_keep_real_news(self):
        for real in ("경부고속도로 북대구IC 10중 추돌, 21명 부상", "내부고발자 보호법 통과",
                     "자백 압박, 외부음식 제공", "환경·소통 외면한 개발인가",
                     "전 국수본부장 고발인 중수청 조사"):
            self.assertIsNone(sagak.OFFTOPIC.search(real), real)
        for drop in ("[부고] 홍길동씨 별세", "홍길동 씨 부고 소식", "19일 발인 엄수", "[부음] 김철수 씨",
                     "故 홍길동 발인식 엄수", "발인은 21일 오전", "부고를 전합니다"):
            self.assertIsNotNone(sagak.OFFTOPIC.search(drop), drop)

    def test_stray_early_article_does_not_corrupt_start_or_grace(self):
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        rows = [(s["id"], OTHER[n] if s["lean"] == "진보" else STORY, s["lean"] != "보수") for n, s in enumerate(SOURCES)]
        rows += [("R1", STORY, True)]
        for n, (source, title, topical) in enumerate(rows):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,?)",
                       (f"https://e.kr/{n}", source, title, "", NOW - 2 * HOUR + n, topical))
        db.execute("INSERT INTO articles VALUES(?,?,?,?,?,?)",
                   ("https://e.kr/stray", "L4", STORY, "", NOW - 39 * HOUR, 0))
        for s in SOURCES:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 10 * HOUR, NOW))
        with unittest.mock.patch.object(sagak, "SHOWN", 5):
            (story,) = sagak.stories(db, SOURCES, NOW)
        self.assertTrue(story["young"])
        self.assertGreaterEqual(story["start"], NOW - 2 * HOUR)

    def test_late_core_second_outlet_does_not_delay_start(self):
        # Story broke 12h ago across 4 sitemap outlets + 1 RSS outlet; 2nd RSS outlet followed only 1h ago.
        # start must reflect the 2nd outlet overall (12h ago), not the late 2nd RSS outlet.
        db = sagak.open_db(":memory:")
        self.addCleanup(db.close)
        items = [
            ("yna", STORY, NOW - 12 * HOUR, 1),
            ("R1", STORY, NOW - 12 * HOUR + 60, 0),
            ("R2", STORY, NOW - 12 * HOUR + 120, 0),
            ("R3", STORY, NOW - 12 * HOUR + 180, 0),
            ("R4", STORY, NOW - 1 * HOUR, 1),
        ] + [(f"L{n + 1}", OTHER[n], NOW - 12 * HOUR + n, 1) for n in range(4)]
        for n, (src, title, at, top) in enumerate(items):
            db.execute("INSERT INTO articles VALUES(?,?,?,?,?,?)", (f"https://e.kr/c{n}", src, title, "", at, top))
        for s in SOURCES:
            db.execute("INSERT INTO watch VALUES(?,?,?)", (s["id"], NOW - 20 * HOUR, NOW))
        with unittest.mock.patch.object(sagak, "SHOWN", 5):
            (story,) = sagak.stories(db, SOURCES, NOW)
        self.assertFalse(story["young"])
        self.assertEqual(story["start"], NOW - 12 * HOUR + 60)

    def test_skew_ignores_unwatched_outlets(self):
        lean = {i: "진보" if i[0] == "L" else "보수" for i in ("L1", "L2", "R1", "R2", "R3")}
        base = {"L1": "covered", "L2": "absent", "R1": "covered", "R2": "absent"}
        s_absent = [{"status": base | {"R3": "unknown"}, "watched": set(base)}]
        s_covered = [{"status": base | {"R3": "covered"}, "watched": set(base)}]
        sagak.mark_undercovered(s_absent, lean)
        sagak.mark_undercovered(s_covered, lean)
        self.assertEqual(s_absent[0]["skew"], s_covered[0]["skew"])


if __name__ == "__main__":
    unittest.main()
