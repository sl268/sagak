# sagak (사각)

Groups Korean political and social news into stories, shows which of 25 outlets ran each one, and flags the stories one side of the press covered less than its habits predict ("진보/보수 매체가 덜 다룬").

Runs on your own machine. Python 3.11+, no packages to install.

```sh
python3 sagak.py            # fetch once, rebuild the page (about half a minute)
python3 sagak.py --watch    # keep going: update every 10 minutes until you press Ctrl+C
open data/index.html        # macOS; use xdg-open on Linux
```

Leave the page open and it keeps itself up to date. It reloads when you are not using it; if you are reading, it shows a button instead.

How live it is:

- **Who ran a story:** most outlets list an article within minutes, so with `--watch` the page runs about ten minutes behind. A story appears once seven outlets have run it (`SHOWN` in `sagak.py`). After 6 hours it stays only if it is flagged, or if more than half the outlets ran it, with the three sides weighing the same however many outlets each has (`MAIN`). A raw count would not be fair: a story every 보수 outlet skipped could reach at most 14 of 25, one every 진보 outlet skipped 18.
- **덜 다룬 flags:** never sooner than 6 hours after the first report. An outlet that has not written yet may still be writing, so until then a story sits under "방금 나온 이야기" with no verdict.
- **Visits:** `--watch 5` is the fastest setting. Each update is about 60 requests and 5 MB. If a site's robots.txt asks for a longer pause it gets one: 데일리안 is visited once an hour.

Gaps are fine if they are short. Most outlets list one to three days of articles, but a few list only the last ten hours, and after a longer gap the tool has to answer "unknown" for them. If you would rather not keep it running, use cron:

```
0 */6 * * * cd /path/to/sagak && /path/to/python3 sagak.py
```

## How it decides

- **What is a story:** articles from the outlets' politics and society RSS feeds are grouped by TF-IDF over two-character pieces of the headline (counted twice) and the first 200 characters of feed text. No language model. Weather, obituaries, horoscopes, personnel lists and schedules are dropped by headline (`OFFTOPIC` in `sagak.py`).
- **Who ran it:** most outlets also publish a news sitemap listing everything on their site. Those headlines are matched against the stories, so a story filed under economy or opinion still counts.
- **Seat chart:** each story is drawn as a chamber with one square per outlet in five blocks from left to right (진보, 중도진보, 중도, 중도보수, 보수; the two leaning blocks in lighter colours), and every outlet always in the same seat. Filled means it ran the story, hollow means it did not, a small square means it ran only something similar, and a dot means there is no telling yet: the story is under 6 hours old, or the outlet was not being watched. When one side covered a story less, both of its blocks sit in black. Click a story to open it: the chamber grows to show every outlet by name, and every headline is listed side by side.
- **Who did not run it:** an outlet is marked hollow only if its lists were seen without a gap from the story's first report until at least 6 hours later, and nothing in them is about the same event. A related article only counts as "similar" if its headline is close to one of the story's own headlines (`HEADLINE`); otherwise it is a different story on the same topic, and the outlet counts as not having run this one.
- **덜 다룬 (covered less):** see the next section.
- **Order:** 주요 뉴스 first: stories about 22 of the 25 outlets ran, the sides again weighing the same (`TOP`, 87%; three missing 보수 outlets cost less than three missing 진보 ones). Then the flagged stories, the newest, and everything else by 치우침 (below), most one-sided first. Flagged stories are shown even when fewer than half the outlets ran them: a story one side skipped is missing those outlets by definition, and in the 2026-12-18 data no flagged story had more than 11.
- **통신사 제목과 거의 같음:** the headline nearly matches one 연합뉴스 or 뉴시스 ran earlier. A hint that it is wire copy, not proof.

The thresholds at the top of `sagak.py` were tuned on a single day of news (2026-12-16).

## The "덜 다룬" formula

Counting heads is not fair here. There are 7 진보 outlets and 11 보수 ones, and some are small newsrooms that skip most stories: on 2026-12-17 the 진보 outlets together ran about two thirds as many of these stories as the 보수 ones. So the question is: *if lean made no difference, how unlikely is a split this lopsided?*

