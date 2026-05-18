

import sys
from copy import deepcopy
from datetime import date
from pathlib import Path

from algorithmes import bfs_chemin, dijkstra_plus_rapide, graphe_connexe
from chargement import charger_reseaux_application
from points_system import compute_points, load_profile, register_search, save_profile
from utils import format_seconds, normalize

try:
    from PyQt5.QtCore import Qt
    from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QPixmap
    from PyQt5.QtWidgets import (
        QApplication,
        QComboBox,
        QCompleter,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMessageBox,
        QProgressBar,
        QPushButton,
        QScrollArea,
        QTextEdit,
        QVBoxLayout,
        QWidget,
    )
except ImportError as e:
    raise SystemExit("PyQt5 n'est pas installe. Fais: pip install PyQt5") from e


def color_from_name(name):
    table = {
        "rouge": "#e74c3c",
        "bleu": "#3498db",
        "vert": "#2ecc71",
        "vert clair": "#7ed957",
        "jaune": "#f1c40f",
        "jaune-vert": "#9acd32",
        "orange": "#e67e22",
        "violet": "#8e44ad",
        "lilas": "#a569bd",
        "rose": "#ff66aa",
        "magenta": "#d252b9",
        "olive": "#808000",
        "bleu clair": "#5dade2",
    }
    return table.get(normalize(str(name)), "#2f7ecb")


