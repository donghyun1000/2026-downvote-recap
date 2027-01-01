"""통계 계산. Django 없이 쓸 수 있어서 바깥의 분석 코드도 이 파일을 함께 쓴다"""
from statistics import NormalDist

Z = NormalDist().inv_cdf(0.975)


def rate(k, n):
    """n건 중 k건의 비율(%)과 95% 신뢰구간(Wilson). n이 0이면 비율은 None"""
    if not n:
        return {'count': k, 'total': n, 'rate': None, 'low': None, 'high': None}
    p, d = k / n, 1 + Z**2 / n
    center = (p + Z**2 / (2 * n)) / d
    half = Z * (p * (1 - p) / n + Z**2 / (4 * n**2)) ** 0.5 / d
    low, high = max(0, center - half), min(1, center + half)
    return {'count': k, 'total': n, 'rate': round(p * 100, 1), 'low': round(low * 100, 1), 'high': round(high * 100, 1)}


def average(rates):
    """여러 rate()의 평균(%)과 95% 신뢰구간. 하나씩 같은 무게로 세서 리뷰가 많은 게임 쪽으로 끌려가지 않는다

    - total이 0인 것은 뺀다. count와 total은 합계라서, rate는 count / total과 다르다
    - 신뢰구간은 각각의 Wilson 구간을 합쳐서 구한다(MOVER). 다른 게임을 골랐을 때의 차이는 담지 않는다
    """
    seen = [r for r in rates if r['total']]
    if not seen:
        return rate(0, 0)
    n = len(seen)
    mean = sum(r['count'] / r['total'] for r in seen) / n * 100
    low = mean - sum((r['rate'] - r['low'])**2 for r in seen) ** 0.5 / n
    high = mean + sum((r['high'] - r['rate'])**2 for r in seen) ** 0.5 / n
    return {'count': sum(r['count'] for r in seen), 'total': sum(r['total'] for r in seen),
            'rate': round(mean, 1), 'low': round(low, 1), 'high': round(high, 1)}


def decompose(before, after):
    """두 기간의 추천 비율 차이를 겹치지 않는 묶음별 몫(%p)으로 나눈다

    before, after = {묶음 이름: (추천 수, 리뷰 수)}
    - 비율 몫: 묶음 안에서 추천 비율이 바뀐 만큼. 평균 비중 × 추천 비율 변화
    - 비중 몫: 묶음의 크기가 바뀐 만큼. 비중 변화 × (묶음의 평균 추천 비율 - 전체 평균 추천 비율)
    두 몫을 모두 더하면 전체 차이와 같다. 계산을 나눈 것일 뿐, 원인을 뜻하지 않는다.
    """
    n0, n1 = sum(n for _, n in before.values()), sum(n for _, n in after.values())
    if not n0 or not n1:
        return None
    r0, r1 = sum(k for k, _ in before.values()) / n0, sum(k for k, _ in after.values()) / n1
    groups = []
    for name in before:
        (k0, m0), (k1, m1) = before[name], after[name]
        s0, s1 = m0 / n0, m1 / n1
        # 한쪽 기간에 리뷰가 없으면 추천 비율은 그대로였다고 보고, 크기 변화로만 계산한다
        p0 = k0 / m0 if m0 else (k1 / m1 if m1 else 0)
        p1 = k1 / m1 if m1 else p0
        by_rate = (s0 + s1) / 2 * (p1 - p0)
        by_share = (s1 - s0) * ((p0 + p1) / 2 - (r0 + r1) / 2)
        groups.append({
            'name': name, 'before': rate(k0, m0), 'after': rate(k1, m1),
            'share_before': round(s0 * 100, 1), 'share_after': round(s1 * 100, 1),
            'by_rate': round(by_rate * 100, 2), 'by_share': round(by_share * 100, 2),
            'change': round((by_rate + by_share) * 100, 2),
        })
    return {'change': round((r1 - r0) * 100, 2), 'groups': groups}


def score(predicted, gold, attributes):
    """속성별 정확도. predicted, gold = {리뷰 번호: 불만 속성 집합}. 양쪽에 다 있는 리뷰만 비교한다"""
    ids = predicted.keys() & gold.keys()
    result = []
    for a in attributes:
        hit = sum(a in predicted[i] and a in gold[i] for i in ids)
        said, real = sum(a in predicted[i] for i in ids), sum(a in gold[i] for i in ids)
        result.append({
            'attribute': a,
            'precision': rate(hit, said),  # 있다고 한 것 중 맞은 비율
            'recall': rate(hit, real),     # 실제로 있는 것 중 찾아낸 비율
            'f1': round(2 * hit / (said + real) * 100, 1) if said + real else None,
        })
    return {'compared': len(ids), 'attributes': result}
