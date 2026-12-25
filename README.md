# 사각 (sagak)

**한국어** · [English](#english)

한국 정치·사회 뉴스를 이야기별로 묶어, 매체 26곳 가운데 어디가 보도했는지 보여 주고, 한쪽 진영 매체들이 평소 습관보다 덜 다룬 이야기를 표시합니다("진보/보수 매체가 덜 다룬").

## 설치: 한 줄

아래 한 줄을 터미널에 붙여 넣으세요. 내려받아 실행하고, 30초쯤 뒤 브라우저에 페이지를 엽니다. 그 뒤로 10분마다 갱신하며, 끄려면 Ctrl+C를 누릅니다.

**macOS · 리눅스** (터미널)

```sh
curl -L https://github.com/sl268/sagak/archive/main.tar.gz | tar -xzf - && cd sagak-main && python3 sagak.py --watch --open
```

**Windows** (PowerShell)

```powershell
curl.exe -L -o sagak.zip https://github.com/sl268/sagak/archive/main.zip; tar -xf sagak.zip; cd sagak-main; py sagak.py --watch --open
```

- Python 3.9 이상이면 되고, 따로 설치할 패키지는 없습니다. 맥에는 기본으로 들어 있습니다. 처음 실행할 때 개발자 도구 설치 창이 뜨면 설치한 뒤 같은 줄을 다시 실행하세요. Windows에서 `py`를 찾을 수 없다고 나오면 [python.org](https://www.python.org/downloads/)에서 Python을 설치하세요.
- Windows에서 국민일보처럼 일부 매체가 인증서 오류(`CERTIFICATE_VERIFY_FAILED`)를 내면, 사각이 `curl.exe`로 그 사이트에 한 번 접속해 Windows가 빠진 루트 인증서를 받게 한 뒤 다시 시도합니다. 그래도 안 되면 브라우저로 그 사이트에 한 번 들어갔다가 다시 실행하세요.
- 모든 것은 내 컴퓨터의 `sagak-main` 폴더 안에서만 돌아갑니다.

## 업데이트: 한 줄

`sagak-main` 폴더에서:

```sh
python3 sagak.py --update      # Windows는 py sagak.py --update
```

GitHub에서 최신 버전을 받아 프로그램 파일만 바꿉니다. 모아 둔 기사(`data/`)는 그대로이고, 직접 고친 `sources.csv`도 그대로 둔 채 새 파일을 `sources.csv.new`로 옆에 둡니다. `--watch`로 돌리던 중이라면 Ctrl+C로 끄고 업데이트한 뒤 다시 실행하세요. `--update`를 모른다는 오류가 나면 예전 버전이니, 설치 줄을 한 번 다시 실행하세요.

## 쓰는 법

`sagak-main` 폴더에서:

```sh
python3 sagak.py            # 한 번 수집하고 페이지를 새로 만듭니다 (30초쯤)
python3 sagak.py --watch    # 계속 실행: Ctrl+C를 누를 때까지 10분마다 갱신
python3 sagak.py --open     # 다 만들면 브라우저에서 페이지를 엽니다 (--watch와 함께 써도 됩니다)
python3 sagak.py --update   # 최신 버전으로 바꾸고 멈춥니다
```

페이지는 `data/index.html`이고, 언제든 직접 열어도 됩니다. Windows에서는 `python3` 대신 `py`를 쓰세요.

페이지를 열어 두면 스스로 최신 상태를 유지합니다. 보고 있지 않으면 저절로 새로고침하고, 읽는 중이면 새로고침 대신 버튼을 띄웁니다.

실시간에 얼마나 가까운지:

- **누가 보도했나:** 대부분의 매체는 기사를 몇 분 안에 목록에 올리므로, `--watch`로 돌리면 페이지는 10분쯤 늦습니다. 이야기는 매체 7곳이 보도하면 나타납니다(`sagak.py`의 `SHOWN`). 6시간이 지나면 '덜 다룬' 표시가 붙었거나 매체 절반 넘게 보도한 이야기만 남습니다. 이때 진보·중도·보수 세 쪽은 매체 수와 상관없이 같은 무게로 셉니다(`MAIN`). 그냥 세면 공정하지 않습니다. 보수 매체가 모두 건너뛴 이야기는 26곳 중 많아야 15곳, 진보 매체가 모두 건너뛴 이야기는 18곳까지 갈 수 있기 때문입니다.
- **'덜 다룬' 표시:** 첫 보도 뒤 6시간이 지나야 붙습니다. 아직 쓰지 않은 매체가 쓰는 중일 수도 있으니, 그때까지는 판단 없이 '방금 나온 이야기'에 둡니다.
- **방문 횟수:** 가장 빠른 설정은 `--watch 5`입니다. 한 번 갱신할 때 요청 60번, 5MB쯤을 받습니다. robots.txt가 더 긴 간격을 요구하는 사이트는 그에 따릅니다. 데일리안은 한 시간에 한 번만 방문합니다.

잠깐 끊기는 건 괜찮습니다. 대부분의 매체는 하루에서 사흘 치 기사를 목록에 올리지만, 몇 곳(TV조선 등)은 최근 4~10시간 치만 올립니다. 오래 끊겼다면 그 매체들은 '판단할 수 없음'으로 남습니다. 계속 켜 두기 싫다면 4시간 이하 간격의 cron을 쓰세요:

```
0 */4 * * * cd /path/to/sagak && /path/to/python3 sagak.py
```

## 판단하는 방식

- **이야기란:** 각 매체의 정치·사회 RSS 기사를, 제목(두 번 셈)과 피드 본문 앞 200자를 두 글자씩 쪼갠 TF-IDF로 묶습니다. 언어 모델은 쓰지 않습니다. 날씨, 부고, 운세, 인사, 일정 기사는 제목으로 걸러 냅니다(`sagak.py`의 `OFFTOPIC`).
- **사실 기사만:** 사설, 칼럼, 기고, 만평 같은 의견 글과 광고는 모으지 않습니다. 제목 맨 앞이나 맨 뒤의 꼬리표([사설], [OOO 칼럼] 등, `OPINION`)로 가리고, 주소에 의견란이 드러나는 한겨레, 서울신문, 매일경제, 동아일보는 주소로도 가립니다(`sources.csv`의 `opinion` 칸, 정규식). 이미 모은 의견 글은 다음 갱신 때 지웁니다. 그래서 어떤 이야기를 사설로만 다룬 매체는 그 이야기를 보도하지 않은 것으로 칩니다. 사진·영상 에세이([포토에세이], [영상에세이])는 사진과 영상이 중심이라, 주소가 의견란이어도 남깁니다. 이름에 이런 낱말이 없는 칼럼 가운데 자주 보이는 것(지평선, 여의춘추, 오후여담, 뉴스와 시각, 뉴스룸에서, [포럼])은 이름으로 가립니다. 이 꼬리표 목록과 주소 규칙은 사각이 직접 정한 것입니다.
- **한자 제목:** 제목의 한자는 한글로 바꿔 비교합니다. 읽는 소리로 바꾸고(李→이, 韓美→한미), 뜻이 정해진 한 글자는 낱말로도 씁니다(北→북·북한, 與→여·여당). 한국어 제목이 두 가지를 다 쓰기 때문입니다. 성 한 글자(曺, 李)는 최근 3일 기사 본문들이 한 이름을 분명히 가리키면 그 이름도 씁니다(曺→조희대). 기자 이름(바이라인)은 세지 않습니다. 이 한자 표와 이름 규칙(`WORDS`, `NAMED`)은 사각이 직접 정한 것이며, 발표된 방법이 아닙니다. 카드 제목은 앞뒤 꼬리표만 떼고, 펼친 목록의 제목은 원문 그대로입니다.
- **제목:** 카드의 제목은 그 이야기에 실린 기사 제목 가운데 하나입니다. 진보·중도·보수 매체가 모두 쓴 낱말로 이루어지고, 이야기의 핵심 낱말(여러 쪽이 가장 많이 함께 쓴 두 글자 조각 12개, `KEYS`)을 많이 담은 제목을 고릅니다. 점수가 비슷한 제목(가장 높은 점수의 85% 이상, `MARGIN`) 가운데 쪽마다 가장 늦게 나온 것을 하나씩 고르고, 그중 점수가 가장 높은 것을 씁니다. 매체가 많은 쪽이 '가장 최근 제목'이 될 기회를 더 얻지 않게 하려는 것입니다. 따옴표 안의 낱말은 다른 쪽도 따옴표로 옮겼을 때만 함께 쓴 것으로 칩니다. 물음표나 느낌표가 있으면 점수를 조금 깎습니다(`ASK`). 제목을 점수 매길 때 그 제목을 쓴 매체 자신은 빼고, 매체마다 기사가 몇 건이든 한 번씩 셉니다. 이 이야기를 다룬 매체가 한 곳뿐인 쪽은 낱말을 함께 썼는지 따질 때 빼고 셉니다. 한 매체로는 그쪽이 어떻게 썼는지 알 수 없고, 그 매체의 제목은 그쪽 기준을 늘 통과하기 때문입니다. 쪽마다 매체 수를 같게 줄여 다시 골라 보았을 때(2026년 12월 19일·23일 페이지), 어느 쪽 제목이 뽑히는 비율은 우연 범위 안에서만 달라졌습니다. 제목 맨 앞이나 맨 뒤의 꼬리표([속보], (종합2보), [쇼츠] 등)는 떼고, 나머지는 손대지 않습니다. 제목 아래에 그 제목을 쓴 매체를 적고, 한 제목은 카드 하나에만 씁니다. 이 규칙은 사각이 직접 정한 것이며, 발표된 방법이 아닙니다.
- **한 카드로 합치기:** 한 사건이 두 카드로 나올 때가 있습니다. 기사가 90% 넘게 겹치면 큰 쪽만 남기고, 같은 제목을 고르는 두 카드가 작은 쪽 기사의 절반 이상을 함께 가지면 한 사건으로 보고 한 카드로 합칩니다(`JOIN`). 고른 제목이 달라도 함께 가진 기사가 있고 기사들이 80% 이상 닮았으면(제목과 본문의 TF-IDF 코사인 유사도, `ALIKE`) 역시 합치며, 가장 닮은 두 카드부터 합치고 합친 카드로 다시 비교합니다. 합친 카드에서는 어느 한쪽 카드에라도 기사를 낸 매체를 보도한 것으로 칩니다. 합치지 않은 두 카드라도 기사들이 많이 닮았고(`TWIN`) 6시간 안에 시작했다면, 한쪽 카드에만 기사를 낸 매체를 다른 카드에서 '보도 안 함'이 아니라 '비슷한 기사만 있음'으로 봅니다. 이 합치기 규칙은 사각이 직접 정한 것입니다.
- **덧붙인 말:** 쪽마다, 그쪽 매체 제목에는 있지만 이 이야기를 다룬 다른 매체는 15%도 쓰지 않은 낱말을 3개까지 보여 줍니다(`RARE`). 카드를 펼치면 그런 낱말을 모두, 쓴 매체와 함께 보여 줍니다. 매체마다 제목 가운데 그 낱말을 쓴 비율로 세므로, 제목을 많이 낸 매체가 앞서지 않습니다. 숫자가 든 낱말, 때를 가리키는 말이나 '있다', '어디' 같은 흔한 말(`FILLER`), 매체 이름은 뺍니다. 점수는 매기지 않습니다. 2026년 12월 21–23일 자료에서, 한 이야기를 쪽마다 얼마나 다르게 썼는지를 나타낸 숫자가 우연과 구별되지 않았기 때문입니다. 이 방법은 사각이 직접 정한 것입니다.
- **누가 보도했나:** 대부분의 매체는 사이트 전체 기사를 담은 뉴스 사이트맵도 냅니다. 그 제목들을 이야기와 맞춰 보므로, 경제면에 실린 기사도 보도로 칩니다.
- **의석 그림:** 이야기마다 매체 한 곳을 네모 하나로 그린 의회 의석 모양 그림이 붙습니다. 왼쪽부터 진보, 중도진보, 중도, 중도보수, 보수 다섯 구역이고(기운 정도가 덜한 두 구역은 옅은 색), 매체마다 늘 같은 자리에 앉습니다. 채운 네모는 보도함, 빈 네모는 보도 안 함, 작은 네모는 비슷한 기사만 있음, 점은 아직 판단할 수 없음(첫 보도 뒤 6시간이 안 됐거나 그 매체를 지켜보지 못함)입니다. 한쪽이 덜 다뤘으면 그쪽 두 구역이 검게 칠해집니다. 이야기를 누르면 펼쳐지면서 그림이 커져 모든 매체 이름이 나오고, 매체별 제목이 나란히 보입니다.
- **누가 보도하지 않았나:** 첫 보도부터 적어도 6시간 뒤까지 그 매체의 목록을 빈틈없이 보았고, 그 안에 같은 사건 기사가 없을 때만 빈 네모로 표시합니다. 6시간은 두 번째 매체가 보도한 때부터 셉니다. 느슨하게 붙은 옛 기사 한 건이 시작을 며칠 앞당기지 않게 하려는 것입니다. 관련 기사는 그 제목이 이 이야기의 제목 가운데 하나와 가까울 때만 '비슷한 기사'로 칩니다(`HEADLINE`). 그렇지 않으면 같은 주제의 다른 이야기이므로, 이 이야기는 보도하지 않은 것으로 봅니다.
- **덜 다룬:** 다음 절을 보세요.
- **순서:** 맨 위는 '주요 뉴스'입니다. 매체 26곳 중 23곳쯤 이상이 다룬 이야기이고, 여기서도 세 쪽을 같은 무게로 셉니다(`TOP`, 87%. 23곳이 다뤘어도, 빠진 3곳에 중도 매체가 있고 보수 매체가 없으면 들지 못합니다). 그다음은 '덜 다룬' 이야기, 방금 나온 이야기, 그리고 나머지를 가장 한쪽으로 치우친 것부터 치우침(아래) 순으로 놓습니다. '덜 다룬' 이야기는 매체 절반 넘게 다루지 않았어도 보여 줍니다. 한쪽이 건너뛴 이야기는 애초에 그쪽 매체만큼 수가 빠지기 때문입니다. 2026년 12월 18일 데이터에서 '덜 다룬' 이야기는 모두 11곳 이하가 다룬 것이었습니다.
- **통신사 제목과 거의 같음:** 앞서 연합뉴스나 뉴시스가 낸 제목과 거의 같다는 뜻입니다. 통신 기사를 받아썼다는 힌트일 뿐 증거는 아닙니다.

`sagak.py` 맨 위의 기준값들은 하루 치 뉴스(2026년 12월 16일)로 맞췄습니다. 제목, 합치기, 덧붙인 말, 의견 글 거르기의 값(`MARGIN`, `KEYS`, `ASK`, `JOIN`, `RARE`, `FILLER`, `OPINION`)은 2026년 12월 16–23일 뉴스로 확인했습니다.

## '덜 다룬' 공식

머릿수만 세면 공정하지 않습니다. 진보 매체는 8곳, 보수 매체는 11곳이고, 대부분의 이야기를 건너뛰는 작은 언론사도 있습니다. 2026년 12월 17일에 진보 매체들이 다룬 이야기는 모두 합쳐 보수 매체들의 3분의 2쯤이었습니다. 그래서 묻는 것은 이것입니다: *성향이 아무 영향이 없다면, 이만큼 한쪽으로 쏠린 갈림이 나올 확률은 얼마나 작은가?*

1. 매체 *i*마다 이야기를 얼마나 쉽게 다루는지 나타내는 값 *wᵢ*(보도 세기)가 있습니다. 세기는 각 매체가 실제로 다룬 만큼의 이야기를 다룰 것으로 기대되도록 맞춥니다.
2. 두 쪽 매체 가운데 *n*곳이 이야기를 다뤘다고 합시다. 습관과 이야기 크기만 중요하다면, 그중 정확히 *k*곳이 X쪽일 확률은 다음과 같습니다.

   P(k) = Eₖ(X) · Eₙ₋ₖ(Y) / Σⱼ Eⱼ(X) · Eₙ₋ⱼ(Y)

   Eₖ(X)는 X쪽에서 *k*곳을 고르는 모든 경우마다 그 세기들을 곱해 더한 값입니다. *n*이 정해져 있으므로 이야기 크기는 지워집니다.
3. X쪽이 실제로 *r*곳이었다면 그 확률은 P(0) + … + P(r)입니다. 이 값이 X쪽 기준선보다 작으면 표시합니다.
4. **기준선은 쪽마다 따로 둡니다.** 활발한 매체가 적은 쪽은 덜 다뤄도 이상해 보이기 어렵습니다. 그래서 기준선을 하나로 두면 큰 쪽이 우연만으로 훨씬 자주 표시됩니다. 그날의 이야기들로부터, 우연히 붙는 표시가 두 쪽 모두 같은 수가 되도록 기준선을 정합니다. 쪽마다 이야기 170개에 하나꼴입니다(`sagak.py`의 `FLUKES`).

라쉬(Rasch) 모형의 정확 조건부 검정입니다. 표시된 카드마다 기대 수, 실제 수, 확률이 나옵니다. 중도 매체는 보여 주기만 하고 계산에는 넣지 않으며, 비슷한 기사만 낸 매체와 지켜보지 못한 매체도 뺍니다.

매체 7곳 이상이 다룬 2026년 12월 17일 이야기 111개로, 가상의 하루를 220번 돌려 잰 결과입니다:

| | 진보 | 보수 |
|---|---|---|
| 성향이 영향 없을 때 하루 표시 수 | 0.54 | 0.45 |
| 일부러 심은 강한 쏠림을 잡아낸 비율 | 19% | 18% |
| 실제 그날 표시 수 | 0 | 1 |

실제로 뜻하는 바:

- **하루 한 번쯤은 우연히 표시됩니다.** 실제 그날의 1건도 우연일 수 있고, 하루 치 개수로는 어느 쪽에 대해서도 말할 수 있는 게 거의 없습니다. 카드마다 나오는 확률과 몇 주에 걸친 흐름을 보세요.
- **쏠림 대부분은 표시되지 않습니다.** 두 쪽 모두 똑같이.
- 하루는 작은 표본입니다. 이 숫자들은 달라질 겁니다.

## 치우침 점수

모든 이야기에 −100에서 100 사이 숫자가 붙습니다. 한쪽 매체들이 습관에 비해 이 이야기를 얼마나 더 다뤘는지입니다. 음수는 진보 쪽이, 양수는 보수 쪽이 더 다뤘다는 뜻입니다(페이지에는 '진보 쪽 51'처럼 방향과 크기로 나옵니다). 위 공식과 같은 보도 세기와 같은 정확한 갈림 확률을 씁니다:

1. X쪽이 이야기를 다룰 승산(odds)이 e^θ배가 된다면, 갈림마다의 확률은 P(k) · e^(θk)를 합이 1이 되게 다시 나눈 값이 됩니다.
2. 이야기는 대개 습관에서 조금만 벗어나므로, θ는 0 주변에 퍼진 정규분포에서 시작합니다(`sagak.py`의 `SLANT` = 0.8. 2026년 12월 18일 데이터에 맞춘 값이며 0.5에서 1 사이는 비슷하게 맞았습니다). 실제 갈림이 이를 옮기고, 그렇게 얻은 θ의 평균이 점수가 됩니다.
3. 율의 Q(Yule's Q), 곧 100 · (e^θ − 1) / (e^θ + 1)로 나타내므로 −100에서 100 사이에 머뭅니다. 50이면, 습관에 비해 한쪽이 다룰 승산이 다른 쪽의 세 배였다는 뜻입니다.

근거가 적으면 점수는 0 근처에 머뭅니다. 판단할 수 있는 매체가 두 곳뿐인 이야기가 열 곳인 이야기를 앞지를 수 없습니다. 점수는 이야기가 얼마나 쏠려 보이는지를, 표시는 그 쏠림이 우연 이상인지를 말합니다. 그래서 점수는 높은데 표시가 없는 경우가 흔합니다.

## 성향 분류의 근거

`sources.csv`의 분류는 측정이 아니라 판단이고, 어떤 이야기에 표시가 붙을지를 좌우합니다. 한국에는 AllSides 같은 평가 기관이 없으므로, 분류마다 근거를 적었습니다:

| | 매체 | 근거 |
|---|---|---|
| 진보 | 한겨레, 경향신문, 오마이뉴스, 프레시안 | [1] [5], 위키백과 |
| 중도진보 | 노컷뉴스, JTBC, KBS, YTN | [1] [2] [4] |
| 중도 | 연합뉴스, 뉴시스, 한국일보, 서울신문, 국민일보, SBS, MBN | [6] [7], 위키백과 |
| 중도보수 | 중앙일보, 세계일보, 매일경제, 한국경제 | [1] [5], 위키백과 |
| 보수 | 조선일보, 동아일보, 문화일보, TV조선, 채널A, 뉴데일리, 데일리안 | [1] [2] [3] [5], 위키백과 |

분류는 다섯 단계지만, 수를 세거나 '덜 다룬' 공식을 계산할 때는 세 쪽만 씁니다. 중도진보는 진보로, 중도보수는 보수로 칩니다. 그래서 다섯 단계로 나눠도 색만 달라질 뿐, 어떤 이야기에 표시가 붙는지는 그대로입니다.

1. Lee et al. (2025), *Physica A*, [doi:10.1016/j.physa.2025.130842](https://doi.org/10.1016/j.physa.2025.130842). 2022년 선거 기간 네이버 뉴스 댓글 반응으로 보면 매체가 맞선 두 무리로 갈립니다: 조선, 중앙, 동아, 문화, 채널A, TV조선 대 한겨레, 오마이뉴스, 프레시안, 노컷뉴스, 미디어오늘, JTBC, KBS, MBC, YTN.
2. Park, Oh & Kim (2026), [doi:10.22876/kab.2026.40.2.003](https://doi.org/10.22876/kab.2026.40.2.003). 2018–2025년 TV 뉴스 텍스트를 정당 회의록과 비교합니다. 채널A와 TV조선은 국민의힘을 따라가고, JTBC와 MBN은 "더 진보적이거나 덜 보수적"이며, MBC는 더불어민주당에 가장 가깝고, KBS는 정권이 바뀔 때 가장 크게 움직였습니다.
3. Han & Kwon (2025), [doi:10.20879/kjjcs.2025.69.5.012](https://doi.org/10.20879/kjjcs.2025.69.5.012). 2022–2024년 세 차례 전국 조사로, 누가 이용하는지에 따라 매체를 분류합니다. 초록만 읽었습니다. 전체 표가 이 분류를 점검할 가장 좋은 자료일 겁니다.
4. *Political Bias of TV Programs on Current Affairs* (2021), [doi:10.20879/kjjcs.2021.65.3.006](https://doi.org/10.20879/kjjcs.2021.65.3.006). KBS와 JTBC는 당시 민주당 정부 쪽으로, 나머지 다섯 채널은 야당 쪽으로 기울었습니다.
5. *The Fallacy of Echo Chambers* (2019), [doi:10.18653/v1/d19-5548](https://doi.org/10.18653/v1/d19-5548). 조선, 중앙, 동아를 보수로, 한겨레, 경향, 오마이뉴스를 진보로 씁니다.
6. *The vortex of multiculturalism in South Korea* (2019), [doi:10.1080/14791420.2019.1590612](https://doi.org/10.1080/14791420.2019.1590612). 한국일보를 중도지로 씁니다.
7. 구조적 토픽 모델링 연구 (2023), [doi:10.20879/kjjcs.2023.67.2.005](https://doi.org/10.20879/kjjcs.2023.67.2.005). 한국일보를 독립 매체로 씁니다.

근거가 가장 약한 분류:

- **근거를 못 찾음:** 연합뉴스, 뉴시스.
- **근거끼리 다름:** KBS([1]과 [4]는 진보 쪽에 두지만 [2]는 정권에 따라 움직인다고 봐서 중도진보로 두었습니다. 정권이 바뀌면 분류도 바꿔야 할 수 있습니다), MBN과 SBS([4]는 둘 다 보수 쪽에 둡니다).
- **위키백과뿐:** 서울신문, 국민일보, 세계일보, 매일경제, 한국경제, 뉴데일리, 데일리안.
- **근거가 오래됨:** YTN. [1]만 진보 쪽에 두는데, [1]은 2022년 자료입니다. YTN은 2024년 민영화되어 유진그룹이 최대주주가 되었고, 2025년 11월 28일 1심 법원은 그 인수 승인을 취소했습니다(위키백과). 소유가 바뀌면서 성향도 달라졌을 수 있습니다.
- **얼마나 기울었나:** 근거 자료들은 대개 두 진영을 가를 뿐, 매체가 얼마나 기울었는지는 말하지 않습니다. JTBC와 KBS를 중도진보로 둔 것은 [2]가 JTBC를 "더 진보적이거나 덜 보수적"이라 하고, KBS는 정권에 따라 움직인다고 보기 때문입니다. 중앙일보와 매일경제는 영문 위키백과("moderate conservatism", "moderate")를 따랐습니다. 노컷뉴스, 한국경제, YTN은 판단입니다. 국문 위키백과는 세계일보를 중도로, 영문 위키백과는 경향신문을 "centre to centre-left"로 적고 있어, 둘 다 한 단계 옮겨 갈 수 있습니다.

동의하지 않으면 파일을 고치고 다시 실행하세요. 줄 맨 앞에 `#`을 붙이면 그 매체를 뺍니다.

## 한계

- 표시는 정치적 누락만이 아니라 평범한 일상 뉴스에도 붙습니다. 누가 보도했는지를 말할 뿐, 왜 그랬는지는 말하지 않습니다.
- 한 사건이 두 이야기로 나뉠 때가 있습니다. 기사가 거의 같거나, 같은 제목을 고르거나, 기사들이 많이 닮은 쌍만 합칩니다. 반대로, 한 정상회담에서 나온 두 소식처럼 이어진 일이 한 카드로 합쳐질 때도 있습니다.
- 같은 사건과 같은 주제를 가르는 일은 거칩니다. 관련 기사 105건을 손으로 확인했을 때, '보도 안 함'으로 친 경우의 14건 중 1건꼴은 실제로는 다른 제목으로 그 사건을 다뤘고, '비슷한 기사'로 남은 것의 절반쯤은 다른 이야기였습니다.
- 조선일보, SBS, 세계일보, TV조선, MBN은 사이트 전체가 아니라 정치·사회 목록(MBN은 최신 기사 목록까지)으로만 판단합니다.
- 일부러 뺀 매체: 시사IN, 미디어오늘, 민들레, 펜앤마이크. 모두 이야기 12개 중 1개도 다루지 않아 공식은 이들의 침묵에 거의 무게를 두지 않았지만, 페이지에서는 거의 모든 이야기에 빈 네모로 나와 진보 쪽이 빈약해 보이게 했습니다. `sources.csv`에 `#`을 붙여 남겨 두었습니다.
- 한자 표에 없는 글자는 그대로 비교합니다. 성 한 글자가 누구인지는 최근 3일 기사로 배우므로, 같은 성의 두 사람이 함께 뉴스에 오르면 덜 다뤄진 사람의 한자 제목에도 더 많이 다뤄진 사람의 이름이 붙습니다. 2026년 12월 18일에는 김민석에 관한 제목 두 개의 '金'이 김혜경으로 읽혔습니다. 새 인물이 떠오르면 예전 이름이 3일 창에서 빠질 때까지 예전 인물로 읽을 수 있습니다.
- 꼬리표도 없고 주소에도 드러나지 않는 칼럼은 걸러지지 않을 수 있습니다.
- 카드 제목도 결국 한 매체의 말입니다. 이야기가 진행되는 동안에는 이따금 앞선 단계의 제목('논의')이 뒤 단계의 제목('가결') 대신 뽑힐 수 있습니다. 반대로, 늦게 나온 곁가지 기사(누가 어디를 찾았다는 식)가 핵심 사실을 담은 제목 대신 뽑힐 때도 있습니다.
- 덧붙인 말에는 시각이 담긴 낱말(낮춘, 망신살)과 그저 덧붙인 사실(신형, 무기체계)이 섞이고, 사각은 둘을 가르지 못합니다. 제목 고르기와 덧붙인 말은 글자와 낱말을 맞출 뿐 뜻(부정, 뜻이 둘인 낱말)은 보지 못합니다.
- 넣지 못한 매체: MBC(robots.txt가 네이버·다음·구글 검색 로봇 말고는 모두 막습니다. MBC 기사를 싣는 구글 뉴스, 유튜브, 네이버 뉴스, 다음 뉴스도 피드 리더를 막습니다), 뉴스1과 쿠키뉴스(요청을 거부함), 민중의소리(서버의 암호화 방식이 너무 낡아 접속이 안 됨).

## 저작권

이 저장소에는 코드와 분류만 있고 기사는 없습니다. 수집한 제목과 발췌문은 git이 무시하는 `data/` 폴더에만 남습니다. **그 폴더를 커밋하거나 웹에 올리지 마세요.** 기사는 각 언론사의 것이고, 일부 피드(SBS 등)는 개인 구독자만 쓸 수 있으며 재게시할 수 없다고 밝히고 있습니다. robots.txt는 실행할 때마다, `--watch` 중에는 하루에 한 번 확인하며, 표준(RFC 9309)대로 가장 구체적인 규칙을 따릅니다.

코드는 MIT 라이선스입니다. 함께 들어 있는 네이버 나눔스퀘어 네오 글꼴은 SIL 오픈 폰트 라이선스를 따릅니다(`fonts/LICENSE.txt`). 테스트는 `python3 -m unittest`로 돌립니다.

---

# English

[한국어](#사각-sagak) · **English**

Groups Korean political and social news into stories, shows which of 26 outlets ran each one, and flags the stories one side of the press covered less than its habits predict ("진보/보수 매체가 덜 다룬").

## Install: one line

Paste one line into a terminal. It downloads sagak, runs it, and opens the page in your browser about half a minute later. It then updates every 10 minutes; press Ctrl+C to stop.

**macOS · Linux** (Terminal)

```sh
curl -L https://github.com/sl268/sagak/archive/main.tar.gz | tar -xzf - && cd sagak-main && python3 sagak.py --watch --open
```

**Windows** (PowerShell)

```powershell
curl.exe -L -o sagak.zip https://github.com/sl268/sagak/archive/main.zip; tar -xf sagak.zip; cd sagak-main; py sagak.py --watch --open
```

- Python 3.9 or later, no packages to install. Macs have it built in; if a window asks to install the developer tools the first time, install them and run the same line again. On Windows, if `py` is not found, install Python from [python.org](https://www.python.org/downloads/).
- On Windows, if an outlet such as 국민일보 fails with `CERTIFICATE_VERIFY_FAILED`, sagak visits that site once with `curl.exe` so Windows fetches the missing root certificate, then tries again. If it still fails, open the site once in a browser and run again.
- Everything runs on your own machine, inside the `sagak-main` folder.

## Update: one line

In the `sagak-main` folder:

```sh
python3 sagak.py --update      # on Windows: py sagak.py --update
```

It downloads the latest version from GitHub and replaces only the program files. Collected articles (`data/`) stay, and so does a `sources.csv` you have edited: the new one is saved beside it as `sources.csv.new`. If `--watch` is running, stop it with Ctrl+C, update, and start it again. If it says `--update` is not a known option, your copy predates it: run the install line once more.

## Use

In the `sagak-main` folder:

```sh
python3 sagak.py            # fetch once, rebuild the page (about half a minute)
python3 sagak.py --watch    # keep going: update every 10 minutes until you press Ctrl+C
python3 sagak.py --open     # open the page in your browser once it is built (works with --watch too)
python3 sagak.py --update   # install the latest version, then stop
```

The page is `data/index.html`; open it directly any time. On Windows, use `py` instead of `python3`.

Leave the page open and it keeps itself up to date. It reloads when you are not using it; if you are reading, it shows a button instead.

How live it is:

- **Who ran a story:** most outlets list an article within minutes, so with `--watch` the page runs about ten minutes behind. A story appears once seven outlets have run it (`SHOWN` in `sagak.py`). After 6 hours it stays only if it is flagged, or if more than half the outlets ran it, with the three sides weighing the same however many outlets each has (`MAIN`). A raw count would not be fair: a story every 보수 outlet skipped could reach at most 15 of 26, one every 진보 outlet skipped 18.
- **덜 다룬 flags:** never sooner than 6 hours after the first report. An outlet that has not written yet may still be writing, so until then a story sits under "방금 나온 이야기" with no verdict.
- **Visits:** `--watch 5` is the fastest setting. Each update is about 60 requests and 5 MB. If a site's robots.txt asks for a longer pause it gets one: 데일리안 is visited once an hour.

Gaps are fine if they are short. Most outlets list one to three days of articles, but a few (such as TV조선) list only the last 4–10 hours, and after a longer gap the tool has to answer "unknown" for them. If you would rather not keep it running, use cron every 4 hours or less:

```
0 */4 * * * cd /path/to/sagak && /path/to/python3 sagak.py
```

## How it decides

- **What is a story:** articles from the outlets' politics and society RSS feeds are grouped by TF-IDF over two-character pieces of the headline (counted twice) and the first 200 characters of feed text. No language model. Weather, obituaries, horoscopes, personnel lists and schedules are dropped by headline (`OFFTOPIC` in `sagak.py`).
- **Facts only:** opinion pieces (사설, 칼럼, 기고, 만평 and the like) and ads are not collected. They are known by a label at the very start or end of the headline ([사설], [OOO 칼럼] and so on, `OPINION`), and for 한겨레, 서울신문, 매일경제 and 동아일보, whose addresses mark opinion, also by the address (the `opinion` column of `sources.csv`, a regular expression). Opinion pieces already collected are deleted at the next update. So an outlet that covered a story only in an editorial counts as not having run it. Photo and video essays ([포토에세이], [영상에세이]) are kept, since pictures carry them, even where the address says opinion. Frequent columns whose names carry none of these words (지평선, 여의춘추, 오후여담, 뉴스와 시각, 뉴스룸에서, [포럼]) are caught by name. The label list and the address rules are this project's own.
- **Hanja headlines:** hanja are compared as Hangul. Each is read as its sound (李→이, 韓美→한미), and a single character with a fixed meaning also as the full word (北→북 and 북한, 與→여 and 여당), because Korean headlines write both. A surname written alone (曺, 李) also stands for the full name when the last 3 days of article texts clearly agree on one (曺→조희대). Reporters' bylines are not counted. The hanja tables and the name rule (`WORDS`, `NAMED`) are this project's own, not a published method. A card's title only loses its labels; the headlines in an opened card stay as published.
- **Titles:** a card's title is one of the story's own headlines. It is the one made of words 진보, 중도 and 보수 outlets all used that carries most of the story's key words (the 12 two-character pieces the sides shared most, `KEYS`). Among near-equals (at least 85% of the best score, `MARGIN`), each side's newest is taken and the highest-scoring of those is used, so a side with more outlets gets no more tries at being the newest. Words inside quotation marks count as shared only if other sides quoted them too. A question or exclamation mark costs a little (`ASK`). When a headline is scored, the outlet that wrote it is left out, and each outlet counts once however many headlines it ran. A side with only one outlet on the story does not vote on which words were shared: one outlet cannot show how its side put it, and its own headline would always pass its side's test. With each side cut to the same number of outlets (pages of 19 and 23 December 2026), the share of titles from each side moved only within chance. Labels at the very start or end ([속보], (종합2보), [쇼츠] and so on) are removed; nothing else is changed. The outlet is named under the title, and no title appears on two cards. The rule is this project's own, not a published method.
- **One card per event:** one event sometimes comes out as two cards. When more than 90% of their articles overlap, only the bigger one is kept; when two cards would pick the same title and share at least half of the smaller card's articles, they are taken as one event and merged into one card (`JOIN`). Cards that pick different titles are also merged when they have an article in common and their articles are at least 80% alike (cosine similarity of the TF-IDF of titles and text, `ALIKE`), the most alike pair first, comparing again with the merged card. An outlet that ran either counts as having run the merged card. When two cards stay separate but their articles are much alike (`TWIN`) and they began within 6 hours of each other, an outlet that ran only one of them counts on the other as "비슷한 기사만 있음" (only something similar), not as absent. These rules are this project's own.
- **Words each side added:** for each side, up to 3 words its outlets' headlines used that fewer than 15% of the story's other outlets used (`RARE`). Opened, the card lists every such word with the outlets that used it. Each outlet counts by the share of its headlines with the word, so one that ran many headlines does not come first. Words with digits, common words for time and the like (오늘, 있다, 어디 …, `FILLER`) and outlet names are left out. There is no score: on data from 21–23 December 2026, a number for how differently each side worded one story could not be told apart from chance. The method is this project's own.
- **Who ran it:** most outlets also publish a news sitemap listing everything on their site. Those headlines are matched against the stories, so a story filed under economy still counts.
- **Seat chart:** each story is drawn as a chamber with one square per outlet in five blocks from left to right (진보, 중도진보, 중도, 중도보수, 보수; the two leaning blocks in lighter colours), and every outlet always in the same seat. Filled means it ran the story, hollow means it did not, a small square means it ran only something similar, and a dot means there is no telling yet: the story is under 6 hours old, or the outlet was not being watched. When one side covered a story less, both of its blocks sit in black. Click a story to open it: the chamber grows to show every outlet by name, and every headline is listed side by side.
- **Who did not run it:** an outlet is marked hollow only if its lists were seen without a gap from the story's first report until at least 6 hours later, and nothing in them is about the same event. The 6 hours are counted from the second outlet to run it, so that one loosely matched old article cannot move the start back by days. A related article only counts as "similar" if its headline is close to one of the story's own headlines (`HEADLINE`); otherwise it is a different story on the same topic, and the outlet counts as not having run this one.
- **덜 다룬 (covered less):** see the next section.
- **Order:** 주요 뉴스 first: stories about 23 of the 26 outlets ran, the sides again weighing the same (`TOP`, 87%; a story 23 ran misses it only when the three missing include a 중도 outlet and no 보수 one). Then the flagged stories, the newest, and everything else by 치우침 (below), most one-sided first. Flagged stories are shown even when fewer than half the outlets ran them: a story one side skipped is missing those outlets by definition, and in the 2026-12-18 data no flagged story had more than 11.
- **통신사 제목과 거의 같음:** the headline nearly matches one 연합뉴스 or 뉴시스 ran earlier. A hint that it is wire copy, not proof.

The thresholds at the top of `sagak.py` were tuned on a single day of news (2026-12-16). The values for titles, merging, added words and the opinion filter (`MARGIN`, `KEYS`, `ASK`, `JOIN`, `RARE`, `FILLER`, `OPINION`) were checked on news from 16–23 December 2026.

## The "덜 다룬" formula

Counting heads is not fair here. There are 8 진보 outlets and 11 보수 ones, and some are small newsrooms that skip most stories: on 2026-12-17 the 진보 outlets together ran about two thirds as many of these stories as the 보수 ones. So the question is: *if lean made no difference, how unlikely is a split this lopsided?*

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
| 중도진보 | 노컷뉴스, JTBC, KBS, YTN | [1] [2] [4] |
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
- **Sources disagree:** KBS (labelled 중도진보: [1] and [4] put it on the progressive side, but [2] finds it shifts with the government, so the label may need to change when the government does) and MBN and SBS ([4] puts both on the conservative side).
- **Wikipedia only:** 서울신문, 국민일보, 세계일보, 매일경제, 한국경제, 뉴데일리, 데일리안.
- **Dated source:** YTN. Only [1] places it (on the progressive side), with data from 2022. YTN was privatized in 2024 with the Eugene Group as main shareholder, and on 2025-11-28 a first-instance court cancelled the approval of that takeover (Wikipedia). Its lean may have changed with its owner.
- **Leaning or not:** the sources mostly separate the two camps, not how far each outlet sits. JTBC and KBS are 중도진보 because [2] calls JTBC "more progressive or less conservative" and finds KBS shifts with the government. 중앙일보 and 매일경제 follow English Wikipedia ("moderate conservatism", "moderate"). 노컷뉴스, 한국경제 and YTN are judgement calls. Korean Wikipedia lists 세계일보 as 중도 and English Wikipedia calls 경향신문 "centre to centre-left", so either could move one step.

If you disagree, edit the file and run again. A `#` at the start of a line leaves that outlet out.

## Known limits

- Flags include plain routine news, not only political omissions. They say who ran a story, not why.
- One event sometimes shows up as two stories. Only pairs with nearly the same articles, the same title or much alike articles are merged. The other way round, linked news, such as two announcements from one summit, sometimes ends up on one card.
- Telling the same event from the same topic is rough. In a hand check of 105 related articles, about 1 in 14 of those counted as "did not run it" had in fact covered the event under a different headline, and about half of those still shown as "similar" were a different story.
- 조선일보, SBS, 세계일보, TV조선 and MBN are judged on their politics and society lists (plus MBN's latest headlines), not their whole sites.
- Left out on purpose: 시사IN, 미디어오늘, 민들레 and 펜앤마이크. Each ran fewer than 1 in 12 of the stories, so the formula gave their silence almost no weight, but on the page they showed as hollow squares on nearly every story, which made the 진보 side look thin. Their lines are kept in `sources.csv` behind a `#`.
- Hanja missing from the table are compared as they are. Who a surname stands for is learned from the last 3 days of articles, so when two people with the same surname are in the news at once, hanja headlines about the less-covered one get the other's name. On 2026-12-18, '金' in two headlines about 김민석 was read as 김혜경. When a new person comes up, the surname can be read as the earlier person until that name leaves the 3-day window.
- A column with neither a label nor a marked address can slip through.
- A card's title is still one outlet's words. While a story develops, a headline from an earlier stage ("논의", under discussion) can now and then be picked over a later one ("가결", passed). And the other way round, a late side story (someone visited somewhere) is sometimes picked over the headline with the main fact.
- Added words mix framing words (낮춘, 망신살) with plain extra detail (신형, 무기체계), and the tool cannot tell them apart. Choosing titles and added words match characters and words; they do not see meaning (negation, one word with two senses).
- Not included: MBC (robots.txt blocks everything but the Naver, Daum and Google search crawlers; Google News, YouTube, Naver News and Daum News, which carry MBC stories, block feed readers too), 뉴스1 and 쿠키뉴스 (refuse the request), 민중의소리 (its server's encryption is too old to connect to).

## Copyright

This repository contains code and labels only, no articles. Fetched headlines and excerpts stay in `data/`, which git ignores. **Do not commit or host that folder.** The articles belong to their publishers, and some feeds (SBS, for one) state that they are for personal readers only and may not be republished. robots.txt is checked on every run, and once a day under `--watch`, and read as RFC 9309 says: the most specific rule wins.

Code is MIT licensed. The bundled typeface, 나눔스퀘어 네오 by NAVER, is under the SIL Open Font License; see `fonts/LICENSE.txt`. Run the tests with `python3 -m unittest`.