class MapWindow(QMainWindow):
    def __init__(self, reseaux, selected_key=None):
        super().__init__()
        self.reseaux = reseaux

        self.setWindowTitle("Carte des reseaux")
        self.resize(1200, 760)

        root = QWidget()
        layout = QVBoxLayout(root)

        title = QLabel("Carte schematique des villes et arrets")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title)

        row = QHBoxLayout()
        row.addWidget(QLabel("Vue :"))
        self.combo_city = QComboBox()
        self.combo_city.addItem("Toutes les villes", "__all__")
        for key in sorted(self.reseaux.keys()):
            self.combo_city.addItem(f"{self.reseaux[key]['city']} ({key})", key)
        row.addWidget(self.combo_city)

        btn = QPushButton("Actualiser")
        btn.clicked.connect(self.render_map)
        row.addWidget(btn)
        layout.addLayout(row)

        self.info_label = QLabel("")
        layout.addWidget(self.info_label)

        self.map_label = QLabel()
        self.map_label.setAlignment(Qt.AlignTop | Qt.AlignLeft)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.map_label)
        layout.addWidget(scroll)

        self.setCentralWidget(root)

        if selected_key and selected_key in self.reseaux:
            idx = self.combo_city.findData(selected_key)
            if idx >= 0:
                self.combo_city.setCurrentIndex(idx)

        self.combo_city.currentIndexChanged.connect(self.render_map)
        self.render_map()

    def render_map(self):
        mode = self.combo_city.currentData()

        if mode == "__all__":
            pix = self._build_all_cities_pixmap()
            total_lines = sum(len(r.get("lines", {})) for r in self.reseaux.values())
            total_stations = sum(
                len({s for info in r.get("lines", {}).values() for s in info.get("stations", [])})
                for r in self.reseaux.values()
            )
            self.info_label.setText(
                f"Vue globale | Villes: {len(self.reseaux)} | Lignes: {total_lines} | Stations: {total_stations}"
            )
        else:
            r = self.reseaux.get(mode)
            if not r:
                self.info_label.setText("Reseau introuvable")
                return
            pix = self._build_city_pixmap(r)
            lines = r.get("lines", {})
            unique_stations = len({s for info in lines.values() for s in info.get("stations", [])})
            self.info_label.setText(f"{r['city']} | Lignes: {len(lines)} | Stations: {unique_stations}")

        self.map_label.setPixmap(pix)
        self.map_label.resize(pix.size())

    def _build_all_cities_pixmap(self):
        city_pixmaps = []
        for key in sorted(self.reseaux.keys()):
            city_pixmaps.append((self.reseaux[key]["city"], self._build_city_pixmap(self.reseaux[key])))

        if not city_pixmaps:
            out = QPixmap(900, 260)
            out.fill(QColor("white"))
            return out

        width = max(p.width() for _, p in city_pixmaps) + 40
        height = sum(p.height() for _, p in city_pixmaps) + (len(city_pixmaps) + 1) * 28

        out = QPixmap(width, height)
        out.fill(QColor("white"))

        painter = QPainter(out)
        y = 20
        for city, pix in city_pixmaps:
            painter.setPen(QColor("#15324f"))
            painter.setFont(QFont("Arial", 14, QFont.Bold))
            painter.drawText(20, y, city)
            y += 10
            painter.drawPixmap(20, y, pix)
            y += pix.height() + 28
        painter.end()

        return out

    def _build_city_pixmap(self, reseau):
        lines = reseau.get("lines", {})
        if not lines:
            out = QPixmap(1000, 220)
            out.fill(QColor("white"))
            painter = QPainter(out)
            painter.setPen(QColor("#15324f"))
            painter.setFont(QFont("Arial", 14, QFont.Bold))
            painter.drawText(20, 40, f"{reseau.get('city', 'Ville')} - pas de donnees")
            painter.end()
            return out

        max_stations = max(len(info.get("stations", [])) for info in lines.values())
        nb_lines = len(lines)

        left = 180
        top = 70
        step_x = 28
        step_y = 60

        width = max(1200, left + max_stations * step_x + 220)
        height = max(380, top + nb_lines * step_y + 80)

        out = QPixmap(width, height)
        out.fill(QColor("white"))

        station_freq = {}
        for info in lines.values():
            for st in info.get("stations", []):
                station_freq[st] = station_freq.get(st, 0) + 1

        painter = QPainter(out)
        painter.setRenderHint(QPainter.Antialiasing)

        painter.setPen(QColor("#15324f"))
        painter.setFont(QFont("Arial", 15, QFont.Bold))
        painter.drawText(20, 35, f"{reseau.get('city', 'Ville')} - carte schematique")

        idx = 0
        for line_id, info in lines.items():
            stations = info.get("stations", [])
            if not stations:
                continue

            y = top + idx * step_y
            idx += 1

            color = QColor(color_from_name(info.get("color", "bleu")))
            label = info.get("name") or f"Ligne {line_id}"

            painter.setPen(QColor("#15324f"))
            painter.setFont(QFont("Arial", 9, QFont.Bold))
            painter.drawText(10, y + 4, f"{line_id} - {label}")

            pen = QPen(color)
            pen.setWidth(4)
            painter.setPen(pen)

            points = [(left + i * step_x, y) for i in range(len(stations))]

            for i in range(len(points) - 1):
                painter.drawLine(points[i][0], points[i][1], points[i + 1][0], points[i + 1][1])

            for i, st in enumerate(stations):
                x = left + i * step_x
                is_corr = station_freq.get(st, 0) > 1
                radius = 6 if is_corr else 4

                painter.setPen(QPen(QColor("#1a2a3a"), 1))
                painter.setBrush(QColor("#ffffff") if is_corr else color)
                painter.drawEllipse(x - radius, y - radius, radius * 2, radius * 2)

                painter.save()
                painter.translate(x + 4, y + 8)
                painter.rotate(60)
                painter.setPen(QColor("#1a2a3a"))
                painter.setFont(QFont("Arial", 7))
                painter.drawText(0, 0, st)
                painter.restore()

        painter.end()
        return out


