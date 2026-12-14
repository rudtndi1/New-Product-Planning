"""CSV 자료 해석, 글자 수 제한 표본 추출, 근거 가격 처리."""
import csv
import io
import json
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from urllib.parse import urlsplit


def decode_bytes(raw):
    for encoding in ('utf-8-sig', 'cp949'):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            pass
    raise ValueError('자료의 문자 인코딩을 확인해 주세요. UTF-8과 CP949를 지원합니다.')


def norm(value):
    return ' '.join(str(value or '').split()).casefold()


def pick(names, aliases):
    fields = {norm(name).replace(' ', ''): name for name in names}
    for alias in aliases:
        if alias in fields:
            return fields[alias]
    for key, name in fields.items():
        if any(alias in key for alias in aliases if len(alias) > 1):
            return name
    return None


def parse_rows(text):
    text = text.lstrip('\ufeff')
    if not text.strip() or text.lstrip().startswith(('{', '[', '<')):
        raise ValueError('데이터 응답이 CSV가 아닙니다. 데이터 API의 권한과 형식을 확인해 주세요.')
    csv.field_size_limit(max(csv.field_size_limit(), len(text)))
    reader = csv.DictReader(io.StringIO(text, newline=''), strict=True)
    names = reader.fieldnames or []
    body = pick(names, ('본문', '내용', 'content', 'contents', 'text', 'body'))
    if not body:
        raise ValueError('CSV에 본문 열이 없어요. 원본의 날짜·본문·원문 링크 열 구조를 확인해 주세요.')
    columns = {
        'body': body, 'title': pick(names, ('제목', 'title', 'subject')),
        'id': pick(names, ('게시물id', '문서id', 'doc_id', '게시물번호', '번호', 'index', 'id')),
        'date': pick(names, ('날짜', '작성일', '등록일', 'date', 'created_at')),
        'link': pick(names, ('원문링크', '링크', 'url', 'link', '원문주소')),
        'src': pick(names, ('출처', 'source', 'src', '채널', '사이트')),
    }
    rows = []
    for index, record in enumerate(reader, 1):
        if None in record:
            raise ValueError('CSV 열 수가 헤더와 일치하지 않습니다. 따옴표와 쉼표 구분을 확인해 주세요.')
        row = {key: (record.get(column) or '').strip() for key, column in columns.items()}
        row['ref'] = f'R{index:06d}'
        row['record'] = index
        row['search'] = ' '.join(str(v or '') for v in record.values())
        rows.append(row)
    return rows


def filter_rows(rows, item):
    keyword = norm(item)
    return [r for r in rows if not keyword or keyword in norm(r['search'])]


def serialize_row(row):
    values = {k: row.get(k, '') for k in ('ref', 'id', 'date', 'title', 'body', 'link')}
    return json.dumps(values, ensure_ascii=False, separators=(',', ':'))


def sample_records(rows, limit):
    if limit < 1:
        raise ValueError('표본 글자 수 한도는 1 이상이어야 해요.')
    reasons = {'본문 없음': 0, '한도 초과(한 행이 한도보다 큼)': 0, '표본 한도로 미포함': 0}
    candidates = []
    for row in rows:
        if not row['body']:
            reasons['본문 없음'] += 1
            continue
        block = serialize_row(row)
        if len(block) > limit:
            reasons['한도 초과(한 행이 한도보다 큼)'] += 1
        else:
            candidates.append((row, block))
    n = len(candidates)
    if not n:
        return [], reasons
    def evenly(k):
        if k == 1:
            return [candidates[n // 2]]
        return [candidates[i * (n - 1) // (k - 1)] for i in range(k)]
    # Every candidate fits on its own. A bounded search never stalls on a long row.
    best = evenly(1)
    lo, hi = 2, n
    while lo <= hi:
        mid = (lo + hi) // 2
        sample = evenly(mid)
        if sum(len(block) for _, block in sample) + mid - 1 <= limit:
            best, lo = sample, mid + 1
        else:
            hi = mid - 1
    reasons['표본 한도로 미포함'] = n - len(best)
    return best, reasons


def sample_rows(rows, limit):
    sample, reasons = sample_records(rows, limit)
    return [block for _, block in sample], reasons


def load_prices(path):
    if not path or not Path(path).is_file():
        return {}
    reader = csv.DictReader(io.StringIO(decode_bytes(Path(path).read_bytes())), strict=True)
    columns = {str(c).strip(): c for c in reader.fieldnames or []}
    if not all(c in columns for c in ('상품명', '판매처', '판매가')):
        raise ValueError('가격 CSV에 상품명, 판매처, 판매가 열이 필요합니다.')
    prices = {}
    for row in reader:
        name, seller, price = [(row.get(columns[c]) or '').strip() for c in ('상품명', '판매처', '판매가')]
        price = price.removesuffix('원').replace(',', '').strip()
        if name and seller and price.isascii() and price.isdigit() and len(price) < 15 and int(price) > 0:
            prices.setdefault(name, []).append((seller, int(price)))
    return prices


def matched_prices(prices, item, sample):
    if item:
        return {name: values for name, values in prices.items() if norm(name) == norm(item)}
    texts = [norm(row['title'] + ' ' + row['body']) for row, _ in sample]
    return {name: values for name, values in prices.items() if any(norm(name) in text for text in texts)}


def cost_floor(cost, margin):
    if not 0 <= margin < 1:
        raise ValueError('목표 마진율은 0 이상 1 미만이어야 합니다.')
    if not cost:
        return None
    return int((Decimal(str(cost)) / (1 - Decimal(str(margin)))).to_integral_value(rounding=ROUND_CEILING))


def source_label(link):
    try:
        url = urlsplit(link)
        if url.scheme in ('https', 'http') and url.netloc and not any(c in link for c in '\r\n <>'):
            return '[원문 보기](' + link.replace('(', '%28').replace(')', '%29') + ')'
    except ValueError:
        pass
    return '링크 미제공 · 원본 CSV 참조'
