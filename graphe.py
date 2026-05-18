INFINITY = float('inf')
DEFAULT_TRANSFER_TIME = 120


def creer_reseau(city):
    """Crée la structure de base d'un réseau."""
    return {
        'city': city,
        'graph': {},
        'lines_by_station': {},
        'correspondances': {},
        'lines': {},
    }


def ajouter_station(reseau, station):
    if station not in reseau['graph']:
        reseau['graph'][station] = []
    if station not in reseau['lines_by_station']:
        reseau['lines_by_station'][station] = set()


def ajouter_liaison(reseau, depart, arrivee, temps, ligne, oriente=False):
    """Ajoute une liaison entre deux stations."""
    ajouter_station(reseau, depart)
    ajouter_station(reseau, arrivee)

    ligne = str(ligne)
    temps = int(temps)

    reseau['lines_by_station'][depart].add(ligne)
    reseau['lines_by_station'][arrivee].add(ligne)

    reseau['graph'][depart].append({'to': arrivee, 'time': temps, 'line': ligne})

    if not oriente:
        reseau['graph'][arrivee].append({'to': depart, 'time': temps, 'line': ligne})


def ajouter_correspondance(reseau, station, lignes, temps=DEFAULT_TRANSFER_TIME):
    """Définit le temps de correspondance pour une station."""
    ajouter_station(reseau, station)
    reseau['correspondances'][station] = {
        'lines': set(str(x) for x in lignes),
        'time': int(temps),
    }


def temps_correspondance(reseau, station, ancienne_ligne, nouvelle_ligne):
    """Retourne le temps de changement de ligne à la station."""
    if ancienne_ligne is None or ancienne_ligne == nouvelle_ligne:
        return 0

    if station in reseau['correspondances']:
        info = reseau['correspondances'][station]
        lignes_ok = info['lines']

        if not lignes_ok:
            return info['time']

        if ancienne_ligne in lignes_ok and nouvelle_ligne in lignes_ok:
            return info['time']

        return INFINITY

    lignes_station = reseau['lines_by_station'].get(station, set())
    if ancienne_ligne in lignes_station and nouvelle_ligne in lignes_station:
        return DEFAULT_TRANSFER_TIME

    return INFINITY