class AppTrajet(QMainWindow):
    def __init__(self, base_dir):
        super().__init__()
        self.base_dir = Path(base_dir)
        self.reseaux = {}
        self.cle_actuelle = None
        self.map_window = None

        self.profile_path = self._select_profile_path()
        self.profile = load_profile(self.profile_path)

        self.setWindowTitle("APP3 - Calculateur Metro/Tram")
        self.resize(1050, 780)

        self._build_ui()
        self._charger_reseaux()
        self._refresh_profile_panel()
        self._refresh_history_panel()

    def _is_path_writable(self, path):
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("a", encoding="utf-8"):
                pass
            return True
        except Exception:
            return False

    def _select_profile_path(self):
        candidates = [
            self.base_dir / "data" / "student_points.json",
            self.base_dir / "student_points.json",
            Path.home() / ".app3_transport" / "student_points.json",
            Path("/private/tmp/student_points.json"),
        ]

        for p in candidates:
            if self._is_path_writable(p):
                return p

        return candidates[-1]

    def _build_ui(self):
        self.setStyleSheet(
            """
            QWidget {
                background: #f3f8ff;
                color: #1a2a3a;
                font-size: 14px;
            }
            QLabel { color: #16324f; }
            QLineEdit, QComboBox, QTextEdit {
                background: #ffffff;
                border: 1px solid #9fc0e0;
                border-radius: 8px;
                padding: 6px;
            }
            QPushButton {
                background: #2f7ecb;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 8px 12px;
                font-weight: bold;
            }
            QPushButton:hover { background: #2569aa; }
            QProgressBar {
                background: #dbe9f8;
                border: 1px solid #9fc0e0;
                border-radius: 8px;
                text-align: center;
                font-weight: bold;
                color: #16324f;
            }
            QProgressBar::chunk {
                background: #2f7ecb;
                border-radius: 8px;
            }
            """
        )

        root = QWidget()
        layout = QVBoxLayout(root)

        title = QLabel("Calculateur d'itineraires APP3")
        title.setStyleSheet("font-size: 22px; font-weight: bold;")
        layout.addWidget(title)

        subtitle = QLabel("BFS + DFS + Dijkstra + progression + perturbations + carte")
        subtitle.setStyleSheet("color: #335f8a;")
        layout.addWidget(subtitle)

        self.label_points = QLabel("Points cumules: 0")
        self.label_searches = QLabel("Recherches: 0")
        self.label_goal = QLabel("Progression vers 1000 points: 0/1000")
        self.progress_points = QProgressBar()
        self.progress_points.setMinimum(0)
        self.progress_points.setMaximum(1000)
        self.progress_points.setValue(0)
        self.label_save_path = QLabel(f"Sauvegarde: {self.profile_path}")
        self.label_save_path.setStyleSheet("color:#335f8a; font-size:12px;")

        layout.addWidget(self.label_points)
        layout.addWidget(self.label_searches)
        layout.addWidget(self.label_goal)
        layout.addWidget(self.progress_points)
        layout.addWidget(self.label_save_path)

        line_city = QHBoxLayout()
        line_city.addWidget(QLabel("Ville :"))
        self.combo_ville = QComboBox()
        self.combo_ville.currentIndexChanged.connect(self._changer_ville)
        line_city.addWidget(self.combo_ville)
        layout.addLayout(line_city)

        line_mode = QHBoxLayout()
        line_mode.addWidget(QLabel("Mode trajet :"))
        self.combo_mode = QComboBox()
        self.combo_mode.addItem("Trajet direct", "direct")
        self.combo_mode.addItem("Passer par une etape", "via")
        self.combo_mode.currentIndexChanged.connect(self._on_mode_change)
        line_mode.addWidget(self.combo_mode)
        layout.addLayout(line_mode)

        self.label_info_reseau = QLabel("Aucun reseau")
        layout.addWidget(self.label_info_reseau)

        row_depart = QHBoxLayout()
        row_depart.addWidget(QLabel("Depart :"))
        self.input_depart = QLineEdit()
        row_depart.addWidget(self.input_depart)
        layout.addLayout(row_depart)

        row_via = QHBoxLayout()
        row_via.addWidget(QLabel("Etape (mode via) :"))
        self.input_via = QLineEdit()
        self.input_via.setEnabled(False)
        row_via.addWidget(self.input_via)
        layout.addLayout(row_via)

        row_arrivee = QHBoxLayout()
        row_arrivee.addWidget(QLabel("Arrivee :"))
        self.input_arrivee = QLineEdit()
        row_arrivee.addWidget(self.input_arrivee)
        layout.addLayout(row_arrivee)

        layout.addWidget(QLabel("Perturbations (facultatif)"))

        row_cut_lines = QHBoxLayout()
        row_cut_lines.addWidget(QLabel("Lignes coupees (A, C...) :"))
        self.input_cut_lines = QLineEdit()
        row_cut_lines.addWidget(self.input_cut_lines)
        layout.addLayout(row_cut_lines)

        row_cut_stops = QHBoxLayout()
        row_cut_stops.addWidget(QLabel("Arrets fermes (separes par ,) :"))
        self.input_cut_stations = QLineEdit()
        row_cut_stops.addWidget(self.input_cut_stations)
        layout.addLayout(row_cut_stops)

        row_actions = QHBoxLayout()

        btn_calc = QPushButton("Calculer itineraire")
        btn_calc.clicked.connect(self._calculer)
        row_actions.addWidget(btn_calc)

        btn_clear = QPushButton("Effacer")
        btn_clear.clicked.connect(self._clear)
        row_actions.addWidget(btn_clear)

        btn_reset = QPushButton("Reset points")
        btn_reset.clicked.connect(self._reset_points)
        row_actions.addWidget(btn_reset)

        btn_map = QPushButton("Afficher carte")
        btn_map.clicked.connect(self._open_map)
        row_actions.addWidget(btn_map)

        layout.addLayout(row_actions)

        self.zone = QTextEdit()
        self.zone.setReadOnly(True)
        layout.addWidget(self.zone)

        layout.addWidget(QLabel("Historique (8 dernieres recherches)"))
        self.history_zone = QTextEdit()
        self.history_zone.setReadOnly(True)
        self.history_zone.setMaximumHeight(170)
        layout.addWidget(self.history_zone)

        self.setCentralWidget(root)

    def _safe_save_profile(self):
        try:
            save_profile(self.profile_path, self.profile)
            return True
        except Exception as e:
            QMessageBox.warning(self, "Sauvegarde", f"Impossible de sauvegarder: {e}")
            return False

    def _refresh_profile_panel(self):
        total_points = int(self.profile.get("total_points", 0))
        total_searches = int(self.profile.get("total_searches", 0))
        progress = min(total_points, 1000)

        self.label_points.setText(f"Points cumules: {total_points}")
        self.label_searches.setText(f"Recherches: {total_searches}")
        self.label_goal.setText(f"Progression vers 1000 points: {progress}/1000")
        self.progress_points.setValue(progress)

    def _refresh_history_panel(self):
        history = self.profile.get("history", [])
        if not history:
            self.history_zone.setPlainText("Aucune recherche pour le moment.")
            return

        lines = []
        for item in history[:8]:
            txt = (
                f"{item.get('date')} | {item.get('city')} | "
                f"{item.get('depart')} -> {item.get('arrivee')} | "
                f"+{item.get('points', 0)} pts"
            )
            if item.get("time_seconds") is not None:
                txt += f" | {format_seconds(int(item['time_seconds']))}"
            lines.append(txt)

        self.history_zone.setPlainText("\n".join(lines))

    def _open_map(self):
        if not self.reseaux:
            QMessageBox.warning(self, "Carte", "Aucun reseau charge.")
            return

        self.map_window = MapWindow(self.reseaux, self.cle_actuelle)
        self.map_window.show()

    def _on_mode_change(self, _idx):
        mode = self.combo_mode.currentData()
        self.input_via.setEnabled(mode == "via")
        if mode != "via":
            self.input_via.clear()

    def _charger_reseaux(self):
        self.reseaux = charger_reseaux_application(self.base_dir)
        if not self.reseaux:
            QMessageBox.critical(self, "Erreur", "Aucun fichier JSON reseau trouve.")
            return

        self.combo_ville.clear()
        for key in sorted(self.reseaux.keys()):
            self.combo_ville.addItem(f"{self.reseaux[key]['city']} ({key})", key)

        if self.combo_ville.count() > 0:
            self.combo_ville.setCurrentIndex(0)
            self._changer_ville(0)

    def _changer_ville(self, index):
        if index < 0:
            return

        key = self.combo_ville.itemData(index)
        if key not in self.reseaux:
            return

        self.cle_actuelle = key
        reseau = self.reseaux[key]

        connexe, inacc = graphe_connexe(reseau)
        connexe_txt = "OUI" if connexe else f"NON ({len(inacc)} inaccessibles)"

        self.label_info_reseau.setText(
            f"Ville: {reseau['city']} | Stations: {len(reseau['graph'])} | "
            f"Correspondances: {len(reseau['correspondances'])} | Connexe: {connexe_txt}"
        )

        stations = sorted(reseau["graph"].keys())
        for widget in [self.input_depart, self.input_via, self.input_arrivee, self.input_cut_stations]:
            comp = QCompleter(stations, self)
            comp.setCaseSensitivity(Qt.CaseInsensitive)
            comp.setFilterMode(Qt.MatchContains)
            widget.setCompleter(comp)

        self.zone.clear()

    def _find_station(self, reseau, text):
        target = normalize(text)

        for s in reseau["graph"].keys():
            if normalize(s) == target:
                return s

        for s in reseau["graph"].keys():
            if target in normalize(s):
                return s

        return None

    def _split_csv(self, text):
        if not text.strip():
            return []
        return [x.strip() for x in text.split(",") if x.strip()]

    def _apply_disruptions(self, reseau, cut_lines_norm, cut_stations):
        r = deepcopy(reseau)

        
        for s in list(r["graph"].keys()):
            if s in cut_stations:
                r["graph"].pop(s, None)
                r["lines_by_station"].pop(s, None)
                r["correspondances"].pop(s, None)

        
        for s in list(r["graph"].keys()):
            kept = []
            for e in r["graph"][s]:
                if e["to"] in cut_stations:
                    continue
                if normalize(str(e["line"])) in cut_lines_norm:
                    continue
                kept.append(e)
            r["graph"][s] = kept

        lbs = {s: set() for s in r["graph"].keys()}
        for s, edges in r["graph"].items():
            for e in edges:
                lbs.setdefault(s, set()).add(e["line"])
                if e["to"] in lbs:
                    lbs[e["to"]].add(e["line"])
        r["lines_by_station"] = lbs

        new_lines = {}
        for line_id, info in r.get("lines", {}).items():
            if normalize(str(line_id)) in cut_lines_norm:
                continue

            stations = [x for x in info.get("stations", []) if x not in cut_stations]
            if stations:
                new_lines[line_id] = {
                    "name": info.get("name", f"Ligne {line_id}"),
                    "color": info.get("color", "bleu"),
                    "stations": stations,
                }

        r["lines"] = new_lines
        return r

    def _combine_paths(self, p1, p2):
        if p1 is None or p2 is None:
            return None
        return p1 + p2[1:]

    def _combine_dijkstra(self, d1, d2, start, end):
        if d1 is None or d2 is None:
            return None

        return {
            "start": start,
            "end": end,
            "total_seconds": int(d1["total_seconds"] + d2["total_seconds"]),
            "segments": d1["segments"] + d2["segments"],
        }

    def _compute_route(self, reseau, start, end, via=None):
        if via is None:
            return bfs_chemin(reseau, start, end), dijkstra_plus_rapide(reseau, start, end)

        b1 = bfs_chemin(reseau, start, via)
        b2 = bfs_chemin(reseau, via, end)
        d1 = dijkstra_plus_rapide(reseau, start, via)
        d2 = dijkstra_plus_rapide(reseau, via, end)

        return self._combine_paths(b1, b2), self._combine_dijkstra(d1, d2, start, end)

    def _format_dijkstra(self, result):
        segments = result.get("segments", [])
        if not segments:
            return ["Vous etes deja a destination.", "Temps total: 0 min 00 s"]

        out = []
        line_now = segments[0]["line"]
        out.append(f"Monter station {result['start']}, ligne {line_now}")

        for seg in segments:
            if seg["line"] != line_now:
                out.append(f"Correspondance station {seg['from']}, prendre la ligne {seg['line']}")
                line_now = seg["line"]
            out.append(f"Continuer station {seg['to']}")

        out.append(f"Descendre station {result['end']}, ligne {line_now}")
        out.append(f"Temps total estime: {format_seconds(result['total_seconds'])}")
        return out

    def _calculer(self):
        if self.cle_actuelle is None:
            return

        reseau_base = self.reseaux[self.cle_actuelle]
        mode = self.combo_mode.currentData()

        start_txt = self.input_depart.text().strip()
        via_txt = self.input_via.text().strip()
        end_txt = self.input_arrivee.text().strip()

        if not start_txt or not end_txt:
            QMessageBox.warning(self, "Attention", "Saisis depart et arrivee.")
            return

        if mode == "via" and not via_txt:
            QMessageBox.warning(self, "Attention", "Saisis une etape pour le mode via.")
            return

        start = self._find_station(reseau_base, start_txt)
        end = self._find_station(reseau_base, end_txt)
        via = self._find_station(reseau_base, via_txt) if mode == "via" else None

        if start is None:
            QMessageBox.warning(self, "Erreur", f"Depart introuvable: {start_txt}")
            return
        if end is None:
            QMessageBox.warning(self, "Erreur", f"Arrivee introuvable: {end_txt}")
            return
        if mode == "via" and via is None:
            QMessageBox.warning(self, "Erreur", f"Etape introuvable: {via_txt}")
            return

        cut_lines_raw = self._split_csv(self.input_cut_lines.text())
        cut_stations_raw = self._split_csv(self.input_cut_stations.text())

        cut_lines_norm = set(normalize(x) for x in cut_lines_raw)
        cut_stations = set()
        unknown_cut_stations = []

        for raw in cut_stations_raw:
            s = self._find_station(reseau_base, raw)
            if s is None:
                unknown_cut_stations.append(raw)
            else:
                cut_stations.add(s)

        if unknown_cut_stations:
            QMessageBox.warning(
                self,
                "Attention",
                "Arrets perturbation introuvables: " + ", ".join(unknown_cut_stations),
            )

        if start in cut_stations or end in cut_stations or (via in cut_stations if via else False):
            QMessageBox.warning(self, "Perturbation", "Depart/arrivee/etape est ferme(e).")
            return

        reseau_pert = self._apply_disruptions(reseau_base, cut_lines_norm, cut_stations)

        bfs_pert, dij_pert = self._compute_route(reseau_pert, start, end, via)
        _bfs_normal, dij_normal = self._compute_route(reseau_base, start, end, via)

        today = date.today().isoformat()
        is_first_today = self.profile.get("last_search_date") != today
        points_info = compute_points(bfs_pert, dij_pert, is_first_today)

        self.profile = register_search(
            profile=self.profile,
            city=reseau_base["city"],
            depart=start,
            arrivee=end,
            dijkstra_result=dij_pert,
            points_info=points_info,
        )
        self._safe_save_profile()
        self._refresh_profile_panel()
        self._refresh_history_panel()

        lines = []
        lines.append(f"Ville: {reseau_base['city']} ({self.cle_actuelle})")
        lines.append(f"Mode: {'Via ' + via if via else 'Direct'}")
        lines.append(f"Depart: {start}")
        if via:
            lines.append(f"Etape: {via}")
        lines.append(f"Arrivee: {end}")
        lines.append("")

        if cut_lines_raw or cut_stations_raw:
            lines.append("Perturbations actives:")
            lines.append("- Lignes coupees: " + (", ".join(cut_lines_raw) if cut_lines_raw else "Aucune"))
            lines.append("- Arrets fermes: " + (", ".join(sorted(cut_stations)) if cut_stations else "Aucun"))
            lines.append("")

        lines.append("Points gagnes: +1 (1 recherche = 1 point)")
        lines.append("")

        if bfs_pert is None:
            lines.append("BFS: aucun chemin")
        else:
            lines.append(f"BFS ({len(bfs_pert) - 1} arrets):")
            lines.append(" -> ".join(bfs_pert))

        lines.append("")

        if dij_pert is None:
            lines.append("Dijkstra: aucun itineraire")
        else:
            lines.append("Dijkstra (temps minimal):")
            lines.extend(self._format_dijkstra(dij_pert))

        lines.append("")

        if dij_normal is not None and dij_pert is not None:
            delta = int(dij_pert["total_seconds"] - dij_normal["total_seconds"])
            if delta > 0:
                lines.append(f"Impact perturbation: +{format_seconds(delta)}")
            elif delta == 0:
                lines.append("Impact perturbation: aucun")
            else:
                lines.append(f"Impact perturbation: gain de {format_seconds(abs(delta))}")
        elif dij_normal is not None and dij_pert is None:
            lines.append("Impact perturbation: trajet normal possible, mais impossible avec perturbations.")

        self.zone.setPlainText("\n".join(lines))

    def _clear(self):
        self.input_depart.clear()
        self.input_via.clear()
        self.input_arrivee.clear()
        self.input_cut_lines.clear()
        self.input_cut_stations.clear()
        self.zone.clear()

    def _reset_points(self):
        confirm = QMessageBox.question(
            self,
            "Confirmation",
            "Reinitialiser tous les points et l'historique ?",
        )
        if confirm != QMessageBox.Yes:
            return

        self.profile = {
            "total_points": 0,
            "total_searches": 0,
            "last_search_date": "",
            "daily_searches": 0,
            "history": [],
        }
        self._safe_save_profile()
        self._refresh_profile_panel()
        self._refresh_history_panel()
        self.zone.clear()


def main():
    app = QApplication(sys.argv)
    win = AppTrajet(Path(__file__).resolve().parent)
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
