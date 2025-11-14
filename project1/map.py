import sys
import webbrowser
import math
try:
    import requests
    _HAS_REQUESTS = True
except Exception:
    # Fallback to urllib if requests isn't available in the environment
    import urllib.request as _urllib_request
    import urllib.parse as _urllib_parse
    import json as _json
    from types import SimpleNamespace as _SimpleNamespace
    _HAS_REQUESTS = False


def http_get(url, params=None, headers=None, timeout=10):
    """Simple GET wrapper: use requests if available, otherwise urllib.

    Returns an object with `status_code` attribute and `json()` method.
    """
    if _HAS_REQUESTS:
        return requests.get(url, params=params, headers=headers, timeout=timeout)

    # Build query string
    if params:
        qs = _urllib_parse.urlencode(params)
        sep = '&' if ('?' in url) else '?'
        full = f"{url}{sep}{qs}"
    else:
        full = url

    req = _urllib_request.Request(full)
    if headers:
        for k, v in headers.items():
            req.add_header(k, v)

    with _urllib_request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        text = raw.decode('utf-8')

    def _json_func():
        return _json.loads(text)

    return _SimpleNamespace(status_code=200, text=text, json=_json_func)
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QMessageBox,
)


def geocode(query, timeout=10):
    """Use Nominatim to geocode a place name. Returns dict with lat, lon, display_name or None."""
    if not query:
        return None
    url = "https://nominatim.openstreetmap.org/search"
    headers = {"User-Agent": "DistanceApp/1.0 (example@example.com)"}
    params = {"q": query, "format": "json", "limit": 1}
    try:
        resp = http_get(url, params=params, headers=headers, timeout=timeout)
        # mimic requests behavior: raise for non-2xx
        if getattr(resp, 'status_code', 200) >= 400:
            return None
        data = resp.json()
        if not data:
            return None
        item = data[0]
        return {"lat": float(item["lat"]), "lon": float(item["lon"]), "display_name": item.get("display_name", query)}
    except Exception:
        return None


def route_distance_meters(lat1, lon1, lat2, lon2, timeout=10):
    """Use OSRM public API to get driving distance in meters. Returns distance (float) or None."""
    try:
        # OSRM expects lon,lat
        url = f"http://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}"
        params = {"overview": "false", "alternatives": "false"}
        resp = http_get(url, params=params, timeout=timeout)
        if getattr(resp, 'status_code', 200) >= 400:
            return None
        data = resp.json()
        routes = data.get("routes")
        if not routes:
            return None
        return float(routes[0].get("distance", 0.0))
    except Exception:
        return None


def haversine_distance_meters(lat1, lon1, lat2, lon2):
    # Returns distance in meters (great-circle)
    R = 6371000.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


class DistanceApp(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("거리 측정기")
        self.setFixedSize(520, 260)

        self.src_edit = QLineEdit(self)
        self.src_edit.setPlaceholderText("출발지 입력 (예: 서울역)")
        self.dst_edit = QLineEdit(self)
        self.dst_edit.setPlaceholderText("도착지 입력 (예: 광화문)")

        self.calc_btn = QPushButton("측정", self)
        self.calc_btn.clicked.connect(self.on_measure)

        self.map_btn = QPushButton("지도에서 보기", self)
        self.map_btn.setEnabled(False)
        self.map_btn.clicked.connect(self.on_show_map)

        self.src_found = QLabel("출발지: (조회 결과)")
        self.dst_found = QLabel("도착지: (조회 결과)")
        self.distance_label = QLabel("총거리: -")

        inputs_layout = QHBoxLayout()
        inputs_layout.addWidget(self.src_edit)
        inputs_layout.addWidget(self.dst_edit)

        btns_layout = QHBoxLayout()
        btns_layout.addWidget(self.calc_btn)
        btns_layout.addWidget(self.map_btn)

        layout = QVBoxLayout()
        layout.addLayout(inputs_layout)
        layout.addLayout(btns_layout)
        layout.addWidget(self.src_found)
        layout.addWidget(self.dst_found)
        layout.addWidget(self.distance_label)

        self.setLayout(layout)

        # store coordinates after successful lookup
        self.src_coord = None
        self.dst_coord = None

    def on_measure(self):
        src = self.src_edit.text().strip()
        dst = self.dst_edit.text().strip()
        if not src or not dst:
            QMessageBox.warning(self, "입력 오류", "출발지와 도착지를 모두 입력해주세요.")
            return

        self.calc_btn.setEnabled(False)
        self.map_btn.setEnabled(False)
        QApplication.processEvents()

        src_info = geocode(src)
        if not src_info:
            QMessageBox.warning(self, "조회 실패", f"출발지 '{src}' 를 찾을 수 없습니다.")
            self.calc_btn.setEnabled(True)
            return

        dst_info = geocode(dst)
        if not dst_info:
            QMessageBox.warning(self, "조회 실패", f"도착지 '{dst}' 를 찾을 수 없습니다.")
            self.calc_btn.setEnabled(True)
            return

        self.src_coord = (src_info["lat"], src_info["lon"])
        self.dst_coord = (dst_info["lat"], dst_info["lon"])

        self.src_found.setText(f"출발지: {src_info['display_name']}")
        self.dst_found.setText(f"도착지: {dst_info['display_name']}")

        # Try OSRM routing first
        dist_m = route_distance_meters(self.src_coord[0], self.src_coord[1], self.dst_coord[0], self.dst_coord[1])
        used = "(도로 기준, OSRM)"
        if dist_m is None:
            # fallback to haversine
            dist_m = haversine_distance_meters(self.src_coord[0], self.src_coord[1], self.dst_coord[0], self.dst_coord[1])
            used = "(직선 거리, 근사)"

        dist_km = dist_m / 1000.0
        self.distance_label.setText(f"총거리: {dist_km:.3f} km {used}")
        self.map_btn.setEnabled(True)
        self.calc_btn.setEnabled(True)

    def on_show_map(self):
        if not self.src_coord or not self.dst_coord:
            return
        lat1, lon1 = self.src_coord
        lat2, lon2 = self.dst_coord
        # Open OpenStreetMap directions using the OSRM engine so it shows the route
        url = (
            "https://www.openstreetmap.org/directions?engine=fossgis_osrm_car&route="
            f"{lat1},{lon1};{lat2},{lon2}"
        )
        webbrowser.open(url)


def main():
    app = QApplication(sys.argv)
    win = DistanceApp()
    win.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
