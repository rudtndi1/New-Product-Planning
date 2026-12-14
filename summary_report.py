"""AI 없이 표본에서 만드는 데이터 요약 보고서 (규칙 기반).

문장을 만들지 않고, 자료에서 바로 세어 확인되는 값만 적는다.
"""
import re
from collections import Counter

STOP = {
    '그리고', '하지만', '그래서', '이런', '저런', '있는', '없는', '합니다', '입니다',
    '정도', '때문', '경우', '대한', '위해', '에서', '으로', '하고', '해서', '그냥',
    '너무', '진짜', '완전', '이거', '저거', '저는', '제가', '있습니다', '없습니다',
    '이웃추가', '본문', '복사', 'URL', '시간', '기타', '기능', '바로', '다음', '지금',
}

WORD = re.compile(r'[가-힣]{2,}|[A-Za-z]{2,}')


def _words(text):
    return [w for w in WORD.findall(text or '') if w not in STOP]


def _dates(rows):
    values = sorted(r['date'] for r in rows if r['date'])
    return values[0], values[-1], len(values) if values else 0


def _table(header, body):
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    lines += ['| ' + ' | '.join(str(c).replace('|', '／') for c in cells) + ' |' for cells in body]
    return lines


def facts_block(rows, matches, sample, scope):
    """AI 프롬프트에 넣을 확인값. 자료에서 바로 센 숫자만 담는다."""
    lines = ['[자료 확인값]', f'- 자료 범위: {scope}']
    first, last, dated = _dates(rows)
    lines.append(f'- 날짜 범위: {first} ~ {last} (날짜가 있는 행 {dated:,}건)' if dated else '- 날짜 범위: 없음')
    sources = Counter((r['src'] or '표기 없음') for r in rows)
    lines.append('- 출처 분포: ' + ', '.join(f'{n} {c:,}건' for n, c in sources.most_common(5)))
    words = Counter()
    for row, _ in sample:
        words.update(set(_words(row['title'] + ' ' + row['body'][:600])))
    if words:
        lines.append('- 표본 낱말 상위: ' + ', '.join(f'{w} {c}건' for w, c in words.most_common(10)))
    empty = sum(1 for row, _ in sample if not (row['title'] or row['body']).strip())
    lines.append(f'- 본문·제목이 빈 표본 행: {empty}건')
    return '\n'.join(lines) + '\n'


def build_summary(item, purpose, rows, matches, sample, prices, minimum, scope):
    """Markdown 본문을 만든다. AI 를 쓰지 않는다."""
    out = ['## 1. 자료 개요', '']
    out.append(f'- 분석 목적: {purpose}')
    out.append(f'- 자료 범위: {scope}')
    first, last, dated = _dates(rows)
    if dated:
        out.append(f'- 날짜 범위: {first} ~ {last} (날짜가 있는 행 {dated:,}건)')
    else:
        out.append('- 날짜 범위: 날짜 값이 있는 행이 없습니다.')

    sources = Counter((r['src'] or '표기 없음') for r in rows)
    out += ['', '## 2. 출처 분포', '']
    out += _table(('출처', '건수', '비율'),
                  [(name, f'{count:,}', f'{count / max(len(rows), 1):.1%}')
                   for name, count in sources.most_common(8)])

    words = Counter()
    for row, _ in sample:
        words.update(set(_words(row['title'] + ' ' + row['body'][:600])))
    out += ['', '## 3. 표본에서 많이 나온 낱말', '']
    if words:
        out += _table(('낱말', '표본에서 나온 건수'),
                      [(w, f'{c:,}') for w, c in words.most_common(12)])
        out.append('')
        out.append('표본 행에 그 낱말이 있는 건수입니다. 늘어난 추세나 판매량은 아닙니다.')
    else:
        out.append('셀 낱말이 없습니다.')

    out += ['', '## 4. 표본 예시', '']
    for row, _ in sample[:5]:
        title = (row['title'] or row['body'][:60] or '제목 없음').replace('\n', ' ')
        out.append(f'- {row["ref"]} · {row["date"] or "날짜 없음"} · {title}')
    out.append('')
    out.append('전체 표본의 원문은 아래 표와 원본 CSV 에서 확인하세요.')

    out += ['', '## 5. 원가 기준선', '']
    out.append(f'- {minimum}')
    if prices:
        out.append('- 관측 가격이 있는 상품: ' + ', '.join(prices))
    else:
        out.append('- 관측 가격 없음 · 동일 상품의 판매처·판매가·배송비를 직접 조사해야 합니다.')

    out += ['', '## 6. 이 보고서의 한계', '']
    out.append('- AI 해석이 아닙니다. 트렌드 판단, 타깃, 실행 일정은 넣지 않았습니다.')
    out.append('- 건수는 자료에 적힌 값만 센 것입니다. 판매량, 점유율, 성능은 자료에 없습니다.')
    out.append('- 문장형 기획안이 필요하면 CLOVA Studio 키(AI_KEY)를 넣고 다시 실행하세요.')
    return '\n'.join(out)
