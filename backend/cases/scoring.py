import re
import unicodedata


def _fold(value):
    text = unicodedata.normalize('NFKD', value or '')
    text = ''.join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r'\s+', ' ', text).strip().lower()


def _words(text):
    return re.findall(r"[A-Za-zÀ-ÿ0-9']+", text or '')


_KIND_NAMES = {
    'cause': 'cause',
    'mech': 'mécanisme',
    'sign': 'signe',
    'cons': 'conséquence',
}


def node_label(raw):
    if isinstance(raw, dict):
        return str(raw.get('label') or '').strip()
    return str(raw or '').strip()


def map_text(nodes):
    parts = []
    for raw in nodes or []:
        label = node_label(raw)
        if not label:
            continue
        kind = raw.get('kind') if isinstance(raw, dict) else ''
        name = _KIND_NAMES.get(kind)
        parts.append(f'{name} : {label}' if name else label)
    return ', '.join(parts)


def score_attempt(case, attempt):
    expected = [_fold(k) for k in (case.expected_keywords or [])]
    given = [_fold(k) for k in (attempt.keywords or [])]
    hits = [k for k in expected if k in given]
    extras = [k for k in given if k not in expected]
    missed = [k for k in (case.expected_keywords or []) if _fold(k) not in given]
    kw_rate = (len(hits) / len(expected)) if expected else 0

    count = len(_words(attempt.summary))
    if 50 <= count <= 400:
        summary_rate = 1
    elif count == 0:
        summary_rate = 0
    else:
        summary_rate = min(count / 50, 1) * 0.7

    nodes = [label for label in (node_label(raw) for raw in (attempt.map_nodes or [])) if label]
    map_rate = min(len(nodes) / 4, 1) if nodes else 0

    diagnosis = _fold(attempt.diagnosis)
    expected_dx = _fold(case.expected_diagnosis)
    if diagnosis and expected_dx and expected_dx in diagnosis:
        dx_rate = 1
    elif diagnosis:
        dx_rate = 0.35
    else:
        dx_rate = 0

    axes = {
        'keywords': round(case.weight_keywords * kw_rate, 1),
        'summary': round(case.weight_summary * summary_rate, 1),
        'map': round(case.weight_map * map_rate, 1),
        'diagnosis': round(case.weight_diagnosis * dx_rate, 1),
    }
    total = round(sum(axes.values()), 1)
    return {
        'auto_score': total,
        'axis_scores': axes,
        'keyword_hits': hits,
        'keyword_missed': missed,
        'keyword_extra': extras,
        'word_count': count,
    }
