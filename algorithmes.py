import heapq
from collections import deque

from graphe import INFINITY, temps_correspondance


def bfs_chemin(reseau, depart, arrivee):
    """Chemin en nombre d'arêtes minimal (BFS)."""
    graph = reseau['graph']

    if depart not in graph or arrivee not in graph:
        return None

    q = deque([depart])
    vus = {depart}
    parent = {depart: None}

    while q:
        courant = q.popleft()

        if courant == arrivee:
            break

        for edge in graph[courant]:
            voisin = edge['to']
            if voisin not in vus:
                vus.add(voisin)
                parent[voisin] = courant
                q.append(voisin)

    if arrivee not in parent:
        return None

    path = []
    node = arrivee
    while node is not None:
        path.append(node)
        node = parent[node]

    path.reverse()
    return path


def dfs_ordre(reseau, depart):
    """Ordre de visite en profondeur (DFS itératif)."""
    graph = reseau['graph']

    if depart not in graph:
        return []

    pile = [depart]
    vus = set()
    ordre = []

    while pile:
        courant = pile.pop()
        if courant in vus:
            continue

        vus.add(courant)
        ordre.append(courant)

        voisins = [e['to'] for e in graph[courant]]
        for v in reversed(voisins):
            if v not in vus:
                pile.append(v)

    return ordre


def graphe_connexe(reseau):
    """Vérifie si toutes les stations sont accessibles."""
    graph = reseau['graph']
    stations = list(graph.keys())

    if not stations:
        return True, []

    vus = set(dfs_ordre(reseau, stations[0]))
    inaccessibles = [s for s in stations if s not in vus]
    return len(inaccessibles) == 0, inaccessibles


def dijkstra_plus_rapide(reseau, depart, arrivee):
    """Chemin le plus rapide en tenant compte des correspondances."""
    graph = reseau['graph']

    if depart not in graph or arrivee not in graph:
        return None

    start_state = (depart, None)
    dist = {start_state: 0}
    parent = {}
    heap = [(0, start_state)]

    end_state = None

    while heap:
        dist_courante, (station, ligne_courante) = heapq.heappop(heap)

        if dist_courante != dist.get((station, ligne_courante), INFINITY):
            continue

        if station == arrivee:
            end_state = (station, ligne_courante)
            break

        for edge in graph[station]:
            next_station = edge['to']
            next_line = edge['line']
            travel_time = int(edge['time'])

            change_time = temps_correspondance(reseau, station, ligne_courante, next_line)
            if change_time == INFINITY:
                continue

            new_dist = dist_courante + travel_time + change_time
            next_state = (next_station, next_line)

            if new_dist < dist.get(next_state, INFINITY):
                dist[next_state] = new_dist
                parent[next_state] = {
                    'prev_state': (station, ligne_courante),
                    'from': station,
                    'to': next_station,
                    'line': next_line,
                }
                heapq.heappush(heap, (new_dist, next_state))

    if end_state is None:
        return None

    segments = []
    state = end_state
    while state != start_state:
        info = parent[state]
        segments.append(info)
        state = info['prev_state']

    segments.reverse()

    return {
        'start': depart,
        'end': arrivee,
        'total_seconds': int(dist[end_state]),
        'segments': segments,
    }