1. Each outlet *i* has a strength *wᵢ*, how readily it runs a story. Strengths are fitted so that every outlet is expected to run exactly as many stories as it really did.
2. Suppose *n* outlets from the two sides ran the story. If only habit and the size of the story mattered, the chance that exactly *k* of them were on side X is

   P(k) = Eₖ(X) · Eₙ₋ₖ(Y) / Σⱼ Eⱼ(X) · Eₙ₋ⱼ(Y)

   where Eₖ(X) adds up, over every way to pick *k* outlets from side X, the product of their strengths. Because *n* is fixed, the size of the story cancels out.
3. If side X actually had *r* outlets, its chance is P(0) + … + P(r). The story is marked when that is below side X's cutoff.
4. **Each side has its own cutoff.** A shortage on the side with fewer active outlets can rarely look unusual, so one shared cutoff flags the bigger side by luck far more often. The cutoffs are worked out from the day's stories so that both sides have the same expected number of lucky flags: about 1 story in 170 each (`FLUKES` in `sagak.py`).

This is the exact conditional test for a Rasch model. Each marked card shows the expected count, the real count and the chance. 중도 outlets are shown but play no part, and outlets that ran only something similar, or were not being watched, are left out of the sum.

Measured on the 111 stories from 2026-12-17 that seven or more outlets ran, with 220 simulated days:

| | 진보 | 보수 |
|---|---|---|
| Flags per day when lean has no effect | 0.54 | 0.45 |
| Strong planted slant caught | 19% | 18% |
| Flags on the real day | 0 | 1 |

What that means in practice:

- **Expect about one lucky flag a day.** The real day had one, which may well be luck, and a single day's count says very little about either side. Look at the chance shown on each card, and at patterns over weeks.
- **Most slant goes unflagged**, on both sides equally.
- One day is a small sample. These numbers will move.

## The 치우침 score

Every story gets a number from −100 to 100: how much more one side's outlets ran it than their habits predict. Negative means the 진보 side ran it more, positive the 보수 side. It uses the same outlet strengths and the same exact split as the formula above:

1. If side X's odds of running a story were multiplied by e^θ, the chance of each split becomes P(k) · e^(θk), rescaled to add up to 1.
2. Stories usually stray only a little from habit, so θ starts out spread around 0 (a normal curve, `SLANT` = 0.8 in `sagak.py`, fitted to the 2026-12-18 data, where anything from 0.5 to 1 fitted about as well). The real split then shifts it. The score is the average θ that results.
3. It is shown as Yule's Q, 100 · (e^θ − 1) / (e^θ + 1), so it stays between −100 and 100. At 50, one side's odds of running it were three times the other's, relative to habit.

Little evidence keeps the score near 0: a story two outlets could be judged on cannot outrank one with ten. The score says how lopsided a story looks. The flag says whether that is more than luck, so a high score without a flag is common.

## Where the lean labels come from

The labels in `sources.csv` are judgements, not measurements, and they decide which stories get flagged. Korea has no rating service like AllSides, so each label lists its basis:

| | Outlets | Basis |
|---|---|---|
| 진보 | 한겨레, 경향신문, 오마이뉴스, 프레시안 | [1] [5], Wikipedia |
| 중도진보 | 노컷뉴스, JTBC, KBS | [1] [2] [4] |
| 중도 | 연합뉴스, 뉴시스, 한국일보, 서울신문, 국민일보, SBS, MBN | [6] [7], Wikipedia |
| 중도보수 | 중앙일보, 세계일보, 매일경제, 한국경제 | [1] [5], Wikipedia |
| 보수 | 조선일보, 동아일보, 문화일보, TV조선, 채널A, 뉴데일리, 데일리안 | [1] [2] [3] [5], Wikipedia |

There are five labels, but the counts and the 덜 다룬 formula use three sides: 중도진보 counts as 진보 and 중도보수 as 보수. So the split into five changes the colours, not which stories get flagged.

