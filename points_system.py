import json
from datetime import date
from pathlib import Path


DEFAULT_PROFILE = {
    'total_points': 0,
    'total_searches': 0,
    'last_search_date': '',
    'daily_searches': 0,
    'history': [],
}


def load_profile(profile_path):
    profile_path = Path(profile_path)
    if not profile_path.exists():
        return dict(DEFAULT_PROFILE)

    try:
        with profile_path.open('r', encoding='utf-8') as f:
            raw = json.load(f)
    except Exception:
        return dict(DEFAULT_PROFILE)

    profile = dict(DEFAULT_PROFILE)
    profile.update(raw)
    if not isinstance(profile.get('history'), list):
        profile['history'] = []
    return profile


def save_profile(profile_path, profile):
    profile_path = Path(profile_path)
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    with profile_path.open('w', encoding='utf-8') as f:
        json.dump(profile, f, ensure_ascii=False, indent=2)


def compute_points(_bfs_path, _dijkstra_result, _is_first_today):
    """1 recherche = 1 point."""
    return {
        'earned': 1,
        'base': 1,
        'stops_bonus': 0,
        'correspond_bonus': 0,
        'first_today_bonus': 0,
        'correspondences': 0,
    }


def register_search(profile, city, depart, arrivee, dijkstra_result, points_info):
    today = date.today().isoformat()

    if profile.get('last_search_date') != today:
        profile['daily_searches'] = 0

    profile['last_search_date'] = today
    profile['daily_searches'] = int(profile.get('daily_searches', 0)) + 1
    profile['total_searches'] = int(profile.get('total_searches', 0)) + 1
    profile['total_points'] = int(profile.get('total_points', 0)) + int(points_info['earned'])

    total_time = None
    if dijkstra_result is not None:
        total_time = dijkstra_result.get('total_seconds')

    history = profile.get('history', [])
    history.insert(
        0,
        {
            'date': today,
            'city': city,
            'depart': depart,
            'arrivee': arrivee,
            'points': points_info['earned'],
            'time_seconds': total_time,
            'correspondences': points_info.get('correspondences', 0),
        },
    )
    profile['history'] = history[:30]
    return profile
