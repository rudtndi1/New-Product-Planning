"""네이버 API HUB 검색 트렌드로 건자재 품목의 최근 수요 변화를 계산한다.

키는 환경변수(HUB_KEY_ID / HUB_KEY_SECRET) 또는 .env 에서만 읽는다.
검색 결과를 외부 AI 로 보내지 않는다.
"""
import datetime
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

HUB_URL = 'https://naverapihub.apigw.ntruss.com/search-trend/v1/search'
ITEMS = ['실링팬', '다운라이트', '센서등', '수전', '비데', '환풍기', '단열벽지', '문풍지']
BATCH = 5          # 한 요청에 넣는 품목 수 (API 한도)
BACK_DAYS = 391    # 최근 7·28일과 작년 같은 기간을 한 번에 받는 범위
TIMEOUT = 60


class HubError(Exception):
    """API HUB 호출 실패. 상태 코드와 원인 문구를 보관한다."""

    def __init__(self, status, message):
        self.status = status
        self.message = message
        label = f'상태 코드 {status}' if isinstance(status, int) else str(status)
        super().__init__(f'{label} · {message}')


def load_dotenv(path='.env'):
    """같은 폴더의 .env 를 읽어 환경변수로 올린다 (이미 있는 값은 두지 않는다)."""
    file = Path(path)
    if not file.is_file():
        return
    for line in file.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        name, value = line.split('=', 1)
        os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def keys():
    return (os.environ.get('HUB_KEY_ID', '').strip(),
            os.environ.get('HUB_KEY_SECRET', '').strip())


def _post(items, start, end, key_id, key_secret):
    body = {
        'startDate': str(start),
        'endDate': str(end),
        'timeUnit': 'date',
        'keywordGroups': [{'groupName': item, 'keywords': [item]} for item in items],
    }
    request = urllib.request.Request(HUB_URL, data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
    request.add_unredirected_header('X-NCP-APIGW-API-KEY-ID', key_id)
    request.add_unredirected_header('X-NCP-APIGW-API-KEY', key_secret)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            payload = json.loads(response.read().decode('utf-8'))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode('utf-8', 'replace')
        exc.close()
        raise HubError(exc.code, _reason(detail)) from None
    except (OSError, ValueError):
        raise HubError('연결 실패', 'API HUB 에 연결하지 못했습니다. 네트워크와 방화벽을 확인하세요.') from None
    groups = payload.get('results')
    if not isinstance(groups, list) or not groups:
        raise HubError('응답 형식', '검색 트렌드 결과(results)가 비어 있습니다.')
    series = {}
    for group in groups:
        points = group.get('data') or []
        series[group.get('title') or group.get('keyword')] = {
            str(point.get('period'))[:10]: float(point.get('ratio') or 0) for point in points
        }
    return series


def probe():
    """키 확인용: 검색 트렌드를 1회 호출하고 상태 코드와 응답 본문을 출력한다."""
    key_id, key_secret = keys()
    end = datetime.date.today() - datetime.timedelta(days=1)
    body = {
        'startDate': str(end - datetime.timedelta(days=6)),
        'endDate': str(end),
        'timeUnit': 'date',
        'keywordGroups': [{'groupName': ITEMS[0], 'keywords': [ITEMS[0]]}],
    }
    request = urllib.request.Request(HUB_URL, data=json.dumps(body).encode(),
                                     headers={'Content-Type': 'application/json'})
    request.add_unredirected_header('X-NCP-APIGW-API-KEY-ID', key_id)
    request.add_unredirected_header('X-NCP-APIGW-API-KEY', key_secret)
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            print('STATUS', response.status)
            print(response.read().decode('utf-8', 'replace')[:600])
    except urllib.error.HTTPError as exc:
        print('STATUS', exc.code)
        print(exc.read().decode('utf-8', 'replace')[:600])
        exc.close()
    except OSError:
        print('STATUS 연결 실패')


def _reason(detail):
    try:
        payload = json.loads(detail)
    except ValueError:
        return detail.strip()[:200] or '응답 본문이 비어 있습니다.'
    error = payload.get('error') or {}
    message = error.get('message') or payload.get('message') or detail
    code = error.get('errorCode') or error.get('code')
    return f'{message}' + (f' (errorCode {code})' if code else '')


def fetch(days=BACK_DAYS):
    """품목별 날짜별 검색 비율을 가져온다. 기준일은 어제다."""
    key_id, key_secret = keys()
    if not key_id or not key_secret:
        raise HubError('설정 필요', 'HUB_KEY_ID 와 HUB_KEY_SECRET 이 없습니다. .env 또는 앱 환경변수에 넣어 주세요.')
    end = datetime.date.today() - datetime.timedelta(days=1)
    start = end - datetime.timedelta(days=days)
    series, failed = {}, []
    for index in range(0, len(ITEMS), BATCH):
        batch = ITEMS[index:index + BATCH]
        try:
            series.update(_post(batch, start, end, key_id, key_secret))
        except HubError as exc:
            failed.append(f'{", ".join(batch)} → {exc}')
    if not series:
        raise HubError('호출 실패', ' | '.join(failed) or '결과를 받지 못했습니다.')
    return series, end, failed


def _mean(values):
    return sum(values) / len(values) if values else None


def _window(points, end, back, length):
    start = end - datetime.timedelta(days=back + length - 1)
    days = [(start + datetime.timedelta(days=i)).isoformat() for i in range(length)]
    values = [points[d] for d in days if d in points]
    return _mean(values), len(values)


def _growth(recent, base):
    if recent is None or base is None or base == 0:
        return None
    return (recent / base - 1) * 100


def rows(series, end):
    """품목별 7일·28일 증감률과 작년 같은 기간 대비를 계산한다."""
    out = []
    for item in ITEMS:
        points = series.get(item) or {}
        last7, n7 = _window(points, end, 0, 7)
        prev7, _ = _window(points, end, 7, 7)
        last28, n28 = _window(points, end, 0, 28)
        prev28, _ = _window(points, end, 28, 28)
        yoy7, _ = _window(points, end, 364, 7)
        yoy28, _ = _window(points, end, 364, 28)
        out.append({
            '품목': item,
            '최근 7일 평균': last7,
            '7일 증감률(%)': _growth(last7, prev7),
            '28일 증감률(%)': _growth(last28, prev28),
            '작년 7일 대비(%)': _growth(last7, yoy7),
            '작년 28일 대비(%)': _growth(last28, yoy28),
            '관측 일수(7일)': n7,
            '관측 일수(28일)': n28,
        })
    ranked = sorted(out, key=lambda r: (r['7일 증감률(%)'] is None,
                                        -(r['7일 증감률(%)'] or 0)))
    return ranked