1. Lee et al. (2025), *Physica A*, [doi:10.1016/j.physa.2025.130842](https://doi.org/10.1016/j.physa.2025.130842). Comment reactions on Naver News during the 2022 election split outlets into two opposed groups: 조선, 중앙, 동아, 문화, 채널A, TV조선 against 한겨레, 오마이뉴스, 프레시안, 노컷뉴스, 미디어오늘, JTBC, KBS, MBC, YTN.
2. Park, Oh & Kim (2026), [doi:10.22876/kab.2026.40.2.003](https://doi.org/10.22876/kab.2026.40.2.003). Compares TV news text with party transcripts, 2018–2025. 채널A and TV조선 track the People Power Party; JTBC and MBN are "more progressive or less conservative"; MBC is closest to the Democratic Party; KBS moved most when the government changed.
3. Han & Kwon (2025), [doi:10.20879/kjjcs.2025.69.5.012](https://doi.org/10.20879/kjjcs.2025.69.5.012). Classifies outlets by who uses them, from three national surveys, 2022–2024. Only the abstract was read; its full table would be the best single check on these labels.
4. *Political Bias of TV Programs on Current Affairs* (2021), [doi:10.20879/kjjcs.2021.65.3.006](https://doi.org/10.20879/kjjcs.2021.65.3.006). KBS and JTBC leaned towards the then Democratic government, the other five channels towards the opposition.
5. *The Fallacy of Echo Chambers* (2019), [doi:10.18653/v1/d19-5548](https://doi.org/10.18653/v1/d19-5548). Uses 조선, 중앙, 동아 as conservative and 한겨레, 경향, 오마이뉴스 as progressive.
6. *The vortex of multiculturalism in South Korea* (2019), [doi:10.1080/14791420.2019.1590612](https://doi.org/10.1080/14791420.2019.1590612). Uses 한국일보 as the moderate paper.
7. A structural topic modelling study (2023), [doi:10.20879/kjjcs.2023.67.2.005](https://doi.org/10.20879/kjjcs.2023.67.2.005). Uses 한국일보 as the independent outlet.

Weakest labels:

- **No source found:** 연합뉴스, 뉴시스.
- **Sources disagree:** KBS (labelled 진보 because [1] and [4] put it on the progressive side, but [2] finds it shifts with the government, so the label may need to change when the government does) and MBN and SBS ([4] puts both on the conservative side).
- **Wikipedia only:** 서울신문, 국민일보, 세계일보, 매일경제, 한국경제, 뉴데일리, 데일리안.
- **Leaning or not:** the sources mostly separate the two camps, not how far each outlet sits. JTBC and KBS are 중도진보 because [2] calls JTBC "more progressive or less conservative" and finds KBS shifts with the government. 중앙일보 and 매일경제 follow English Wikipedia ("moderate conservatism", "moderate"). 노컷뉴스 and 한국경제 are judgement calls. Korean Wikipedia lists 세계일보 as 중도 and English Wikipedia calls 경향신문 "centre to centre-left", so either could move one step.

If you disagree, edit the file and run again. A `#` at the start of a line leaves that outlet out.

## Known limits

- Flags include plain routine news, not only political omissions. They say who ran a story, not why.
- One event sometimes shows up as two stories. Only near-identical pairs are merged.
- Telling the same event from the same topic is rough. In a hand check of 105 related articles, about 1 in 14 of those counted as "did not run it" had in fact covered the event under a different headline, and about half of those still shown as "similar" were a different story.
- 조선일보, SBS, 세계일보, TV조선 and MBN are judged on their politics and society lists (plus MBN's latest headlines), not their whole sites.
- Left out on purpose: 시사IN, 미디어오늘, 민들레 and 펜앤마이크. Each ran fewer than 1 in 12 of the stories, so the formula gave their silence almost no weight, but on the page they showed as hollow squares on nearly every story, which made the 진보 side look thin. Their lines are kept in `sources.csv` behind a `#`.
- Not included: MBC (robots.txt disallows it), YTN (no usable list found), 뉴스1 and 쿠키뉴스 (refuse the request), 민중의소리 (its server's encryption is too old to connect to).

## Copyright

This repository contains code and labels only, no articles. Fetched headlines and excerpts stay in `data/`, which git ignores. **Do not commit or host that folder.** The articles belong to their publishers, and some feeds (SBS, for one) state that they are for personal readers only and may not be republished. robots.txt is checked on every run, and once a day under `--watch`.

Code is MIT licensed. The bundled typeface, 나눔스퀘어 네오 by NAVER, is under the SIL Open Font License; see `fonts/LICENSE.txt`. Run the tests with `python3 -m unittest`.
