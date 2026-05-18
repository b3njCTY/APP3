import json
from pathlib import Path

from graphe import (
    DEFAULT_TRANSFER_TIME,
    ajouter_correspondance,
    ajouter_liaison,
    ajouter_station,
    creer_reseau,
)


def _normaliser_lignes(raw):
    """Accepte 'lines' (EN) ou 'lignes' (FR)."""
    raw_lines = raw.get('lines')
    if raw_lines is None:
        raw_lines = raw.get('lignes', {})

    lines = {}
    for line_id, info in raw_lines.items():
        if isinstance(info, dict):
            stations = list(info.get('stations', []))
            line_name = info.get('nom') or info.get('name') or f'Ligne {line_id}'
            line_color = info.get('couleur') or info.get('color') or 'bleu'
        elif isinstance(info, list):
            stations = list(info)
            line_name = f'Ligne {line_id}'
            line_color = 'bleu'
        else:
            stations = []
            line_name = f'Ligne {line_id}'
            line_color = 'bleu'

        lines[str(line_id)] = {
            'name': str(line_name),
            'color': str(line_color),
            'stations': stations,
        }

    return lines


def _normaliser_connexions(raw, lines):
    """Accepte 'connections' (EN) ou 'connexions' (FR)."""
    raw_connections = raw.get('connections')
    if raw_connections is None:
        raw_connections = raw.get('connexions', [])

    connexions = []

    if isinstance(raw_connections, list):
        for conn in raw_connections:
            if not isinstance(conn, dict):
                continue

            depart = conn.get('from', conn.get('depart'))
            arrivee = conn.get('to', conn.get('arrivee'))
            ligne = conn.get('line', conn.get('ligne'))
            temps = conn.get('time', conn.get('temps', raw.get('temps_moyen', DEFAULT_TRANSFER_TIME)))

            if not depart or not arrivee or not ligne:
                continue

            try:
                temps = int(temps)
            except Exception:
                temps = DEFAULT_TRANSFER_TIME

            item = {
                'from': depart,
                'to': arrivee,
                'line': str(ligne),
                'time': temps,
            }

            if 'directed' in conn:
                item['directed'] = bool(conn['directed'])

            connexions.append(item)
            
    if not connexions:
        temps_moyen = int(raw.get('temps_moyen', DEFAULT_TRANSFER_TIME))
        for line_id, line_info in lines.items():
            stations = line_info.get('stations', [])
            for i in range(len(stations) - 1):
                connexions.append(
                    {
                        'from': stations[i],
                        'to': stations[i + 1],
                        'line': line_id,
                        'time': temps_moyen,
                    }
                )

    return connexions


def _normaliser_correspondances(raw):
    """Accepte 'correspondences' (EN) ou 'correspondances' (FR)."""
    raw_corr = raw.get('correspondences')
    if raw_corr is None:
        raw_corr = raw.get('correspondances', [])

    corr = []
    if isinstance(raw_corr, list):
        for item in raw_corr:
            if not isinstance(item, dict):
                continue

            station = item.get('station')
            lignes = item.get('lines', item.get('lignes', []))
            temps = item.get('time', item.get('temps', DEFAULT_TRANSFER_TIME))

            if not station:
                continue

            try:
                temps = int(temps)
            except Exception:
                temps = DEFAULT_TRANSFER_TIME

            corr.append(
                {
                    'station': station,
                    'lines': [str(x) for x in lignes],
                    'time': temps,
                }
            )

    return corr


def _reseau_depuis_raw(raw):
    city = raw.get('city') or raw.get('nom') or 'Inconnue'
    directed = bool(raw.get('directed', raw.get('oriente', False)))

    lines = _normaliser_lignes(raw)
    if not lines:
        raise ValueError('Fichier JSON sans lignes exploitables')

    connexions = _normaliser_connexions(raw, lines)
    correspondances = _normaliser_correspondances(raw)

    reseau = creer_reseau(city)
    reseau['lines'] = lines

    for _, info in lines.items():
        for station in info.get('stations', []):
            ajouter_station(reseau, station)

    for conn in connexions:
        ajouter_liaison(
            reseau=reseau,
            depart=conn['from'],
            arrivee=conn['to'],
            temps=conn['time'],
            ligne=conn['line'],
            oriente=conn.get('directed', directed),
        )

    for c in correspondances:
        ajouter_correspondance(
            reseau=reseau,
            station=c['station'],
            lignes=c['lines'],
            temps=c['time'],
        )

    return reseau


def charger_reseau(path):
    with Path(path).open('r', encoding='utf-8') as f:
        raw = json.load(f)
    return _reseau_depuis_raw(raw)


def charger_reseaux_dossier(data_dir):
    data_dir = Path(data_dir)
    reseaux = {}

    if not data_dir.exists():
        return reseaux

    ignored = {'student_points.json', 'points_profile.json'}

    for json_file in sorted(data_dir.glob('*.json')):
        if json_file.name in ignored:
            continue

        try:
            reseaux[json_file.stem] = charger_reseau(json_file)
        except Exception as e:
            print(f'Impossible de charger {json_file.name}: {e}')

    return reseaux


def charger_reseaux_application(base_dir):
    """
    Charge les réseaux depuis:
    1) base_dir/data/*.json
    2) base_dir/*.json (fallback)
    """
    base_dir = Path(base_dir)
    reseaux = {}

    reseaux.update(charger_reseaux_dossier(base_dir / 'data'))

    ignored = {'student_points.json', 'points_profile.json'}
    for json_file in sorted(base_dir.glob('*.json')):
        if json_file.name in ignored:
            continue

        key = json_file.stem
        if key in reseaux:
            continue

        try:
            reseaux[key] = charger_reseau(json_file)
        except Exception:
            continue

    return reseaux
