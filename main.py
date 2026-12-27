import json, sys, time
from pathlib import Path
from statistics import median

import pytesseract
from PySide6.QtCore import QTimer, Qt, QRect, QPoint
from PySide6.QtGui import QColor, QGuiApplication
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QLineEdit, QDoubleSpinBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QTabWidget, QPlainTextEdit, QSpinBox, QFileDialog,
    QMessageBox, QAbstractItemView, QCheckBox, QRubberBand
)

from market_core import parse_tooltip, matches_rule, price_summary, normalize_enchant
from market_capture import ScreenRegion, read_region, save_region, load_region

BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
BUNDLED_TESSERACT = BUNDLE_DIR / "Tesseract-OCR" / "tesseract.exe"
if BUNDLED_TESSERACT.exists():
    pytesseract.pytesseract.tesseract_cmd = str(BUNDLED_TESSERACT)

DATA = Path.home() / "AppData" / "Roaming" / "KosaAutoMarket"
DATA.mkdir(parents=True, exist_ok=True)
CFG, HIST = DATA / "settings.json", DATA / "history.json"
PURPLE, BG, TEXT, MUTED, GREEN, RED = "#a855f7", "#0c0b12", "#f3efff", "#a49ab5", "#55d68b", "#ff637d"


def load(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return default


class RegionPicker(QWidget):
    """Fullscreen drag-to-select overlay on the primary monitor."""
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
        self.origin = QPoint()
        self.rubber = QRubberBand(QRubberBand.Rectangle, self)
        screen = QGuiApplication.primaryScreen()
        self.screen_origin = screen.geometry().topLeft()
        self.setGeometry(screen.geometry())
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint | Qt.Tool)
        self.setWindowOpacity(0.30)
        self.setStyleSheet("background:#111;")
        self.setCursor(Qt.CrossCursor)
        self.show()
        self.raise_()
        self.activateWindow()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.close()
            self.callback(None)
        else:
            super().keyPressEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.origin = event.position().toPoint()
            self.rubber.setGeometry(QRect(self.origin, self.origin))
            self.rubber.show()

    def mouseMoveEvent(self, event):
        if self.rubber.isVisible():
            self.rubber.setGeometry(QRect(self.origin, event.position().toPoint()).normalized())

    def mouseReleaseEvent(self, event):
        rect = self.rubber.geometry().normalized()
        self.close()
        if rect.width() >= 20 and rect.height() >= 20:
            region = ScreenRegion(
                self.screen_origin.x() + rect.x(),
                self.screen_origin.y() + rect.y(),
                rect.width(), rect.height()
            )
            self.callback(region)
        else:
            self.callback(None)


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Kosa AutoMarket")
        self.resize(1180, 780)
        saved = load(CFG, {})
        self.rules = saved.get("rules", [])
        self.history = load(HIST, [])
        self.region = load_region(CFG)
        self.running = False
        self.scans = 0
        self.seen = set()
        self.picker = None
        self.setStyleSheet(
            f"QWidget{{background:{BG};color:{TEXT};font-family:Segoe UI}} "
            f"QPushButton{{background:#251b33;border:1px solid #49345f;border-radius:8px;padding:9px;color:white}} "
            f"QPushButton:hover{{border:1px solid {PURPLE}}} "
            "QLineEdit,QDoubleSpinBox,QSpinBox{background:#100e17;border:1px solid #49345f;border-radius:7px;padding:8px;color:white} "
            "QTableWidget{background:#100e17;gridline-color:#30253f} "
            "QHeaderView::section{background:#251b33;padding:8px} "
            "QTabBar::tab{background:#211a2d;padding:10px 18px} "
            "QTabBar::tab:selected{background:#49305f}"
        )
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        header = QHBoxLayout()
        title = QLabel("KOSA AUTOMARKET")
        title.setStyleSheet("font-size:25pt;font-weight:800;color:white")
        header.addWidget(title)
        header.addStretch()
        self.status = QLabel("● WYMAGA KALIBRACJI")
        self.status.setStyleSheet("color:#f4df59;font-weight:bold")
        header.addWidget(self.status)
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self._build_dashboard()
        self._build_finder()
        self._build_history()
        self._build_settings(saved)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.scan)
        self.refresh_rules()
        self.refresh_history()
        self.check_ocr()
        self.update_region_label()
        self.logline("Aplikacja uruchomiona. Wybierz region tooltipa przed skanowaniem.")
        foot = QLabel("TRYB OBSERWACJI — aplikacja nie klika i nie kupuje przedmiotów.")
        foot.setStyleSheet("color:" + MUTED)
        layout.addWidget(foot)

    def table_style(self, table):
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.verticalHeader().hide()
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

    def _build_dashboard(self):
        page = QWidget()
        v = QVBoxLayout(page)
        row = QHBoxLayout()
        self.start_button = QPushButton("START SKANOWANIA")
        self.start_button.clicked.connect(self.toggle)
        row.addWidget(self.start_button)
        scan = QPushButton("SKANUJ TERAZ")
        scan.clicked.connect(self.scan)
        row.addWidget(scan)
        test = QPushButton("TEST REGIONU OCR")
        test.clicked.connect(self.test)
        row.addWidget(test)
        row.addStretch()
        v.addLayout(row)
        self.info = QLabel("Skanowanie działa wyłącznie na skalibrowanym obszarze tooltipa.")
        v.addWidget(self.info)
        self.deals = QTableWidget(0, 7)
        self.deals.setHorizontalHeaderLabels(["PRZEDMIOT", "CENA", "SPRZEDAWCA", "ENCHANTY", "NAPRAWY", "WYGASA", "WYNIK"])
        self.table_style(self.deals)
        v.addWidget(self.deals)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(125)
        v.addWidget(self.log)
        self.tabs.addTab(page, "Dashboard")

    def _build_finder(self):
        page = QWidget()
        v = QVBoxLayout(page)
        row = QHBoxLayout()
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nazwa, np. Diamond Helmet")
        self.limit = QDoubleSpinBox()
        self.limit.setRange(0, 999999999)
        self.limit.setPrefix("$ ")
        self.limit.setValue(1000)
        row.addWidget(self.name, 3)
        row.addWidget(QLabel("Limit ceny"))
        row.addWidget(self.limit)
        v.addLayout(row)
        row = QHBoxLayout()
        self.enchants = QLineEdit()
        self.enchants.setPlaceholderText("Wymagane enchanty, oddziel przecinkami, np. Protection IV, Mending")
        row.addWidget(self.enchants, 3)
        self.min_repairs = QSpinBox()
        self.min_repairs.setRange(0, 999)
        self.min_repairs.setSpecialValueText("min. napraw: dowolne")
        self.max_repairs = QSpinBox()
        self.max_repairs.setRange(0, 999)
        self.max_repairs.setSpecialValueText("max. napraw: dowolne")
        row.addWidget(self.min_repairs)
        row.addWidget(self.max_repairs)
        v.addLayout(row)
        add = QPushButton("DODAJ FILTR")
        add.clicked.connect(self.add_rule)
        v.addWidget(add, alignment=Qt.AlignLeft)
        self.rules_table = QTableWidget(0, 5)
        self.rules_table.setHorizontalHeaderLabels(["PRZEDMIOT", "LIMIT", "ENCHANTY", "NAPRAWY MIN–MAX", "AKTYWNY"])
        self.table_style(self.rules_table)
        v.addWidget(self.rules_table)
        row = QHBoxLayout()
        remove = QPushButton("USUŃ ZAZNACZONY")
        remove.clicked.connect(self.remove_rule)
        toggle = QPushButton("WŁĄCZ / WYŁĄCZ")
        toggle.clicked.connect(self.toggle_rule)
        row.addWidget(remove)
        row.addWidget(toggle)
        row.addStretch()
        v.addLayout(row)
        self.tabs.addTab(page, "Item Finder")

    def _build_history(self):
        page = QWidget()
        v = QVBoxLayout(page)
        self.history_table = QTableWidget(0, 7)
        self.history_table.setHorizontalHeaderLabels(["CZAS", "PRZEDMIOT", "CENA", "SPRZEDAWCA", "ENCHANTY", "NAPRAWY", "MEDIANA / PRÓBKI"])
        self.table_style(self.history_table)
        v.addWidget(self.history_table)
        self.tabs.addTab(page, "Historia i ceny")

    def _build_settings(self, saved):
        page = QWidget()
        v = QVBoxLayout(page)
        row = QHBoxLayout()
        row.addWidget(QLabel("Interwał skanowania"))
        self.interval = QSpinBox()
        self.interval.setRange(2, 60)
        self.interval.setValue(int(saved.get("interval", 5)))
        self.interval.setSuffix(" s")
        row.addWidget(self.interval)
        row.addStretch()
        v.addLayout(row)
        self.region_label = QLabel()
        self.region_label.setWordWrap(True)
        v.addWidget(self.region_label)
        calibrate = QPushButton("WYBIERZ OBSZAR TOOLTIPA NA EKRANIE")
        calibrate.clicked.connect(self.calibrate)
        v.addWidget(calibrate, alignment=Qt.AlignLeft)
        clear = QPushButton("USUŃ KALIBRACJĘ")
        clear.clicked.connect(self.clear_region)
        v.addWidget(clear, alignment=Qt.AlignLeft)
        self.tess = QLineEdit(saved.get("tesseract_path", ""))
        self.tess.setPlaceholderText("Ścieżka do tesseract.exe (opcjonalnie)")
        v.addWidget(self.tess)
        choose = QPushButton("WSKAŻ TESSERACT.EXE")
        choose.clicked.connect(self.choose_tess)
        v.addWidget(choose, alignment=Qt.AlignLeft)
        self.sound = QCheckBox("Sygnał dźwiękowy przy znalezieniu okazji")
        self.sound.setChecked(saved.get("sound", True))
        v.addWidget(self.sound)
        save = QPushButton("ZAPISZ USTAWIENIA")
        save.clicked.connect(self.save)
        v.addWidget(save, alignment=Qt.AlignLeft)
        self.ocr = QLabel("OCR: sprawdzanie...")
        v.addWidget(self.ocr)
        v.addStretch()
        self.tabs.addTab(page, "Ustawienia")

    def logline(self, message):
        self.log.appendPlainText(f"[{time.strftime('%H:%M:%S')}] {message}")

    def update_region_label(self):
        if self.region:
            self.region_label.setText(
                f"Region tooltipa: X={self.region.left}, Y={self.region.top}, "
                f"W={self.region.width}, H={self.region.height}"
            )
            self.status.setText("● GOTOWY DO SKANOWANIA")
            self.status.setStyleSheet("color:" + GREEN + ";font-weight:bold")
        else:
            self.region_label.setText("Brak kalibracji. Otwórz rynek, najedź na ofertę i zaznacz sam tooltip.")
            self.status.setText("● WYMAGA KALIBRACJI")
            self.status.setStyleSheet("color:#f4df59;font-weight:bold")

    def calibrate(self):
        self.stop_scanning()
        self.hide()
        QMessageBox.information(
            None, "Kalibracja tooltipa",
            "Po zamknięciu tego okna przeciągnij myszą prostokąt obejmujący CAŁY tooltip jednej oferty w Robloxie. "
            "Nie zaznaczaj całego rynku. Naciśnij Esc, aby anulować."
        )
        self.picker = RegionPicker(self.on_region_selected)
        self.picker.show()

    def on_region_selected(self, region):
        if region is not None:
            self.region = region
            save_region(CFG, region)
            self.logline("Zapisano region tooltipa.")
        else:
            self.logline("Kalibracja anulowana.")
        self.update_region_label()
        self.show()
        self.activateWindow()

    def clear_region(self):
        self.region = None
        data = load(CFG, {})
        data.pop("tooltip_region", None)
        CFG.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        self.update_region_label()
        self.logline("Usunięto kalibrację regionu.")

    def check_ocr(self):
        try:
            if self.tess.text().strip():
                pytesseract.pytesseract.tesseract_cmd = self.tess.text().strip()
            version = pytesseract.get_tesseract_version()
            self.ocr.setText("OCR: Tesseract " + str(version))
            self.ocr.setStyleSheet("color:" + GREEN)
        except Exception as exc:
            self.ocr.setText("OCR niedostępny: zainstaluj Tesseract i wskaż plik tesseract.exe. " + str(exc))
            self.ocr.setStyleSheet("color:" + RED)

    def choose_tess(self):
        path, _ = QFileDialog.getOpenFileName(self, "Wybierz tesseract.exe", "", "Program (*.exe)")
        if path:
            self.tess.setText(path)
            pytesseract.pytesseract.tesseract_cmd = path
            self.check_ocr()

    def save(self):
        self.persist()
        self.timer.setInterval(self.interval.value() * 1000)
        self.check_ocr()
        self.logline("Ustawienia zapisane.")

    def persist(self):
        data = load(CFG, {})
        data.update({
            "rules": self.rules,
            "interval": self.interval.value(),
            "tesseract_path": self.tess.text().strip(),
            "sound": self.sound.isChecked(),
        })
        if self.region:
            data["tooltip_region"] = self.region.as_dict()
        CFG.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        self.refresh_rules()

    def refresh_rules(self):
        self.rules_table.setRowCount(0)
        for rule in self.rules:
            row = self.rules_table.rowCount()
            self.rules_table.insertRow(row)
            repair_range = f"{rule.get('min_repairs') if rule.get('min_repairs') is not None else '—'}–{rule.get('max_repairs') if rule.get('max_repairs') is not None else '—'}"
            values = [rule.get("item", ""), f"$ {rule.get('limit', 0):,.2f}",
                      ", ".join(rule.get("enchants", [])), repair_range,
                      "TAK" if rule.get("enabled", True) else "NIE"]
            for col, value in enumerate(values):
                self.rules_table.setItem(row, col, QTableWidgetItem(str(value)))

    def refresh_history(self):
        self.history_table.setRowCount(0)
        parsed = []
        for entry in self.history:
            parsed.append(parse_tooltip(entry.get("raw_text", "")))
        summaries = price_summary(parsed)
        for entry in reversed(self.history[-500:]):
            listing = parse_tooltip(entry.get("raw_text", ""))
            key = (listing.item.casefold(), tuple(sorted(
                normalize_enchant(x) for x in listing.enchants
            )), listing.repairs)
            summary = summaries.get(key)
            market = f"$ {summary['median']:,.2f} / {summary['count']}" if summary else "za mało danych"
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)
            values = [entry.get("time", ""), entry.get("item", ""),
                      f"$ {entry.get('price', 0):,.2f}", entry.get("seller", ""),
                      ", ".join(entry.get("enchants", [])), str(entry.get("repairs", "—")), market]
            for col, value in enumerate(values):
                self.history_table.setItem(row, col, QTableWidgetItem(str(value)))

    def add_rule(self):
        item = self.name.text().strip()
        if not item:
            QMessageBox.warning(self, "Brak nazwy", "Wpisz nazwę przedmiotu.")
            return
        if any(rule.get("item", "").casefold() == item.casefold() for rule in self.rules):
            QMessageBox.information(self, "Istnieje", "Ten filtr już istnieje.")
            return
        enchants = [x.strip() for x in self.enchants.text().split(",") if x.strip()]
        min_repairs = self.min_repairs.value() if self.min_repairs.value() > 0 else None
        max_repairs = self.max_repairs.value() if self.max_repairs.value() > 0 else None
        self.rules.append({
            "item": item, "limit": self.limit.value(), "enchants": enchants,
            "min_repairs": min_repairs, "max_repairs": max_repairs, "enabled": True
        })
        self.name.clear()
        self.enchants.clear()
        self.persist()
        self.logline("Dodano filtr: " + item)

    def remove_rule(self):
        row = self.rules_table.currentRow()
        if row >= 0:
            self.rules.pop(row)
            self.persist()

    def toggle_rule(self):
        row = self.rules_table.currentRow()
        if row >= 0:
            self.rules[row]["enabled"] = not self.rules[row].get("enabled", True)
            self.persist()

    def stop_scanning(self):
        self.timer.stop()
        self.running = False
        self.start_button.setText("START SKANOWANIA")

    def toggle(self):
        if self.running:
            self.stop_scanning()
            self.status.setText("● WSTRZYMANO")
            return
        if not self.region:
            QMessageBox.warning(self, "Brak kalibracji", "Najpierw wybierz obszar tooltipa w Ustawieniach.")
            self.tabs.setCurrentIndex(3)
            return
        if not self.rules:
            QMessageBox.warning(self, "Brak filtrów", "Dodaj co najmniej jeden filtr przed skanowaniem.")
            self.tabs.setCurrentIndex(1)
            return
        try:
            if self.tess.text().strip():
                pytesseract.pytesseract.tesseract_cmd = self.tess.text().strip()
            pytesseract.get_tesseract_version()
        except Exception as exc:
            QMessageBox.critical(self, "Brak Tesseract OCR", str(exc))
            return
        self.running = True
        self.start_button.setText("STOP")
        self.status.setText("● SKANUJE")
        self.status.setStyleSheet("color:" + GREEN + ";font-weight:bold")
        self.timer.start(self.interval.value() * 1000)
        self.scan()

    def scan(self):
        if not self.region:
            return
        try:
            _, text = read_region(self.region)
            self.scans += 1
            listing = parse_tooltip(text)
            self.info.setText(
                f"Skan {self.scans} • {len(text)} znaków • "
                f"Oferta: {listing.item or 'nie rozpoznano'} • {time.strftime('%H:%M:%S')}"
            )
            if not listing.item or listing.price is None:
                self.logline("Tooltip nie zawiera rozpoznawalnej nazwy i jawnej ceny.")
                return
            matched = False
            for rule in self.rules:
                if rule.get("enabled", True) and matches_rule(listing, rule):
                    matched = True
                    key = (listing.item.casefold(), listing.price, listing.seller,
                           tuple(listing.enchants), listing.repairs)
                    if key not in self.seen:
                        self.seen.add(key)
                        self.add_deal(listing, rule)
            if not matched:
                self.logline(f"Odczytano: {listing.item} za {listing.price:g}; brak pasującego filtra.")
        except Exception as exc:
            self.logline("Błąd skanowania: " + str(exc))

    def add_deal(self, listing, rule):
        entry = {
            "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "item": listing.item, "price": listing.price, "limit": rule["limit"],
            "seller": listing.seller, "enchants": listing.enchants,
            "repairs": listing.repairs, "expires": listing.expires,
            "raw_text": listing.raw_text
        }
        self.history.append(entry)
        self.history = self.history[-2000:]
        HIST.write_text(json.dumps(self.history, indent=2, ensure_ascii=False), encoding="utf-8")
        row = self.deals.rowCount()
        self.deals.insertRow(row)
        values = [listing.item, f"$ {listing.price:,.2f}", listing.seller,
                  ", ".join(listing.enchants), str(listing.repairs if listing.repairs is not None else "—"),
                  listing.expires, "PONIŻEJ LIMITU"]
        for col, value in enumerate(values):
            cell = QTableWidgetItem(str(value))
            if col == 6:
                cell.setForeground(QColor(GREEN))
            self.deals.setItem(row, col, cell)
        self.refresh_history()
        self.logline(f"OKAZJA: {listing.item} — $ {listing.price:,.2f}")
        if self.sound.isChecked():
            QApplication.beep()

    def test(self):
        if not self.region:
            QMessageBox.warning(self, "Brak regionu", "Najpierw skalibruj obszar tooltipa.")
            return
        try:
            image, text = read_region(self.region)
            image_path = DATA / "last_tooltip_capture.png"
            image.save(image_path)
            listing = parse_tooltip(text)
            QMessageBox.information(
                self, "Test OCR",
                f"Zapisano podgląd: {image_path}\n\n"
                f"Przedmiot: {listing.item or '—'}\nCena: {listing.price if listing.price is not None else '—'}\n"
                f"Sprzedawca: {listing.seller or '—'}\nNaprawy: {listing.repairs if listing.repairs is not None else '—'}\n"
                f"Enchanty: {', '.join(listing.enchants) or '—'}\n\n"
                f"Surowy OCR:\n{text[:2500] or 'Nie wykryto tekstu.'}"
            )
        except Exception as exc:
            QMessageBox.critical(self, "Test OCR", str(exc))

    def closeEvent(self, event):
        self.timer.stop()
        event.accept()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = App()
    window.show()
    sys.exit(app.exec())
