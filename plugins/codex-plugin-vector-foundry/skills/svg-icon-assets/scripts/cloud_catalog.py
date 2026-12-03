"""Resolve cloud services and regions against the installed catalog snapshots."""
import json
from pathlib import Path

PROVIDERS = {
    'aws': ('aws', 'amazon web services', 'amazon'),
    'azure': ('azure', 'microsoft azure', 'microsoft'),
    'gcp': ('gcp', 'google cloud platform', 'google cloud'),
    'oci': ('oci', 'oracle cloud infrastructure', 'oracle cloud', 'oracle'),
}
REFERENCES = Path(__file__).resolve().parents[1] / 'references'


def records(kind):
    if kind == 'service':
        return json.loads((REFERENCES / 'boardCloudServices.json').read_text(encoding='utf-8'))
    locations = json.loads((REFERENCES / 'boardCloudLocations.json').read_text(encoding='utf-8'))
    return [
        dict(zip(('provider', 'id', 'name', 'kind', 'region'), row))
        for row in locations
    ]


def search(kind, query, normalize, provider=None, limit=20):
    normalized = normalize(query)
    if not normalized:
        raise ValueError('Query must contain a name, alias or identifier')
    if provider is None:
        for key, names in PROVIDERS.items():
            matched = next((name for name in names if normalized.startswith(name + ' ')), None)
            if matched:
                normalized = normalized.removeprefix(matched + ' ')
                provider = key
                break
    query_words = set(normalized.split())
    ranked = []
    for record in records(kind):
        key = record['provider']
        if provider and key != provider:
            continue
        candidates = [record['id'], record['name'], *record.get('aliases', [])]
        names = {normalize(name) for name in candidates}
        for name in tuple(names):
            for qualifier in PROVIDERS[key]:
                names.add(name.removeprefix(qualifier + ' '))
        score = 2 if normalized in names else 1 if any(
            query_words <= set(name.split()) for name in names
        ) else 0
        if score:
            ranked.append((score, record))
    ranked.sort(key=lambda match: (-match[0], match[1]['provider'], match[1]['id']))
    exact = sum(score == 2 for score, _ in ranked)
    return {
        'status': 'exact' if exact == 1 else 'ambiguous' if exact > 1 else 'candidates' if ranked else 'not_found',
        'matches': len(ranked),
        'results': [record for _, record in ranked[:limit]],
    }
