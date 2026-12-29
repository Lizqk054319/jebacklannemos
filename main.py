from __future__ import annotations
import ctypes,json,os,sys,time
from pathlib import Path
import pyautogui,pytesseract
from PIL import ImageDraw
from PySide6.QtCore import Qt,QTimer,QRect,QPoint
from PySide6.QtGui import QImage,QPixmap
from PySide6.QtWidgets import *
from market_capture import ScreenRegion,capture_desktop,capture_tooltip_near,ocr_image,missing_ocr_languages,tessdata_path_for_executable
from market_navigation import detect_navigation_buttons, detect_market_navigation
from market_core import Listing,parse_tooltip,matches_rule,price_summary,basic_matches_rule,tooltip_matches_card,listing_seen_key
from market_cards import read_visible_cards, card_identity_matches, page_signature, page_change_observed, page_return_observed
from market_purchase import detect_purchase_dialog, purchase_dialogs_stable
from market_purchase_flow import authorize_purchase
from market_inventory import analyse_inventory_screen, analyse_inventory_stable
from market_start import grid_bounds_in_capture
from market_vision import diagnose_desktop, analyse_market_screen
from market_grid import detect_listing_grid
from market_enchants import CONFIRMED_ENCHANTS
from market_history import history_query_matches, write_history_csv
from market_config import create_settings_backup, validate_settings_backup
from market_onboarding import choose_sample_cards, validate_tooltip_sample, build_market_profile, profile_matches_screen
from market_npc import NPCInteractionPoint, map_picker_point, market_return_verified

DATA=Path(os.environ.get("APPDATA",Path.home()/"AppData"/"Roaming"))/"KosaAutoMarket"
DATA.mkdir(parents=True,exist_ok=True)
CFG=DATA/"settings.json"; HIST=DATA/"history.json"; BUYS=DATA/"purchases.json"
BUNDLE=Path(getattr(sys,"_MEIPASS",Path(__file__).resolve().parent))
TESS=BUNDLE/"Tesseract-OCR"/"tesseract.exe"
if TESS.exists(): pytesseract.pytesseract.tesseract_cmd=str(TESS)
BG="#0b0911"; PANEL="#17121f"; PURPLE="#a855f7"; TEXT="#f4efff"; MUTED="#a99db8"; GREEN="#4ade80"; RED="#fb7185"; YELLOW="#facc15"

def read(path,default):
    try:return json.loads(path.read_text(encoding="utf-8"))
    except Exception:return default
def write(path,data): path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")

class Picker(QWidget):
    def __init__(self,callback):
        super().__init__(); self.callback=callback; self.origin=QPoint(); self.band=QRubberBand(QRubberBand.Rectangle,self)
        from PySide6.QtGui import QGuiApplication
        g=QGuiApplication.primaryScreen().geometry(); self.offset=(g.x(),g.y()); self.setGeometry(g)
        self.setWindowFlags(Qt.WindowStaysOnTopHint|Qt.FramelessWindowHint|Qt.Tool); self.setWindowOpacity(.3); self.setStyleSheet("background:#080610"); self.setCursor(Qt.CrossCursor); self.show(); self.raise_(); self.activateWindow()
    def mousePressEvent(self,e):
        if e.button()==Qt.LeftButton:self.origin=e.position().toPoint(); self.band.setGeometry(QRect(self.origin,self.origin)); self.band.show()
    def mouseMoveEvent(self,e):
        if self.band.isVisible():self.band.setGeometry(QRect(self.origin,e.position().toPoint()).normalized())
    def mouseReleaseEvent(self,e):
        r=self.band.geometry().normalized(); self.close(); self.callback(ScreenRegion(self.offset[0]+r.x(),self.offset[1]+r.y(),r.width(),r.height()) if r.width()>80 and r.height()>80 else None)
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Escape:self.close(); self.callback(None)

class ClickableScreenshot(QLabel):
    def __init__(self, image, callback, parent=None):
        super().__init__(parent)
        self.callback = callback
        self.source_size = image.size
        scale = min(1100 / image.width, 700 / image.height, 1.0)
        width = max(1, int(image.width * scale))
        height = max(1, int(image.height * scale))
        rgb = image.convert("RGB")
        qimage = QImage(rgb.tobytes(), rgb.width, rgb.height, rgb.width * 3, QImage.Format_RGB888).copy()
        self.setPixmap(QPixmap.fromImage(qimage).scaled(width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.setFixedSize(width, height)
        self.setCursor(Qt.CrossCursor)
        self.setToolTip("Kliknij środek NPC, aby zapisać punkt interakcji.")

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            point = map_picker_point(
                event.position().x(), event.position().y(),
                self.width(), self.height(), self.source_size[0], self.source_size[1],
            )
            if point is not None:
                self.callback(point)


class NpcPointPicker(QDialog):
    def __init__(self, image, parent=None):
        super().__init__(parent)
        self.selected_point = None
        self.setWindowTitle("Kalibracja punktu NPC")
        self.setModal(True)
        layout = QVBoxLayout(self)
        note = QLabel("Na zrzucie ekranu kliknij środek NPC, który otwiera rynek. Wybierz punkt tylko wtedy, gdy postać stoi w zwykłym widoku świata, a NPC jest wyraźnie widoczny. Kalibracja jest przypisana do tej rozdzielczości i monitora.")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addWidget(ClickableScreenshot(image, self._select_point))
        cancel = QPushButton("ANULUJ")
        cancel.clicked.connect(self.reject)
        layout.addWidget(cancel)
        self.adjustSize()

    def _select_point(self, point):
        self.selected_point = point
        self.accept()


class Overlay(QWidget):
    def __init__(self,app):
        super().__init__(); self.app=app; self.drag_offset=None
        self.setWindowFlags(Qt.WindowStaysOnTopHint|Qt.Tool|Qt.FramelessWindowHint); self.setFixedWidth(255)
        self.setStyleSheet(f"QWidget{{background:#171020;color:{TEXT};border:1px solid {PURPLE};border-radius:10px;font-family:Segoe UI}} QLabel{{padding:4px;border:0}} QPushButton{{background:#4b1f31;color:white;padding:7px;border:1px solid {RED};border-radius:6px}}")
        v=QVBoxLayout(self); self.info=QLabel(); self.info.setWordWrap(True); self.info.setAttribute(Qt.WA_TransparentForMouseEvents,True); self.info.setToolTip("Przeciągnij panel, aby zmienić jego położenie."); v.addWidget(self.info); b=QPushButton("STOP"); b.clicked.connect(app.stop_all); v.addWidget(b)
        saved=app.cfg.get("overlay_position")
        position=saved if isinstance(saved,(list,tuple)) and len(saved)==2 else (max(10,pyautogui.size().width-275),70)
        self.move(int(position[0]),int(position[1])); self.refresh()
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton:self.drag_offset=event.globalPosition().toPoint()-self.frameGeometry().topLeft()
    def mouseMoveEvent(self,event):
        if self.drag_offset is not None and event.buttons() & Qt.LeftButton:self.move(event.globalPosition().toPoint()-self.drag_offset)
    def mouseReleaseEvent(self,event):
        if self.drag_offset is not None:
            self.drag_offset=None; self.app.cfg["overlay_position"]=[self.x(),self.y()]; self.app.save_all()
    def refresh(self):
        self.info.setText(f"KOSA • LIVE\nRoblox: {self.app.nick.text() or '—'}\nSaldo: {self.app.balance.text() or '—'}\nKupione: {len(self.app.buys)}\nBilans: {self.app.pnl.text() or '—'}\nTryb: {'ODŚWIEŻANIE' if self.app.refresh_running else 'SKANOWANIE' if self.app.running else 'STOP'}")

class App(QMainWindow):
    def __init__(self):
        super().__init__(); self.cfg=read(CFG,{}); self.rules=self.cfg.get("rules",[]); self.history=read(HIST,[]); self.buys=read(BUYS,[])
        try:self.grid=ScreenRegion.from_dict(self.cfg["market_grid"])
        except Exception:self.grid=None
        self.running=False; self.index=0; self.scanned=0; self.scan_cycles=0; self.seen=set(); self.card_results=None; self.card_origin=(0,0); self.page_signature_before=None; self.page_signature_next=None; self.refresh_signature_before=None; self.editing_rule_index=None
        self.setWindowTitle("Kosa AutoMarket"); self.resize(1240,820); self.setMinimumSize(1000,680)
        self.setStyleSheet(f"""
            QWidget{{background:{BG};color:{TEXT};font-family:Segoe UI}}
            QMainWindow{{background:{BG}}}
            QFrame#card{{background:{PANEL};border:1px solid #30243d;border-radius:14px}}
            QFrame#hero{{background:#171020;border:1px solid #54336f;border-radius:16px}}
            QFrame#metricCard{{background:#15101c;border:1px solid #30243d;border-radius:12px}}
            QLabel#eyebrow{{color:#c084fc;font-size:10px;font-weight:900;letter-spacing:2px}}
            QLabel#heroTitle{{font-size:25px;font-weight:950;color:#fff}}
            QLabel#metricValue{{font-size:24px;font-weight:950;color:#fff}}
            QLabel#metricCaption{{font-size:10px;font-weight:800;color:{MUTED};letter-spacing:1px}}
            QPushButton{{background:#211a2b;border:1px solid #3b2c4b;border-radius:9px;padding:10px 13px;color:#f5efff;font-weight:700}}
            QPushButton:hover{{background:#2c2039;border:1px solid {PURPLE}}}
            QPushButton:disabled{{color:#6e6479;background:#17121e;border-color:#292131}}
            QPushButton#go{{background:{PURPLE};color:#160c20;border:0;font-weight:950}}
            QPushButton#go:hover{{background:#c084fc}}
            QPushButton#stop{{background:#351b2a;color:#fecdd3;border:1px solid #85405b}}
            QLineEdit,QDoubleSpinBox,QSpinBox,QComboBox{{background:#100d17;border:1px solid #3b2c4b;border-radius:8px;padding:9px;color:#fff;selection-background-color:#7e22ce}}
            QComboBox QAbstractItemView{{background:#17121f;color:#fff;selection-background-color:#5b2b7a;border:1px solid #49345f}}
            QCheckBox{{spacing:9px;color:#ded5e8;padding:5px}}
            QCheckBox::indicator{{width:16px;height:16px;border:1px solid #655075;border-radius:4px;background:#100d17}}
            QCheckBox::indicator:checked{{background:{PURPLE};border:1px solid {PURPLE}}}
            QTabWidget::pane{{border:0;background:{BG}}}
            QTabBar::tab{{background:#15101c;color:#a99db8;border:1px solid #30243d;border-left:3px solid transparent;padding:15px 16px;min-width:145px;text-align:left;font-weight:800}}
            QTabBar::tab:selected{{background:#21172d;color:#fff;border:1px solid #49345f;border-left:3px solid {PURPLE}}}
            QTabBar::tab:hover:!selected{{background:#1d1626;color:#e9d5ff}}
            QTableWidget{{background:#100d17;alternate-background-color:#15101c;gridline-color:#292132;border:1px solid #30243d;border-radius:9px;selection-background-color:#39234d;selection-color:#fff}}
            QHeaderView::section{{background:#211a2b;color:#cfc2dd;padding:10px;border:0;border-bottom:1px solid #49345f;font-size:10px;font-weight:900}}
            QPlainTextEdit{{background:#0d0a12;border:1px solid #30243d;border-radius:9px;padding:8px;color:#d9cfe5}}
            QScrollBar:vertical{{background:#100d17;width:10px;margin:0;border-radius:5px}}
            QScrollBar::handle:vertical{{background:#49345f;min-height:28px;border-radius:5px}}
            QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{{height:0}}
            QToolTip{{background:#21172d;color:#fff;border:1px solid {PURPLE};padding:6px}}
        """)
        self.build(); self.timer=QTimer(self); self.timer.timeout.connect(self.scan_step); self.refresh_timer=QTimer(self); self.refresh_timer.timeout.connect(self.refresh_page_step); self.refresh_running=False; self.overlay=Overlay(self); self.restore(); self.market_ready=bool(self.cfg.get("market_profile",{}).get("ready")); self.tabs.setTabEnabled(2,self.market_ready); self.start.setEnabled(self.market_ready); self.refresh_tables(); self.check_ocr(); self.grid_status()
    def card(self):
        f=QFrame(); f.setObjectName("card"); l=QVBoxLayout(f); l.setContentsMargins(14,12,14,12); return f,l
    def build(self):
        root=QWidget(); self.setCentralWidget(root); out=QVBoxLayout(root); out.setContentsMargins(22,18,22,18); out.setSpacing(14)
        header=QHBoxLayout(); brand=QVBoxLayout()
        title=QLabel("KOSA AUTOMARKET"); title.setStyleSheet("font-size:22px;font-weight:950;letter-spacing:2px;color:#fff")
        subtitle=QLabel("LIFESTEALPVP  /  LOCAL MARKET INTELLIGENCE"); subtitle.setObjectName("eyebrow")
        brand.addWidget(title); brand.addWidget(subtitle); header.addLayout(brand); header.addStretch()
        self.status=QLabel("● OCZEKUJE NA RYNEK"); self.status.setStyleSheet(f"color:{YELLOW};font-weight:900;background:#211a2b;border:1px solid #49345f;border-radius:9px;padding:9px 13px")
        header.addWidget(self.status); out.addLayout(header)
        self.tabs=QTabWidget(); self.tabs.setDocumentMode(True); self.tabs.setMovable(False); self.tabs.setTabPosition(QTabWidget.West)
        out.addWidget(self.tabs,1)
        self.make_dashboard(); self.make_scanner(); self.make_filters(); self.make_account(); self.make_history(); self.make_settings()
    def metric_card(self,caption,value):
        frame=QFrame(); frame.setObjectName("metricCard"); layout=QVBoxLayout(frame); layout.setContentsMargins(15,12,15,12); layout.setSpacing(5)
        cap=QLabel(caption); cap.setObjectName("metricCaption"); val=QLabel(str(value)); val.setObjectName("metricValue")
        layout.addWidget(cap); layout.addWidget(val); return frame,val
    def make_dashboard(self):
        p=QWidget(); v=QVBoxLayout(p); v.setContentsMargins(22,18,22,18); v.setSpacing(14)
        hero,hl=self.card(); hero.setObjectName("hero")
        eyebrow=QLabel("CONTROL CENTER  /  MARKET SCANNER"); eyebrow.setObjectName("eyebrow"); hl.addWidget(eyebrow)
        hero_title=QLabel("Znajdź najlepsze oferty."); hero_title.setObjectName("heroTitle"); hl.addWidget(hero_title)
        desc=QLabel("Skanowanie widocznego rynku, analiza cen i filtrowanie ofert — lokalnie, bez logowania do konta Roblox."); desc.setWordWrap(True); desc.setStyleSheet(f"color:{MUTED};font-size:12px"); hl.addWidget(desc)
        actions=QHBoxLayout()
        self.start=QPushButton("▶  START SCAN"); self.start.setObjectName("go"); self.start.setMinimumHeight(44); self.start.clicked.connect(self.start_scan)
        self.stop=QPushButton("■  STOP"); self.stop.setObjectName("stop"); self.stop.setMinimumHeight(44); self.stop.clicked.connect(self.stop_scan); self.stop.setEnabled(False)
        snap=QPushButton("◉  PODGLĄD EKRANU"); snap.setMinimumHeight(44); snap.clicked.connect(self.preview_screen)
        actions.addWidget(self.start,3); actions.addWidget(self.stop,1); actions.addWidget(snap,2); hl.addLayout(actions)
        self.progress=QLabel("Po zgodzie na ekran aplikacja automatycznie uruchomi pełną diagnostykę rynku. Item Registry i START odblokują się po zweryfikowaniu tooltipów."); self.progress.setWordWrap(True); self.progress.setStyleSheet(f"color:{MUTED};padding-top:4px"); hl.addWidget(self.progress)
        v.addWidget(hero)
        metrics=QHBoxLayout(); metrics.setSpacing(10)
        m,self.kpi_offers=self.metric_card("WYKRYTE OFERTY",len(self.history)); metrics.addWidget(m)
        m,self.kpi_rules=self.metric_card("AKTYWNE FILTRY",sum(1 for x in self.rules if x.get("enabled",True))); metrics.addWidget(m)
        m,self.kpi_buys=self.metric_card("ZAPISANE ZAKUPY",len(self.buys)); metrics.addWidget(m)
        m,self.kpi_prices=self.metric_card("GRUPY CEN",len(price_summary([Listing(item=x.get("item",""),price=x.get("price"),enchants=x.get("enchants",[]),repairs=x.get("repairs"),name_color=x.get("name_color","unknown")) for x in self.history]))); metrics.addWidget(m)
        v.addLayout(metrics)
        content=QHBoxLayout(); content.setSpacing(12)
        a,al=self.card(); al.addWidget(QLabel("PODGLĄD PULPITU")); self.preview=QLabel("Podgląd pojawi się po kliknięciu przycisku."); self.preview.setAlignment(Qt.AlignCenter); self.preview.setMinimumSize(440,280); self.preview.setStyleSheet("background:#08060d;border:1px dashed #49345f;border-radius:10px;color:#887b98"); al.addWidget(self.preview,1)
        b,bl=self.card(); loghead=QHBoxLayout(); logtitle=QLabel("LIVE ACTIVITY"); logtitle.setObjectName("eyebrow"); loghead.addWidget(logtitle); loghead.addStretch(); bl.addLayout(loghead)
        self.logbox=QPlainTextEdit(); self.logbox.setReadOnly(True); self.logbox.setPlaceholderText("Zdarzenia skanera pojawią się tutaj…"); bl.addWidget(self.logbox,1)
        content.addWidget(a,3); content.addWidget(b,2); v.addLayout(content,1)
        foot=QHBoxLayout(); self.dashboard_ocr=QLabel("OCR: sprawdzanie…"); self.dashboard_ocr.setStyleSheet(f"color:{MUTED};font-weight:700")
        self.dashboard_grid=QLabel("SIATKA: nieustawiona"); self.dashboard_grid.setStyleSheet(f"color:{MUTED};font-weight:700")
        foot.addWidget(self.dashboard_ocr); foot.addStretch(); foot.addWidget(self.dashboard_grid); v.addLayout(foot)
        self.tabs.addTab(p,"OVERVIEW")
    def make_scanner(self):
        p=QWidget(); v=QVBoxLayout(p); title=QLabel("SKANOWANIE WIDOCZNEJ STRONY RYNKU"); title.setStyleSheet("font-size:18px;font-weight:900"); v.addWidget(title)
        info=QLabel("Po wykryciu siatki aplikacja odczytuje nazwy i ceny z widocznych kart OCR bez przesuwania kursora. Najechanie na ofertę następuje wyłącznie wtedy, gdy podstawowe filtry pasują, a trzeba zweryfikować enchanty lub naprawy."); info.setWordWrap(True); info.setStyleSheet(f"color:{MUTED}"); v.addWidget(info)
        diag=QPushButton("① URUCHOM PEŁNĄ DIAGNOSTYKĘ RYNKU"); diag.setObjectName("go"); diag.clicked.connect(lambda: self.run_full_market_diagnostic()); v.addWidget(diag)
        self.diag_status=QLabel("Diagnostyka nieuruchomiona."); self.diag_status.setWordWrap(True); v.addWidget(self.diag_status)
        f,l=self.card(); self.grid_label=QLabel(); l.addWidget(self.grid_label); gridrow=QHBoxLayout()
        auto_grid=QPushButton("① AUTOMATYCZNIE WYKRYJ SIATKĘ 9 × 4"); auto_grid.setObjectName("go"); auto_grid.clicked.connect(self.detect_grid_automatically)
        b=QPushButton("ZAZNACZ RĘCZNIE"); b.clicked.connect(self.pick_grid)
        gridrow.addWidget(auto_grid); gridrow.addWidget(b); l.addLayout(gridrow)
        report_btn=QPushButton("ZAPISZ RAPORT DIAGNOSTYCZNY"); report_btn.clicked.connect(self.export_diagnostic_report); l.addWidget(report_btn)
        purchase_diag=QPushButton("DIAGNOSTYKA EKRANU POTWIERDZENIA ZAKUPU"); purchase_diag.clicked.connect(self.test_purchase_dialog); l.addWidget(purchase_diag)
        inventory_diag=QPushButton("TESTUJ WERYFIKACJĘ ITEMU W EKWIPUNKU"); inventory_diag.clicked.connect(self.test_inventory_item); l.addWidget(inventory_diag)
        form=QFormLayout(); self.cols=QSpinBox(); self.cols.setRange(1,18); self.cols.setValue(9); self.rows=QSpinBox(); self.rows.setRange(1,12); self.rows.setValue(4); self.delay=QDoubleSpinBox(); self.delay.setRange(.4,4); self.delay.setValue(1.0); self.delay.setSuffix(" s")
        form.addRow("Kolumny",self.cols); form.addRow("Rzędy",self.rows); form.addRow("Czas odczytu tooltipa",self.delay); l.addLayout(form); v.addWidget(f)
        rc,rl=self.card(); rl.addWidget(QLabel("AUTOMATYCZNE ODŚWIEŻANIE STRON"))
        ri=QLabel("Otwórz rynek w Robloxie i zostaw go widocznego. Program szuka jednej czerwonej i jednej zielonej kontrolki na dole ekranu; przy niejednoznacznym wyniku nie kliknie niczego."); ri.setWordWrap(True); ri.setStyleSheet(f"color:{MUTED}"); rl.addWidget(ri)
        self.refresh_delay=QDoubleSpinBox(); self.refresh_delay.setRange(2,30); self.refresh_delay.setValue(4); self.refresh_delay.setSuffix(" s"); rl.addWidget(QLabel("Odstęp między cyklami")); rl.addWidget(self.refresh_delay)
        self.transition_delay=QDoubleSpinBox(); self.transition_delay.setRange(.3,3); self.transition_delay.setSingleStep(.1); self.transition_delay.setValue(.7); self.transition_delay.setSuffix(" s"); rl.addWidget(QLabel("Czas po zmianie strony")); rl.addWidget(self.transition_delay)
        self.auto_refresh_scan=QCheckBox("Po skanowaniu 9 × 4 ofert odświeżaj rynek (zielony → czerwony) i skanuj ponownie"); self.auto_refresh_scan.setChecked(False); rl.addWidget(self.auto_refresh_scan)
        rr=QHBoxLayout(); self.detect_nav_btn=QPushButton("TESTUJ WYKRYWANIE"); self.detect_nav_btn.clicked.connect(self.test_navigation_detection)
        self.refresh_start_btn=QPushButton("▶ START ODŚWIEŻANIA"); self.refresh_start_btn.setObjectName("go"); self.refresh_start_btn.clicked.connect(self.start_page_refresh)
        self.refresh_stop_btn=QPushButton("■ STOP"); self.refresh_stop_btn.setObjectName("stop"); self.refresh_stop_btn.setEnabled(False); self.refresh_stop_btn.clicked.connect(self.stop_page_refresh)
        rr.addWidget(self.detect_nav_btn); rr.addWidget(self.refresh_start_btn); rr.addWidget(self.refresh_stop_btn); rl.addLayout(rr)
        self.refresh_status=QLabel("Odświeżanie wyłączone."); self.refresh_status.setWordWrap(True); rl.addWidget(self.refresh_status); v.addWidget(rc)
        note=QLabel("OCR kart działa bez hovera dla nazwy i ceny. Tooltip jest używany do weryfikacji szczegółów i auto-buy. Automatyczny zakup jest domyślnie wyłączony, wymaga osobnego potwierdzenia przy każdym START i zatrzymuje skan po maksymalnie jednej transakcji."); note.setWordWrap(True); note.setStyleSheet("background:#21182c;border:1px solid #49345f;border-radius:9px;padding:12px"); v.addWidget(note); v.addStretch(); self.tabs.addTab(p,"Skaner rynku")
    def make_filters(self):
        p=QWidget(); v=QVBoxLayout(p); f,l=self.card(); l.addWidget(QLabel("DODAJ FILTR"))
        row=QHBoxLayout(); self.item=QLineEdit(); self.item.setPlaceholderText("Np. Diamond Helmet"); self.limit=QDoubleSpinBox(); self.limit.setRange(0,999999999); self.limit.setValue(5000); self.limit.setPrefix("$ "); row.addWidget(self.item,3); row.addWidget(self.limit,1); l.addLayout(row)
        enchantrow=QHBoxLayout(); enchantrow.addWidget(QLabel("Enchanty:")); self.enchant_mode=QComboBox(); self.enchant_mode.addItem("Dowolne","any"); self.enchant_mode.addItem("Bez enchantów","none"); self.enchant_mode.addItem("Wymagane wybrane","required"); enchantrow.addWidget(self.enchant_mode); l.addLayout(enchantrow); self.enchants=QLineEdit(); self.enchants.setPlaceholderText("Wymagane księgi, oddziel przecinkami"); l.addWidget(self.enchants)
        enchant_names=[x.display_name for x in CONFIRMED_ENCHANTS]
        completer=QCompleter(enchant_names,self.enchants); completer.setCaseSensitivity(Qt.CaseInsensitive); completer.setFilterMode(Qt.MatchContains)
        self.enchants.setCompleter(completer)
        enchant_hint=QLabel("Księgi LIFESTEALPVP: "+", ".join(enchant_names))
        enchant_hint.setWordWrap(True); enchant_hint.setStyleSheet(f"color:{MUTED};padding:4px")
        l.addWidget(enchant_hint)
        self.exact_name=QCheckBox("Wymagaj dokładnej nazwy"); self.ignore_named=QCheckBox("Ignoruj kolorowe/custom nazwy (domyślnie)"); self.ignore_named.setChecked(True)
        l.addWidget(self.exact_name); l.addWidget(self.ignore_named)
        colorrow=QHBoxLayout(); colorrow.addWidget(QLabel("Kolor nazwy:")); self.name_color=QComboBox(); self.name_color.addItem("Dowolny",""); self.name_color.addItem("Biały / neutralny","neutral"); self.name_color.addItem("Czerwony","red"); self.name_color.addItem("Niebieski","blue"); self.name_color.addItem("Zielony","green"); self.name_color.addItem("Żółty","yellow"); self.name_color.addItem("Fioletowy","purple"); colorrow.addWidget(self.name_color); l.addLayout(colorrow)
        row=QHBoxLayout(); self.minrep_enabled=QCheckBox("Min"); self.minrep=QSpinBox(); self.minrep.setRange(0,999); self.minrep.setPrefix("Naprawy min: "); self.maxrep_enabled=QCheckBox("Max"); self.maxrep=QSpinBox(); self.maxrep.setRange(0,999); self.maxrep.setPrefix("Naprawy max: ")
        self.add_rule_btn=QPushButton("＋  DODAJ DO REGISTRY"); self.add_rule_btn.setObjectName("go"); self.add_rule_btn.clicked.connect(self.add_rule)
        row.addWidget(self.minrep_enabled); row.addWidget(self.minrep); row.addWidget(self.maxrep_enabled); row.addWidget(self.maxrep); row.addWidget(self.add_rule_btn); l.addLayout(row); v.addWidget(f)
        searchrow=QHBoxLayout(); self.rule_search=QLineEdit(); self.rule_search.setPlaceholderText("Filtruj registry po nazwie, enchantach lub kolorze…"); self.rule_search.textChanged.connect(self.filter_rules); searchrow.addWidget(self.rule_search); v.addLayout(searchrow)
        self.rules_table=QTableWidget(0,7); self.rules_table.setHorizontalHeaderLabels(["ITEM / TARGET","MAX PRICE","ENCHANTS","REPAIRS","NAME RULE","COLOR","STATUS"]); self.style_table(self.rules_table); self.rules_table.setSelectionMode(QAbstractItemView.SingleSelection); self.rules_table.cellDoubleClicked.connect(lambda row,col:self.edit_rule()); v.addWidget(self.rules_table,1)
        row=QHBoxLayout(); edit=QPushButton("EDYTUJ"); edit.clicked.connect(self.edit_rule); duplicate=QPushButton("DUPLIKUJ"); duplicate.clicked.connect(self.duplicate_rule); rm=QPushButton("USUŃ"); rm.clicked.connect(self.remove_rule); tg=QPushButton("WŁĄCZ / WYŁĄCZ"); tg.clicked.connect(self.toggle_rule); cancel=QPushButton("WYCZYŚĆ FORMULARZ"); cancel.clicked.connect(self.cancel_rule_edit)
        row.addWidget(edit); row.addWidget(duplicate); row.addWidget(rm); row.addWidget(tg); row.addWidget(cancel); row.addStretch(); v.addLayout(row); self.tabs.addTab(p,"ITEM REGISTRY")
    def make_account(self):
        p=QWidget(); v=QVBoxLayout(p); f,l=self.card(); l.addWidget(QLabel("DANE DO OVERLAYA"))
        note=QLabel("Nick i saldo wpisujesz ręcznie. Program nie loguje się na konto Roblox. Zakupy dopisujesz po potwierdzeniu w grze."); note.setWordWrap(True); note.setStyleSheet(f"color:{MUTED}"); l.addWidget(note)
        form=QFormLayout(); self.nick=QLineEdit(); self.nick.setPlaceholderText("Nick Roblox"); self.balance=QLineEdit(); self.balance.setPlaceholderText("Np. 125.4k"); self.pnl=QLineEdit(); self.pnl.setPlaceholderText("Np. +12 500"); form.addRow("Nick",self.nick); form.addRow("Saldo",self.balance); form.addRow("Bilans",self.pnl); l.addLayout(form)
        row=QHBoxLayout(); sv=QPushButton("ZAPISZ"); sv.clicked.connect(self.save_all); ov=QPushButton("POKAŻ / UKRYJ OVERLAY"); ov.clicked.connect(self.toggle_overlay); row.addWidget(sv); row.addWidget(ov); l.addLayout(row); v.addWidget(f)
        f2,l2=self.card(); l2.addWidget(QLabel("RĘCZNY REJESTR ZAKUPÓW")); note2=QLabel("To lokalny rejestr wpisów — nie oznacza automatycznie potwierdzonej transakcji w Robloxie."); note2.setWordWrap(True); note2.setStyleSheet(f"color:{MUTED}"); l2.addWidget(note2)
        row=QHBoxLayout(); self.buyname=QLineEdit(); self.buyname.setPlaceholderText("Nazwa przedmiotu"); self.buyprice=QDoubleSpinBox(); self.buyprice.setRange(0,999999999); self.buyprice.setPrefix("$ "); add=QPushButton("DODAJ WPIS"); add.clicked.connect(self.add_buy); row.addWidget(self.buyname,3); row.addWidget(self.buyprice,1); row.addWidget(add); l2.addLayout(row)
        self.buytable=QTableWidget(0,3); self.buytable.setHorizontalHeaderLabels(["PRZEDMIOT","CENA","DATA"]); self.style_table(self.buytable); l2.addWidget(self.buytable)
        row=QHBoxLayout(); remove=QPushButton("USUŃ ZAZNACZONY"); remove.clicked.connect(self.remove_buy); clear=QPushButton("WYCZYŚĆ REJESTR"); clear.clicked.connect(self.clear_buys); row.addWidget(remove); row.addWidget(clear); row.addStretch(); l2.addLayout(row)
        v.addWidget(f2,1); self.tabs.addTab(p,"Konto / overlay")
    def make_history(self):
        p=QWidget(); v=QVBoxLayout(p); v.setContentsMargins(18,16,18,16); v.setSpacing(10)
        head=QHBoxLayout(); title=QLabel("MARKET INTELLIGENCE / HISTORIA I CENY"); title.setObjectName("eyebrow"); head.addWidget(title); head.addStretch()
        self.history_count=QLabel("0 zapisanych obserwacji"); self.history_count.setStyleSheet(f"color:{MUTED};font-weight:700"); head.addWidget(self.history_count); v.addLayout(head)
        tools=QHBoxLayout(); self.history_search=QLineEdit(); self.history_search.setPlaceholderText("Szukaj po nazwie, sprzedawcy, enchantach lub kolorze…"); self.history_search.textChanged.connect(self.filter_history)
        export=QPushButton("EKSPORT CSV"); export.clicked.connect(self.export_history_csv); clear=QPushButton("WYCZYŚĆ HISTORIĘ"); clear.clicked.connect(self.clear_history)
        tools.addWidget(self.history_search,4); tools.addWidget(export); tools.addWidget(clear); v.addLayout(tools)
        v.addWidget(QLabel("HISTORIA WYKRYTYCH OFERT"))
        self.histtable=QTableWidget(0,8); self.histtable.setHorizontalHeaderLabels(["CZAS","PRZEDMIOT","CENA","SPRZEDAWCA","ENCHANTY","NAPRAWY","KOLOR","WYGASA"]); self.style_table(self.histtable); v.addWidget(self.histtable,3)
        v.addWidget(QLabel("ANALIZA CEN • MEDIANA I ROZRZUT"))
        self.pricetable=QTableWidget(0,9); self.pricetable.setHorizontalHeaderLabels(["PRZEDMIOT","ENCHANTY","NAPRAWY","KOLOR","PRÓBKI","MEDIANA","MIN–MAX","NAJNOWSZA","NAJSTARSZA"]); self.style_table(self.pricetable); v.addWidget(self.pricetable,2)
        self.tabs.addTab(p,"Historia / ceny")
    def make_settings(self):
        p=QWidget(); v=QVBoxLayout(p); v.setContentsMargins(22,18,22,18); v.setSpacing(14)
        timing,tl=self.card(); tl.addWidget(QLabel("TIMING / SCANNER ENGINE"))
        def timing_row(label,slider,readout):
            row=QHBoxLayout(); name=QLabel(label); name.setMinimumWidth(150); row.addWidget(name); row.addWidget(slider,1); row.addWidget(readout); tl.addLayout(row)
        self.refresh_slider=QSlider(Qt.Horizontal); self.refresh_slider.setRange(2,30); self.refresh_slider.setValue(4); self.refresh_value=QLabel("4 s"); self.refresh_value.setMinimumWidth(52)
        self.refresh_slider.valueChanged.connect(lambda value:(self.refresh_delay.setValue(value),self.refresh_value.setText(f"{value} s")))
        self.refresh_delay.valueChanged.connect(lambda value:self.refresh_slider.setValue(int(value)))
        timing_row("REFRESH RATE",self.refresh_slider,self.refresh_value)
        self.action_slider=QSlider(Qt.Horizontal); self.action_slider.setRange(4,40); self.action_slider.setValue(10); self.action_value=QLabel("1.0 s"); self.action_value.setMinimumWidth(52)
        self.action_slider.valueChanged.connect(lambda value:(self.delay.setValue(value/10),self.action_value.setText(f"{value/10:.1f} s")))
        self.delay.valueChanged.connect(lambda value:self.action_slider.setValue(int(round(value*10))))
        timing_row("ACTION DELAY",self.action_slider,self.action_value)
        self.restart_slider=QSlider(Qt.Horizontal); self.restart_slider.setRange(3,30); self.restart_slider.setValue(7); self.restart_value=QLabel("0.7 s"); self.restart_value.setMinimumWidth(52)
        self.restart_slider.valueChanged.connect(lambda value:(self.transition_delay.setValue(value/10),self.restart_value.setText(f"{value/10:.1f} s")))
        self.transition_delay.valueChanged.connect(lambda value:self.restart_slider.setValue(int(round(value*10))))
        timing_row("RESTART DELAY",self.restart_slider,self.restart_value)
        self.confirm_slider=QSlider(Qt.Horizontal); self.confirm_slider.setRange(1,50); self.confirm_slider.setValue(10); self.confirm_slider.valueChanged.connect(lambda value:self.confirm_value.setText(f"{value/10:.1f} s")); self.confirm_slider.setEnabled(False); self.confirm_slider.setToolTip("Zablokowane: automatyczny zakup nie jest aktywny.")
        self.confirm_value=QLabel("0.0 s"); self.confirm_value.setMinimumWidth(52); self.confirm_value.setStyleSheet(f"color:{YELLOW};font-weight:900")
        timing_row("CONFIRM DELAY",self.confirm_slider,self.confirm_value)
        self.auto_buy=QCheckBox("WŁĄCZ AUTOMATYCZNY ZAKUP — tylko po pełnej weryfikacji tooltipa i dialogu")
        self.auto_buy.setChecked(False)
        self.auto_buy.setToolTip("Domyślnie wyłączone. Po włączeniu aplikacja może kliknąć ofertę i zielone Potwierdź zakup, ale tylko po przejściu wszystkich bramek bezpieczeństwa. Po jednej transakcji skanowanie zatrzymuje się.")
        self.auto_buy.toggled.connect(self._toggle_auto_buy)
        tl.addWidget(self.auto_buy)
        confirm_note=QLabel("Zakup wymaga dokładnej zgodności nazwy i ceny, rozpoznanego sprzedawcy, spełnienia filtrów oraz dwóch stabilnych odczytów dialogu z zielonym przyciskiem po lewej. Po jednej próbie skaner zatrzymuje się; weryfikacja ekwipunku pozostaje osobnym krokiem."); confirm_note.setWordWrap(True); confirm_note.setStyleSheet(f"color:{MUTED}"); tl.addWidget(confirm_note); v.addWidget(timing)
        f,l=self.card(); l.addWidget(QLabel("OCR ENGINE")); self.tesspath=QLineEdit(); self.tesspath.setPlaceholderText("Zostaw puste, jeśli OCR jest dołączony"); l.addWidget(self.tesspath)
        row=QHBoxLayout(); ch=QPushButton("WSKAŻ TESSERACT.EXE"); ch.clicked.connect(self.choose_tess); test=QPushButton("TEST OCR"); test.clicked.connect(self.check_ocr); row.addWidget(ch); row.addWidget(test); l.addLayout(row); self.ocrlabel=QLabel(); l.addWidget(self.ocrlabel); v.addWidget(f)
        self.sound=QCheckBox("Sygnał przy znalezieniu okazji"); self.sound.setChecked(True); v.addWidget(self.sound)
        profile,pl=self.card(); pl.addWidget(QLabel("BACKUP / RESTORE USTAWIEŃ"))
        backup_note=QLabel("Kopia zawiera filtry i ustawienia skanera. Nie eksportuje nicku, salda, zgody na przechwytywanie ekranu, ścieżki OCR ani współrzędnych monitora."); backup_note.setWordWrap(True); backup_note.setStyleSheet(f"color:{MUTED}"); pl.addWidget(backup_note)
        row=QHBoxLayout(); export_cfg=QPushButton("EKSPORTUJ BACKUP JSON"); export_cfg.clicked.connect(self.export_settings_backup); import_cfg=QPushButton("IMPORTUJ BACKUP JSON"); import_cfg.clicked.connect(self.import_settings_backup); row.addWidget(export_cfg); row.addWidget(import_cfg); pl.addLayout(row); v.addWidget(profile)
        privacy,pr=self.card(); pr.addWidget(QLabel("PRYWATNOŚĆ I KALIBRACJA"))
        privacy_note=QLabel("Zgoda na analizę pulpitu jest zapamiętywana lokalnie. Możesz ją cofnąć; przy następnym przechwyceniu aplikacja zapyta ponownie. Kalibrację siatki można usunąć, aby wykryć ją od nowa."); privacy_note.setWordWrap(True); privacy_note.setStyleSheet(f"color:{MUTED}"); pr.addWidget(privacy_note)
        row=QHBoxLayout(); revoke=QPushButton("COFNIJ ZGODĘ NA EKRAN"); revoke.clicked.connect(self.revoke_screen_consent); reset_grid=QPushButton("RESETUJ SIATKĘ RYNKU"); reset_grid.clicked.connect(self.reset_market_grid); row.addWidget(revoke); row.addWidget(reset_grid); pr.addLayout(row); v.addWidget(privacy)
        npc,nl=self.card(); nl.addWidget(QLabel("AUTOMATYCZNY POWRÓT DO NPC"))
        npc_note=QLabel("Jednorazowo wskaż NPC na zrzucie ekranu świata. Po każdym zweryfikowanym zakupie aplikacja może kliknąć ten punkt dokładnie raz, a następnie wymaga dwóch odczytów potwierdzających ponowne otwarcie rynku. Przy włączonym auto-buy nowy zakup jest możliwy dopiero po ręcznej weryfikacji inventory i potwierdzeniu powrotu. Nie porusza postacią ani kamerą. Jeśli ekran/monitor zmieni geometrię, kliknięcie zostanie zablokowane.")
        npc_note.setWordWrap(True); npc_note.setStyleSheet(f"color:{MUTED}"); nl.addWidget(npc_note)
        self.auto_npc_return=QCheckBox("PO ZWERYFIKOWANYM ZAKUPIE OTWÓRZ RYNEK PONOWNIE")
        self.auto_npc_return.setChecked(False); self.auto_npc_return.toggled.connect(self._toggle_npc_return); nl.addWidget(self.auto_npc_return)
        self.npc_point_status=QLabel("Punkt NPC: nieustawiony"); self.npc_point_status.setStyleSheet(f"color:{YELLOW};font-weight:700"); nl.addWidget(self.npc_point_status)
        npcrow=QHBoxLayout(); choose_npc=QPushButton("WYBIERZ NPC ZE ZRZUTU"); choose_npc.clicked.connect(self.choose_npc_point); clear_npc=QPushButton("USUŃ PUNKT"); clear_npc.clicked.connect(self.clear_npc_point); npcrow.addWidget(choose_npc); npcrow.addWidget(clear_npc); nl.addLayout(npcrow); v.addWidget(npc)
        sv=QPushButton("ZAPISZ USTAWIENIA"); sv.clicked.connect(self.save_all); v.addWidget(sv,alignment=Qt.AlignLeft); v.addStretch(); self.tabs.addTab(p,"SETTINGS")
    def _toggle_auto_buy(self, enabled):
        self.confirm_slider.setEnabled(bool(enabled))
        self.confirm_slider.setToolTip("Opóźnienie przed kliknięciem zielonego przycisku." if enabled else "Zablokowane, ponieważ automatyczny zakup jest wyłączony.")
        self.confirm_value.setText(f"{self.confirm_slider.value()/10:.1f} s" if enabled else "LOCKED")
        self.confirm_value.setStyleSheet(f"color:{GREEN if enabled else YELLOW};font-weight:900")
        if hasattr(self, "cfg"):
            self.cfg["auto_buy_enabled"] = bool(enabled)
            self.save_all()

    def _toggle_npc_return(self, enabled):
        if enabled:
            try:
                NPCInteractionPoint.from_dict(self.cfg.get("npc_interaction_point"))
            except Exception:
                QMessageBox.warning(self, "Brak kalibracji NPC",
                    "Najpierw wybierz poprawny punkt NPC ze zrzutu ekranu w zwykłym widoku świata.")
                self.auto_npc_return.blockSignals(True)
                self.auto_npc_return.setChecked(False)
                self.auto_npc_return.blockSignals(False)
                enabled = False
        if hasattr(self, "cfg"):
            self.cfg["auto_npc_return_enabled"] = bool(enabled)
            self.save_all()

    def style_table(self,t):
        t.setAlternatingRowColors(True); t.setSelectionBehavior(QTableWidget.SelectRows); t.setEditTriggers(QTableWidget.NoEditTriggers); t.verticalHeader().hide(); t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    def restore(self):
        self.nick.setText(self.cfg.get("roblox_nick","")); self.balance.setText(self.cfg.get("balance","")); self.pnl.setText(self.cfg.get("pnl","")); self.tesspath.setText(self.cfg.get("tesseract_path","")); self.sound.setChecked(self.cfg.get("sound",True)); self.refresh_delay.setValue(float(self.cfg.get("refresh_delay",4))); self.transition_delay.setValue(float(self.cfg.get("transition_delay",.7))); self.delay.setValue(float(self.cfg.get("tooltip_delay",1.0))); self.auto_refresh_scan.setChecked(self.cfg.get("auto_refresh_after_scan",False)); self.auto_buy.setChecked(bool(self.cfg.get("auto_buy_enabled",False))); self.confirm_slider.setValue(int(self.cfg.get("confirm_delay_tenths",10))); self.auto_npc_return.setChecked(bool(self.cfg.get("auto_npc_return_enabled",False))); self._refresh_npc_point_status()
    def log(self,msg): self.logbox.appendPlainText(f"[{time.strftime('%H:%M:%S')}] {msg}")
    def check_ocr(self):
        try:
            if self.tesspath.text().strip():
                pytesseract.pytesseract.tesseract_cmd=self.tesspath.text().strip()
            tessdata_dir=tessdata_path_for_executable(pytesseract.pytesseract.tesseract_cmd)
            if tessdata_dir:
                os.environ["TESSDATA_PREFIX"]=tessdata_dir
            ver=pytesseract.get_tesseract_version()
            languages=set(pytesseract.get_languages(config=""))
            missing=missing_ocr_languages(languages)
            if missing:
                message=("Brak danych językowych OCR: "+", ".join(missing)+
                         ". Zainstaluj pliki traineddata eng i pol w katalogu tessdata Tesseracta.")
                self.ocrlabel.setText("OCR NIEKOMPLETNY • brak "+", ".join(missing))
                self.ocrlabel.setStyleSheet(f"color:{RED}")
                self.log(message)
                return False
            self.ocrlabel.setText("OCR GOTOWY • Tesseract "+str(ver)+" • ENG+POL")
            self.ocrlabel.setStyleSheet(f"color:{GREEN}")
            if hasattr(self,"dashboard_ocr"): self.dashboard_ocr.setText("OCR: GOTOWY • ENG + POL"); self.dashboard_ocr.setStyleSheet(f"color:{GREEN};font-weight:800")
            return True
        except Exception as e:
            self.ocrlabel.setText("OCR BŁĄD • "+str(e))
            self.ocrlabel.setStyleSheet(f"color:{RED}")
            return False
    def choose_tess(self):
        p,_=QFileDialog.getOpenFileName(self,"Wybierz tesseract.exe","","Program (*.exe)")
        if p:self.tesspath.setText(p); self.check_ocr()
    def export_settings_backup(self):
        self.save_all()
        path,_=QFileDialog.getSaveFileName(self,"Eksport ustawień","KosaAutoMarket-settings.json","JSON (*.json)")
        if not path:return
        if not path.lower().endswith(".json"):path += ".json"
        try:
            payload=create_settings_backup(self.cfg,self.rules)
            Path(path).write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding="utf-8")
            self.log("Wyeksportowano backup ustawień i filtrów.")
            QMessageBox.information(self,"Backup zapisany","Ustawienia skanera i Item Registry zostały wyeksportowane.")
        except Exception as error:QMessageBox.warning(self,"Eksport ustawień",str(error))
    def import_settings_backup(self):
        path,_=QFileDialog.getOpenFileName(self,"Import ustawień","","JSON (*.json)")
        if not path:return
        try:
            payload=json.loads(Path(path).read_text(encoding="utf-8"))
            imported=validate_settings_backup(payload)
        except Exception as error:
            QMessageBox.warning(self,"Nieprawidłowy backup",str(error)); return
        answer=QMessageBox.question(self,"Zastąpić ustawienia?","Import zastąpi obecne filtry i ustawienia skanera. Nick, saldo, zgoda na ekran i kalibracja monitora pozostaną bez zmian. Kontynuować?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        self.rules=imported.pop("rules")
        self.cfg.update(imported)
        self.restore(); self.save_all(); self.refresh_tables(); self.overlay.refresh()
        self.log(f"Zaimportowano backup ustawień: {len(self.rules)} reguł.")
        QMessageBox.information(self,"Import zakończony",f"Zaimportowano {len(self.rules)} reguł i ustawienia skanera.")
    def revoke_screen_consent(self):
        if not self.cfg.get("screen_capture_consent",False):
            QMessageBox.information(self,"Zgoda na ekran","Zgoda nie jest obecnie zapisana."); return
        answer=QMessageBox.question(self,"Cofnąć zgodę?","Aplikacja poprosi o zgodę ponownie przed następnym przechwyceniem pulpitu.",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        self.cfg["screen_capture_consent"]=False; self.cfg.pop("market_profile",None); self.save_all(); self.set_market_ready(False,"● ZGODA COFNIĘTA — diagnostyka wymagana ponownie."); self.log("Użytkownik cofnął zapisaną zgodę na przechwytywanie ekranu.")
    def reset_market_grid(self):
        if not self.grid:
            QMessageBox.information(self,"Kalibracja rynku","Nie ma zapisanej siatki do usunięcia."); return
        answer=QMessageBox.question(self,"Usunąć kalibrację?","Usunąć zapisane współrzędne siatki rynku? Przy następnym skanowaniu trzeba będzie wykryć ją ponownie lub zaznaczyć ręcznie.",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        self.grid=None; self.cfg.pop("market_grid",None); self.cfg.pop("market_grid_detection",None); self.cfg.pop("market_profile",None); self.save_all(); self.set_market_ready(False,"● SIATKA ZRESETOWANA — pełna diagnostyka wymagana ponownie."); self.grid_status()
        self.log("Usunięto zapisaną kalibrację siatki rynku.")
    def grid_status(self):
        self.grid_label.setText("SIATKA USTAWIONA" if self.grid else "BRAK SIATKI — auto-detekcja przy START")
        self.grid_label.setStyleSheet(f"color:{GREEN if self.grid else YELLOW};font-weight:bold")
        self.status.setText("● GOTOWY DO SKANOWANIA" if self.grid else "● OCZEKUJE NA RYNEK")
        self.status.setStyleSheet(f"color:{GREEN if self.grid else YELLOW};font-weight:900;background:#211a2b;border:1px solid #49345f;border-radius:9px;padding:9px 13px")
        if hasattr(self,"dashboard_grid"): self.dashboard_grid.setText("SIATKA: ustawiona" if self.grid else "SIATKA: auto-detekcja przy START")
    def ensure_screen_consent(self):
        if self.cfg.get("screen_capture_consent", False):
            return True
        answer=QMessageBox.question(self, "Zgoda na podgląd ekranu",
            "Kosa AutoMarket przechwyci obraz pulpitu i przeanalizuje go lokalnie, aby rozpoznać widoczny rynek Roblox. Obraz nie jest wysyłany na serwer. Czy wyrażasz zgodę?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        if answer != QMessageBox.Yes:
            self.log("Brak zgody na przechwytywanie ekranu — operacja anulowana.")
            return False
        self.cfg["screen_capture_consent"] = True
        self.save_all()
        self.log("Zgoda na lokalną analizę obrazu ekranu zapisana.")
        return True

    def _capture_game_desktop(self):
        was_main_visible = self.isVisible()
        was_overlay_visible = self.overlay.isVisible()
        if was_main_visible:
            self.hide()
        if was_overlay_visible:
            self.overlay.hide()
        QApplication.processEvents()
        time.sleep(0.18)
        try:
            return capture_desktop()
        finally:
            if was_main_visible:
                self.showNormal()
                self.raise_()
                self.activateWindow()
            if was_overlay_visible:
                self.overlay.refresh()
                self.overlay.show()

    def set_market_ready(self, ready: bool, message: str = ""):
        self.market_ready = bool(ready)
        self.tabs.setTabEnabled(2, self.market_ready)
        self.start.setEnabled(self.market_ready)
        if hasattr(self, "status"):
            self.status.setText("● DIAGNOSTYKA ZALICZONA" if self.market_ready else "● WYMAGANA DIAGNOSTYKA")
            self.status.setStyleSheet(f"color:{GREEN if self.market_ready else YELLOW};font-weight:900;background:#211a2b;border:1px solid #49345f;border-radius:9px;padding:9px 13px")
        if message and hasattr(self, "diag_status"):
            self.diag_status.setText(message)
            self.diag_status.setStyleSheet(f"color:{GREEN if self.market_ready else RED};font-weight:bold")

    def startup_onboarding(self):
        if not self.ensure_screen_consent():
            return
        self.log("Zgoda na ekran aktywna. Rozpoczynam automatyczną diagnostykę rynku; upewnij się, że rynek LIFESTEALPVP jest widoczny.")
        QTimer.singleShot(650, lambda: self.run_full_market_diagnostic(ask_confirmation=False))

    def run_full_market_diagnostic(self, ask_confirmation=True):
        if not self.ensure_screen_consent():
            return
        if ask_confirmation:
            answer = QMessageBox.question(
                self, "Pełna diagnostyka rynku",
                "Otwórz rynek LIFESTEALPVP i pozostaw go na wierzchu. Program rozpozna rynek i siatkę 9 × 4, a następnie powoli najedzie na maksymalnie 4 czytelne oferty, aby sprawdzić tooltipy. Nie kliknie żadnej oferty ani przycisku zakupu. Kontynuować?",
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
            )
            if answer != QMessageBox.Yes:
                return

        was_main_visible = self.isVisible()
        was_overlay_visible = self.overlay.isVisible()
        old_position = pyautogui.position()
        samples = []
        try:
            self.hide()
            if was_overlay_visible:
                self.overlay.hide()
            QApplication.processEvents()
            time.sleep(0.25)

            image, offset = capture_desktop()
            report = analyse_market_screen(image)
            if not report.market_detected:
                self.cfg.pop("market_profile", None)
                self.save_all()
                self.set_market_ready(False, "● NIE ROZPOZNANO RYNKU — otwórz rynek NPC i ponów diagnostykę.")
                QMessageBox.warning(self, "Diagnostyka nieudana",
                    report.message + "\n\nNie odblokowano Item Registry ani START.")
                return

            detected_grid = detect_listing_grid(image, market_confirmed=True)
            if detected_grid is None:
                self.cfg.pop("market_profile", None)
                self.save_all()
                self.set_market_ready(False, "● RYNEK WYKRYTY, ALE NIE UDAŁO SIĘ POTWIERDZIĆ SIATKI 9 × 4.")
                QMessageBox.warning(self, "Nie wykryto siatki",
                    "Rynek został rozpoznany, ale automatyczna detekcja nie potwierdziła granic 9 × 4. Nie odblokowano konfiguracji. Zapisz raport diagnostyczny lub spróbuj ponownie.")
                return

            cards = read_visible_cards(
                image,
                (detected_grid.left, detected_grid.top, detected_grid.width, detected_grid.height),
                columns=9, rows=4,
            )
            candidates = choose_sample_cards(cards, limit=4)
            if len(candidates) < 3:
                self.cfg.pop("market_profile", None)
                self.save_all()
                self.set_market_ready(False, "● ZA MAŁO CZYTELNYCH OFERT DO SPRAWDZENIA TOOLTIPÓW.")
                QMessageBox.warning(self, "Za mało czytelnych ofert",
                    f"OCR rozpoznał tylko {len(candidates)} różnych kart z nazwą i ceną. Potrzebne są co najmniej 3. Upewnij się, że rynek jest w pełni widoczny.")
                return

            self.diag_status.setText("● RYNEK I SIATKA ROZPOZNANE — sprawdzam tooltipy. Nie ruszaj myszą.")
            self.diag_status.setStyleSheet(f"color:{YELLOW};font-weight:bold")
            self.log("Rozpoznano rynek i siatkę 9×4. Rozpoczynam powolny odczyt tooltipów.")
            QApplication.processEvents()

            for number, card in enumerate(candidates, start=1):
                center_x = offset[0] + detected_grid.left + round((card.column + 0.5) * detected_grid.width / 9)
                center_y = offset[1] + detected_grid.top + round((card.row + 0.5) * detected_grid.height / 4)
                pyautogui.moveTo(center_x, center_y, duration=0.45)
                time.sleep(max(0.8, float(self.delay.value())))
                tooltip_image = capture_tooltip_near(center_x, center_y)
                tooltip_text = ocr_image(tooltip_image)
                try:
                    data = pytesseract.image_to_data(
                        tooltip_image, lang="eng+pol", config="--psm 6",
                        output_type=pytesseract.Output.DICT,
                    )
                    scores = [float(value) for value in data.get("conf", []) if float(value) >= 0]
                    confidence = (sum(scores) / len(scores) / 100.0) if scores else 0.0
                except Exception:
                    confidence = 0.0
                sample = validate_tooltip_sample(card, tooltip_text, confidence)
                samples.append(sample)
                self.log(
                    f"Tooltip {number}/{len(candidates)}: {card.item} • karta {card.price:g} • "
                    + ("ZGODNY" if sample.verified else "NIEPOTWIERDZONY")
                )
                QApplication.processEvents()

            from market_capture import ScreenRegion
            grid = ScreenRegion(
                offset[0] + detected_grid.left, offset[1] + detected_grid.top,
                detected_grid.width, detected_grid.height,
            )
            profile = build_market_profile(report, grid, samples, min_verified=3)
            if profile is None:
                verified_count = sum(1 for sample in samples if sample.verified)
                self.cfg.pop("market_profile", None)
                self.save_all()
                self.set_market_ready(False,
                    f"● DIAGNOSTYKA NIEZALICZONA • zgodne tooltipy: {verified_count}/{len(samples)}.")
                QMessageBox.warning(self, "Diagnostyka niezaliczona",
                    f"Potwierdzono {verified_count} z {len(samples)} tooltipów. Wymagane są co najmniej 3 zgodne odczyty nazwy i ceny oraz przynajmniej jeden odczyt sprzedawcy. Nie odblokowano filtrów ani START.")
                return

            self.grid = grid
            self.cfg["market_grid"] = grid.as_dict()
            self.cfg["market_grid_detection"] = detected_grid.to_dict()
            self.cfg["market_profile"] = profile
            self.save_all()
            self.grid_status()
            self._show_grid_detection_preview(image, detected_grid)
            verified_count = len(profile["verified_tooltips"])
            seller_count = sum(1 for sample in profile["verified_tooltips"] if sample["seller_detected"])
            self.set_market_ready(True,
                f"● SUKCES • rynek, siatka 9×4 i {verified_count} tooltipy potwierdzone • sprzedawca wykryty w {seller_count} próbkach.")
            self.log("Pełna diagnostyka zakończona sukcesem. Odblokowano Item Registry i START.")
            QMessageBox.information(self, "Diagnostyka zakończona sukcesem",
                f"Rynek i siatka 9×4 zostały rozpoznane.\nPotwierdzone tooltipy: {verified_count}/{len(samples)}\nPróbki ze sprzedawcą: {seller_count}\n\nMożesz teraz dodawać przedmioty i filtry oraz uruchomić START. Zakup nadal wymaga osobnego bezpiecznego wdrożenia.")
        except Exception as error:
            self.cfg.pop("market_profile", None)
            self.save_all()
            self.set_market_ready(False, "● BŁĄD PEŁNEJ DIAGNOSTYKI: " + str(error))
            self.log("Błąd pełnej diagnostyki: " + str(error))
            QMessageBox.warning(self, "Pełna diagnostyka", str(error))
        finally:
            try:
                pyautogui.moveTo(old_position.x, old_position.y, duration=0.15)
            except Exception:
                pass
            if was_main_visible:
                self.showNormal()
                self.raise_()
                self.activateWindow()
            if was_overlay_visible:
                self.overlay.refresh()
                self.overlay.show()

    def diagnose_market(self):
        if not self.ensure_screen_consent():
            return
        while True:
            try:
                image, _ = self._capture_game_desktop()
                report = analyse_market_screen(image)
                anchors = ", ".join(report.anchors_found) or "brak"
                excluded = ", ".join(report.excluded_ui_detected) or "brak"
                details = (f"Ekran: {report.screen_width} × {report.screen_height}\n"
                    f"Monitory: {report.monitor_count}\n"
                    f"Punkty diagnostyczne: {report.market_score}\n"
                    f"Rozpoznane elementy rynku: {anchors}\n"
                    f"Wykluczone elementy: {excluded}\n\n{report.message}")
                if report.market_detected:
                    self.diag_status.setText("● WYKRYTO PRAWDOPODOBNY RYNEK — przyciski nawigacji nie są jeszcze zweryfikowane.")
                    self.diag_status.setStyleSheet(f"color:{GREEN};font-weight:bold")
                    self.status.setText("● DIAGNOSTYKA RYNKU OK")
                    self.status.setStyleSheet(f"color:{GREEN};font-weight:bold")
                    self.log("Diagnostyka: rynek rozpoznany; przyciski nawigacji wymagają osobnej weryfikacji.")
                    box=QMessageBox(self); box.setWindowTitle("Diagnostyka — sukces"); box.setIcon(QMessageBox.Information); box.setText(details)
                else:
                    self.diag_status.setText("● NIE ROZPOZNANO RYNKU — otwórz rynek NPC i spróbuj ponownie.")
                    self.diag_status.setStyleSheet(f"color:{RED};font-weight:bold")
                    self.log("Diagnostyka: nie potwierdzono rynku.")
                    box=QMessageBox(self); box.setWindowTitle("Diagnostyka — niepowodzenie"); box.setIcon(QMessageBox.Warning); box.setText(details)
                retry=box.addButton("SPRÓBUJ PONOWNIE", QMessageBox.AcceptRole)
                box.addButton("ZAMKNIJ", QMessageBox.RejectRole)
                box.exec()
                if box.clickedButton() is retry:
                    continue
                break
            except Exception as e:
                self.diag_status.setText("● BŁĄD DIAGNOSTYKI: " + str(e))
                self.diag_status.setStyleSheet(f"color:{RED};font-weight:bold")
                self.log("Błąd diagnostyki: " + str(e))
                QMessageBox.critical(self, "Błąd diagnostyki", str(e))
                break

    def detect_grid_automatically(self):
        if not self.ensure_screen_consent():
            return
        try:
            image, offset = self._capture_game_desktop()
            report = analyse_market_screen(image)
            if not report.market_detected:
                self.diag_status.setText("● NIE POTWIERDZONO RYNKU — automatyczna siatka nie zostanie ustawiona.")
                self.diag_status.setStyleSheet(f"color:{RED};font-weight:bold")
                QMessageBox.warning(self, "Brak potwierdzonego rynku",
                    "OCR nie potwierdził widoku rynku. Otwórz rynek NPC i spróbuj ponownie. Niczego nie kliknięto.")
                return
            result = detect_listing_grid(image, market_confirmed=True)
            if result is None:
                self.diag_status.setText("● RYNEK WYKRYTY, ALE GRANICE SIATKI SĄ NIEJEDNOZNACZNE.")
                self.diag_status.setStyleSheet(f"color:{YELLOW};font-weight:bold")
                QMessageBox.warning(self, "Nie wykryto siatki",
                    "Rynek został rozpoznany, ale nie znaleziono wystarczająco czytelnego regularnego układu 9 × 4. Nie zapisano współrzędnych. Użyj ręcznego zaznaczenia albo zapisz raport diagnostyczny.")
                return
            self.grid = ScreenRegion(offset[0] + result.left, offset[1] + result.top, result.width, result.height)
            self._show_grid_detection_preview(image, result)
            self.cfg["market_grid"] = self.grid.as_dict()
            self.cfg["market_grid_detection"] = result.to_dict()
            self.save_all()
            self.grid_status()
            self.diag_status.setText(f"● SIATKA 9 × 4 WYKRYTA • pewność {result.confidence:.0%}")
            self.diag_status.setStyleSheet(f"color:{GREEN};font-weight:bold")
            self.log(f"Automatycznie wykryto siatkę 9×4 z pewnością {result.confidence:.0%}.")
            QMessageBox.information(self, "Wykryto siatkę",
                f"Zapisano obszar 9 × 4. Pewność detekcji: {result.confidence:.0%}. Sprawdź prostokąt przed uruchomieniem skanera.")
        except Exception as e:
            self.log("Błąd wykrywania siatki: " + str(e))
            QMessageBox.warning(self, "Wykrywanie siatki", str(e))

    def _show_grid_detection_preview(self, image, result):
        preview = image.copy()
        draw = ImageDraw.Draw(preview)
        for x in result.vertical_boundaries:
            draw.line((x, result.top, x, result.top + result.height), fill=(74, 222, 128), width=3)
        for y in result.horizontal_boundaries:
            draw.line((result.left, y, result.left + result.width, y), fill=(74, 222, 128), width=3)
        preview.thumbnail((1000, 650))
        raw = preview.convert("RGB").tobytes()
        q = QImage(raw, preview.width, preview.height, preview.width*3, QImage.Format_RGB888).copy()
        self.preview.setPixmap(QPixmap.fromImage(q).scaled(self.preview.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.tabs.setCurrentIndex(0)

    def test_purchase_dialog(self):
        if not self.ensure_screen_consent():
            return
        try:
            image, offset = self._capture_game_desktop()
            first = detect_purchase_dialog(image)
            time.sleep(0.25)
            second_image, second_offset = self._capture_game_desktop()
            if offset != second_offset or image.size != second_image.size:
                result = None
            else:
                result = purchase_dialogs_stable(first, detect_purchase_dialog(second_image))
            if result is None:
                QMessageBox.warning(self, "Ekran zakupu nierozpoznany",
                    "Nie potwierdzono dwóch kolejnych, zgodnych odczytów zielonego przycisku „Potwierdź zakup” i czerwonego „Wróć”. Niczego nie kliknięto.")
                self.log("Diagnostyka zakupu: dwa kolejne odczyty nie były stabilne; brak kliknięć.")
                return
            self.log(f"Dialog potwierdzenia rozpoznany ({result.confidence:.0%}); zielony {result.confirm.center}, czerwony {result.back.center}. Test tylko odczytał ekran.")
            QMessageBox.information(self, "Dialog rozpoznany",
                f"Potwierdź: {result.confirm.center}\nWróć: {result.back.center}\nPewność: {result.confidence:.0%}\n\nTo jest wyłącznie test rozpoznawania — nie wykonano zakupu.")
        except Exception as e:
            QMessageBox.warning(self, "Diagnostyka zakupu", str(e))

    def test_inventory_item(self):
        selected = self.rules_table.currentRow()
        if 0 <= selected < len(self.rules):
            expected = self.rules[selected].get("item", "").strip()
        else:
            expected = next((r.get("item", "").strip() for r in self.rules
                             if r.get("enabled", True) and r.get("item")), "")
        if not expected:
            QMessageBox.warning(self, "Brak nazwy itemu",
                "Dodaj filtr przedmiotu lub zaznacz jego wiersz w zakładce Filtry.")
            return
        if not self.ensure_screen_consent():
            return
        try:
            image, offset = self._capture_game_desktop()
            time.sleep(0.25)
            second_image, second_offset = self._capture_game_desktop()
            if offset != second_offset:
                QMessageBox.warning(self, "Weryfikacja ekwipunku", 
                    "Pozycja przechwytywanego pulpitu zmieniła się między odczytami. Wynik odrzucono.")
                return
            result = analyse_inventory_stable(image, second_image, expected)
            if result.item_found:
                self.log(f"Weryfikacja ekwipunku: dwukrotnie wykryto {expected}.")
                QMessageBox.information(self, "Item wykryty",
                    f"Ekwipunek i dokładna nazwa zostały potwierdzone w dwóch kolejnych zrzutach: {expected}.")
            else:
                self.log("Weryfikacja ekwipunku niepotwierdzona: " + result.reason)
                QMessageBox.warning(self, "Nie potwierdzono itemu",
                    result.reason + "\n\nNie traktuję tego jako potwierdzenia zakupu.")
        except Exception as e:
            QMessageBox.warning(self, "Weryfikacja ekwipunku", str(e))

    def _refresh_npc_point_status(self):
        try:
            point = NPCInteractionPoint.from_dict(self.cfg.get("npc_interaction_point"))
            self.npc_point_status.setText(f"Punkt NPC zapisany • {point.x}, {point.y} • {point.screen_width}×{point.screen_height}")
            self.npc_point_status.setStyleSheet(f"color:{GREEN};font-weight:700")
        except Exception:
            self.npc_point_status.setText("Punkt NPC: nieustawiony")
            self.npc_point_status.setStyleSheet(f"color:{YELLOW};font-weight:700")

    def choose_npc_point(self):
        if not self.ensure_screen_consent():
            return
        answer = QMessageBox.question(
            self, "Przygotuj widok NPC",
            "Przełącz się do Roblox, zamknij rynek i ekwipunek, a następnie ustaw kamerę tak, aby NPC otwierający rynek był wyraźnie widoczny. Po kliknięciu TAK aplikacja na chwilę ukryje swoje okna i zrobi zrzut do kalibracji.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return
        try:
            image, origin = self._capture_game_desktop()
            dialog = NpcPointPicker(image, self)
            if dialog.exec() != QDialog.Accepted or dialog.selected_point is None:
                return
            x, y = dialog.selected_point
            point = NPCInteractionPoint(x, y, image.width, image.height, origin[0], origin[1])
            self.cfg["npc_interaction_point"] = point.as_dict()
            self.save_all()
            self._refresh_npc_point_status()
            self.log(f"Zapisano punkt interakcji NPC: {x}, {y} ({image.width}×{image.height}).")
            QMessageBox.information(self, "Punkt NPC zapisany",
                "Punkt został zapisany. Przy powrocie aplikacja sprawdzi rozdzielczość i monitor, kliknie go maksymalnie raz i zweryfikuje rynek w dwóch klatkach.")
        except Exception as error:
            QMessageBox.warning(self, "Kalibracja NPC", str(error))

    def clear_npc_point(self):
        self.cfg.pop("npc_interaction_point", None)
        self.auto_npc_return.blockSignals(True)
        self.auto_npc_return.setChecked(False)
        self.auto_npc_return.blockSignals(False)
        self.cfg["auto_npc_return_enabled"] = False
        self.save_all()
        self._refresh_npc_point_status()
        self.log("Usunięto kalibrację punktu NPC.")

    def export_diagnostic_report(self):
        if not self.ensure_screen_consent():
            return
        try:
            image, offset = capture_desktop()
            report = analyse_market_screen(image)
            stamp = time.strftime("%Y%m%d-%H%M%S")
            folder = DATA / "diagnostics"
            folder.mkdir(parents=True, exist_ok=True)
            image_path = folder / f"market-{stamp}.png"
            json_path = folder / f"market-{stamp}.json"
            image.save(image_path)
            payload = report.to_dict()
            payload["capture_origin"] = {"left": offset[0], "top": offset[1]}
            payload["image_file"] = image_path.name
            json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            QMessageBox.information(self, "Raport zapisany",
                "Zapisano lokalny raport diagnostyczny:\n" + str(folder) +
                "\n\nRaport zawiera zrzut całego ekranu i pozycje OCR. Przed udostępnieniem sprawdź, czy nie widać prywatnych danych.")
            self.log("Zapisano raport diagnostyczny rynku w " + str(folder))
        except Exception as e:
            QMessageBox.warning(self, "Raport diagnostyczny", str(e))

    def pick_grid(self):
        self.hide(); QMessageBox.information(None,"Zaznacz rynek","Otwórz rynek w Robloxie. Po zamknięciu komunikatu przeciągnij prostokąt po całej siatce ofert — bez dolnych przycisków. Esc anuluje.")
        self.picker=Picker(self.grid_picked)
    def grid_picked(self,r):
        if r:self.grid=r; self.cfg["market_grid"]=r.as_dict(); self.save_all(); self.log("Zapisano siatkę rynku.")
        self.showNormal(); self.raise_(); self.activateWindow(); self.grid_status()
    def preview_screen(self):
        if not self.ensure_screen_consent():
            return
        try:
            im,_=self._capture_game_desktop(); im.thumbnail((1000,650)); raw=im.convert("RGB").tobytes(); q=QImage(raw,im.width,im.height,im.width*3,QImage.Format_RGB888).copy(); self.preview.setPixmap(QPixmap.fromImage(q).scaled(self.preview.size(),Qt.KeepAspectRatio,Qt.SmoothTransformation))
            txt=ocr_image(im); found=any(x in txt.casefold() for x in ["market","rynek","najnowsze","najtańsze","najdroższe","sort"]); self.log("Podgląd przechwycony. "+("OCR widzi tekst rynku." if found else "Nie potwierdzono tekstu rynku w OCR."))
        except Exception as e:QMessageBox.warning(self,"Podgląd",str(e))
    def save_all(self):
        self.cfg.update({"roblox_nick":self.nick.text(),"balance":self.balance.text(),"pnl":self.pnl.text(),"tesseract_path":self.tesspath.text(),"sound":self.sound.isChecked(),"refresh_delay":self.refresh_delay.value(),"transition_delay":self.transition_delay.value(),"tooltip_delay":self.delay.value(),"auto_refresh_after_scan":self.auto_refresh_scan.isChecked(),"auto_buy_enabled":self.auto_buy.isChecked(),"auto_npc_return_enabled":self.auto_npc_return.isChecked(),"confirm_delay_tenths":self.confirm_slider.value(),"rules":self.rules})
        if self.grid:self.cfg["market_grid"]=self.grid.as_dict()
        write(CFG,self.cfg)
        if hasattr(self,"overlay"):self.overlay.refresh()
        if hasattr(self,"npc_point_status"):self._refresh_npc_point_status()
    def _navigation_pair(self):
        # Hide both app windows so their purple/red UI cannot be mistaken for game controls.
        was_main_visible=self.isVisible()
        was_overlay_visible=self.overlay.isVisible()
        if was_main_visible:
            self.hide()
        if was_overlay_visible:
            self.overlay.hide()
        QApplication.processEvents()
        time.sleep(0.18)
        try:
            image,offset=capture_desktop()
            market_report = analyse_market_screen(image)
            if not market_report.market_detected:
                self.log("Nawigacja zablokowana: ekran nie został potwierdzony jako rynek.")
                return None, offset
            pair=detect_market_navigation(image, market_confirmed=True)
            if pair is not None and pair.confidence < 0.85:
                pair=None
            return pair,offset
        finally:
            if was_main_visible:
                self.showNormal()
                self.raise_()
                self.activateWindow()
            if was_overlay_visible:
                self.overlay.refresh()
                self.overlay.show()
    def test_navigation_detection(self):
        if not self.ensure_screen_consent(): return
        try:
            pair,_=self._navigation_pair()
            if pair is None:
                self.refresh_status.setText("● NIEJEDNOZNACZNE — nie znaleziono jednej pary."); self.refresh_status.setStyleSheet(f"color:{RED};font-weight:bold")
                QMessageBox.warning(self,"Wykrywanie","Nie wykryto jednej czerwonej i zielonej kontrolki. Nic nie kliknięto."); return
            self.refresh_status.setText(f"● PARA WYKRYTA • pewność {pair.confidence:.0%} • czerwony {pair.previous} • zielony {pair.next}")
            self.refresh_status.setStyleSheet(f"color:{GREEN};font-weight:bold"); self.log("Wykryto kandydatów przycisków; test nie kliknął.")
        except Exception as e: QMessageBox.warning(self,"Wykrywanie",str(e))
    def start_page_refresh(self):
        if self.refresh_running or not self.ensure_screen_consent(): return
        try:
            pair,_=self._navigation_pair()
            if pair is None: QMessageBox.warning(self,"Brak przycisków","Nie wykryto jednoznacznej pary. Żadne kliknięcie nie zostanie wykonane."); return
            if not self.grid:
                QMessageBox.warning(self,"Brak siatki","Odświeżanie wymaga ustawionej siatki 9×4, aby sprawdzić, czy strona faktycznie się zmieniła.")
                return
            baseline=self._read_market_page_signature()
            if baseline is None:
                QMessageBox.warning(self,"Nie można zweryfikować strony","OCR nie odczytał wystarczającej liczby kart strony bazowej. Niczego nie kliknięto.")
                return
            answer=QMessageBox.question(self,"Potwierdź odświeżanie",f"Wykryto zielony przycisk {pair.next} i czerwony {pair.previous}. Upewnij się, że Roblox z otwartym rynkiem jest pod spodem. Program będzie klikał zielony, a następnie czerwony. Nie będzie kupował ofert. Kontynuować?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
            if answer!=QMessageBox.Yes: return
            self.refresh_signature_before=baseline
            self.refresh_running=True; self.refresh_start_btn.setEnabled(False); self.refresh_stop_btn.setEnabled(True)
            self.refresh_status.setText("● ODŚWIEŻANIE AKTYWNE"); self.refresh_status.setStyleSheet(f"color:{GREEN};font-weight:bold")
            self.log("Uruchomiono odświeżanie stron."); self.overlay.refresh(); self.overlay.show(); self.hide(); self.refresh_page_step()
        except Exception as e: QMessageBox.warning(self,"Odświeżanie",str(e))
    def refresh_page_step(self):
        if not self.refresh_running: return
        try:
            pair,offset=self._navigation_pair()
            if pair is None: self.stop_page_refresh("Przerwano: przyciski nie są już jednoznacznie widoczne."); return
            pyautogui.click(pair.next[0]+offset[0],pair.next[1]+offset[1])
            self.refresh_status.setText("Kliknięto zielony przycisk — oczekiwanie na zmianę strony."); QTimer.singleShot(int(self.transition_delay.value()*1000),self.refresh_previous_step)
        except Exception as e: self.stop_page_refresh("Błąd: "+str(e))
    def refresh_previous_step(self):
        if not self.refresh_running: return
        try:
            pair,offset=self._navigation_pair()
            if pair is None: self.stop_page_refresh("Przerwano: para nie została potwierdzona ponownie."); return
            current=self._read_market_page_signature()
            if current is None or not page_change_observed(self.refresh_signature_before,current):
                self.stop_page_refresh("Przerwano: OCR nie potwierdził zmiany strony; czerwony przycisk nie został kliknięty.")
                return
            pyautogui.click(pair.previous[0]+offset[0],pair.previous[1]+offset[1])
            self.refresh_status.setText("Kliknięto czerwony przycisk — sprawdzam powrót do strony bazowej.")
            QTimer.singleShot(int(self.transition_delay.value()*1000),self.refresh_resume_step)
        except Exception as e: self.stop_page_refresh("Błąd: "+str(e))
    def refresh_resume_step(self):
        if not self.refresh_running:return
        returned=self._read_market_page_signature()
        if returned is None or not page_return_observed(self.refresh_signature_before,returned):
            self.stop_page_refresh("Przerwano: OCR nie potwierdził powrotu do strony bazowej.")
            return
        self.refresh_signature_before=returned
        self.refresh_status.setText("Powrót do strony bazowej potwierdzony — następny cykl za chwilę.")
        self.refresh_timer.start(int(self.refresh_delay.value()*1000))

    def stop_page_refresh(self,reason="Odświeżanie zatrzymane."):
        self.refresh_running=False; self.refresh_signature_before=None; self.refresh_timer.stop(); self.refresh_start_btn.setEnabled(True); self.refresh_stop_btn.setEnabled(False)
        self.overlay.hide(); self.showNormal(); self.raise_(); self.activateWindow()
        self.refresh_status.setText(reason); self.refresh_status.setStyleSheet(f"color:{YELLOW};font-weight:bold"); self.log(reason)
    def stop_all(self):
        if self.refresh_running: self.stop_page_refresh()
        if self.running: self.stop_scan()

    def start_scan(self, auto_buy_preapproved=False):
        if not getattr(self, "market_ready", False):
            QMessageBox.warning(self, "Wymagana diagnostyka", "Najpierw uruchom pełną diagnostykę rynku w zakładce Skaner rynku. Item Registry i START zostaną odblokowane dopiero po potwierdzeniu siatki i co najmniej trzech tooltipów.")
            self.tabs.setCurrentIndex(1)
            return
        if not self.ensure_screen_consent():
            return

        # START should not force the user to draw a region manually. Try the
        # conservative full-screen 9x4 detector first; manual calibration stays
        # available only as an explicit fallback when the detector cannot decide.
        if not self.grid:
            self.detect_grid_automatically()
            if not self.grid:
                self.tabs.setCurrentIndex(1)
                return

        # Re-check the live desktop on every start. A previously saved rectangle
        # must never cause the scanner to read an inventory/chest or an unrelated
        # window after the user changes screens or monitor layout.
        try:
            image, offset = self._capture_game_desktop()
            report = analyse_market_screen(image)
            if not profile_matches_screen(self.cfg.get("market_profile"), image.width, image.height):
                self.cfg.pop("market_profile", None)
                self.save_all()
                self.set_market_ready(False, "● ZMIENIŁA SIĘ ROZDZIELCZOŚĆ — wykonaj diagnostykę ponownie.")
                QMessageBox.warning(self, "Wymagana ponowna diagnostyka", "Rozdzielczość ekranu różni się od tej, na której zbudowano profil rynku. START został zablokowany.")
                return
            if not report.market_detected:
                QMessageBox.warning(
                    self, "Nie potwierdzono rynku",
                    "Aktualny ekran nie został rozpoznany jako rynek LIFESTEALPVP. "
                    "Otwórz rynek u NPC i spróbuj ponownie. Skanowanie nie zostało uruchomione."
                )
                self.log("START zablokowany: bieżący ekran nie został potwierdzony jako rynek.")
                return
            local_grid = grid_bounds_in_capture(
                (self.grid.left, self.grid.top, self.grid.width, self.grid.height),
                image.size, offset
            )
            if local_grid is None:
                QMessageBox.warning(
                    self, "Nieaktualna siatka",
                    "Zapisany obszar rynku nie mieści się w aktualnym przechwyceniu pulpitu. "
                    "Uruchom automatyczne wykrywanie siatki 9 × 4 ponownie."
                )
                self.grid = None
                self.grid_status()
                self.tabs.setCurrentIndex(1)
                return
        except Exception as e:
            QMessageBox.warning(self, "Nie udało się sprawdzić ekranu", str(e))
            self.log("START zablokowany podczas kontroli ekranu: " + str(e))
            return

        if not self.rules:QMessageBox.warning(self,"Brak filtrów","Dodaj przynajmniej jeden filtr w zakładce Filtry."); self.tabs.setCurrentIndex(2); return
        if not self.check_ocr():return
        if self.auto_buy.isChecked() and not auto_buy_preapproved:
            answer=QMessageBox.warning(
                self,"POTWIERDŹ AUTO-BUY NA TĘ SESJĘ",
                "Automatyczny zakup jest włączony. W tej sesji program może kupić MAKSYMALNIE JEDNĄ ofertę po przejściu wszystkich kontroli OCR i kliknąć wyłącznie zielone POTWIERDŹ. Po próbie zakupowej skanowanie zatrzyma się. Po kliknięciu potwierdzenia musisz ręcznie otworzyć ekwipunek do weryfikacji. Jeśli nie chcesz kupować, anuluj i wyłącz AUTO-BUY w Settings.",
                QMessageBox.Yes|QMessageBox.No,QMessageBox.No,
            )
            if answer!=QMessageBox.Yes:return
        if self.auto_refresh_scan.isChecked():
            pair,_=self._navigation_pair()
            if pair is None:
                QMessageBox.warning(self,"Brak przycisków","Tryb ciągły wymaga jednoznacznego wykrycia czerwonego i zielonego przycisku. Niczego nie kliknięto."); return
            mode_note = (" AUTO-BUY może wykonać maksymalnie jeden zakup i zatrzyma skanowanie." if self.auto_buy.isChecked() else " Zakupy pozostają wyłączone.")
            answer=QMessageBox.question(self,"Potwierdź tryb ciągły",f"Po każdym skanowaniu siatki program kliknie zielony przycisk {pair.next}, poczeka, ponownie wykryje kontrolki i kliknie czerwony {pair.previous}. Potem rozpocznie kolejny skan.{mode_note} Kontynuować?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
            if answer!=QMessageBox.Yes:return
        # Deduplication is scoped to one explicit START session. Keeping keys from
        # a previous run would silently suppress every previously scanned slot.
        self.seen.clear()
        self.running=True; self.index=0; self.scanned=0; self.scan_cycles=1; self.card_results=None; self.start.setEnabled(False); self.stop.setEnabled(True); self.status.setText("● SKANOWANIE"); self.status.setStyleSheet(f"color:{GREEN};font-weight:bold")
        self.overlay.refresh(); self.overlay.show(); self.hide()
        self.move_to_slot(0)
        self.timer.start(max(500,int(self.delay.value()*1000)))
    def stop_scan(self):
        if not self.running:return
        self.running=False; self.timer.stop(); self.start.setEnabled(True); self.stop.setEnabled(False); self.overlay.hide(); self.showNormal(); self.raise_(); self.activateWindow()
        self.status.setText("● ZATRZYMANO"); self.status.setStyleSheet(f"color:{YELLOW};font-weight:bold"); self.progress.setText(f"Zatrzymano po {self.index} slotach."); self.log("Skanowanie zatrzymane.")
    def move_to_slot(self,i):
        cols=self.cols.value(); rows=self.rows.value()
        x=self.grid.left+int((i%cols+.5)*self.grid.width/cols)
        y=self.grid.top+int((i//cols+.5)*self.grid.height/rows)
        pyautogui.moveTo(x,y,duration=.08)
    def _read_market_page_signature(self):
        if not self.grid:
            return None
        was_main_visible = self.isVisible()
        was_overlay_visible = self.overlay.isVisible()
        if was_main_visible:
            self.hide()
        if was_overlay_visible:
            self.overlay.hide()
        QApplication.processEvents()
        time.sleep(0.15)
        try:
            image, offset = self._capture_game_desktop()
            report = analyse_market_screen(image)
            if not report.market_detected:
                return None
            local = grid_bounds_in_capture(
                (self.grid.left, self.grid.top, self.grid.width, self.grid.height),
                image.size, offset
            )
            if local is None:
                return None
            try:
                cards = read_visible_cards(image, local, self.cols.value(), self.rows.value())
            except Exception:
                return None
            return page_signature(cards)
        finally:
            if was_main_visible:
                self.showNormal()
                self.raise_()
                self.activateWindow()
            if was_overlay_visible:
                self.overlay.refresh()
                self.overlay.show()

    def _scan_refresh_next(self):
        if not self.running:return
        try:
            if self.card_results is None:
                self.progress.setText("Przerwano: brak zapisanego obrazu strony bazowej.")
                self.stop_scan(); return
            self.page_signature_before = page_signature(self.card_results)
            self.page_signature_next = None
            pair,offset=self._navigation_pair()
            if pair is None:
                self.progress.setText("Przerwano: nie potwierdzono pary przycisków.")
                self.log("Tryb ciągły zatrzymany — niejednoznaczne przyciski.")
                self.stop_scan(); return
            pyautogui.click(pair.next[0]+offset[0],pair.next[1]+offset[1])
            self.progress.setText("Kliknięto zielony przycisk — weryfikuję, czy zmieniła się strona.")
            QTimer.singleShot(int(self.transition_delay.value()*1000),self._scan_refresh_previous)
        except Exception as e:
            self.progress.setText("Błąd odświeżania: "+str(e)); self.stop_scan()
    def _scan_refresh_previous(self):
        if not self.running:return
        try:
            pair,offset=self._navigation_pair()
            if pair is None:
                self.progress.setText("Przerwano: przyciski zmieniły się po przejściu strony.")
                self.log("Tryb ciągły zatrzymany — nie potwierdzono przycisków po zmianie strony.")
                self.stop_scan(); return
            current = self._read_market_page_signature()
            if current is None or not page_change_observed(self.page_signature_before, current):
                self.progress.setText("Przerwano: OCR nie potwierdził zmiany zawartości strony.")
                self.log("Tryb ciągły zatrzymany — zielony przycisk nie zmienił jednoznacznie widocznych ofert; czerwony nie został kliknięty.")
                self.stop_scan(); return
            self.page_signature_next = current
            pyautogui.click(pair.previous[0]+offset[0],pair.previous[1]+offset[1])
            self.progress.setText("Kliknięto czerwony przycisk — weryfikuję powrót do strony bazowej.")
            QTimer.singleShot(int(self.transition_delay.value()*1000),self._scan_refresh_resume)
        except Exception as e:
            self.progress.setText("Błąd powrotu: "+str(e)); self.stop_scan()
    def _scan_refresh_resume(self):
        if not self.running:return
        returned = self._read_market_page_signature()
        if returned is None or not page_return_observed(self.page_signature_before, returned):
            self.progress.setText("Przerwano: nie potwierdzono powrotu do strony bazowej.")
            self.log("Tryb ciągły zatrzymany — OCR nie potwierdził powrotu do poprzedniej strony; nie rozpoczynam kolejnego skanu.")
            self.stop_scan(); return
        # Only resume after both forward and backward page transitions have
        # been observed in the actual visible listing content.
        self.card_results=None
        self.page_signature_before=None
        self.page_signature_next=None
        self.scan_cycles+=1; self.index=0
        self.progress.setText(f"Cykl {self.scan_cycles}: powrót potwierdzony, ponowny odczyt siatki ofert.")
        self.move_to_slot(0)
        self.timer.start(max(500,int(self.delay.value()*1000)))
    def _prepare_card_scan(self):
        image, offset = self._capture_game_desktop()
        report = analyse_market_screen(image)
        if not report.market_detected:
            raise RuntimeError("Aktualny ekran nie został potwierdzony jako rynek; skanowanie przerwano.")
        local = grid_bounds_in_capture(
            (self.grid.left, self.grid.top, self.grid.width, self.grid.height),
            image.size, offset
        )
        if local is None:
            raise RuntimeError("Zapisana siatka nie mieści się w aktualnym przechwyceniu pulpitu.")
        self.card_results = read_visible_cards(image, local, self.cols.value(), self.rows.value())
        self.card_origin = offset
        readable = sum(1 for card in self.card_results if card.item and card.price is not None)
        self.log(f"OCR widocznych kart: {readable}/{len(self.card_results)} ofert ma rozpoznaną nazwę i cenę. Bez ruchu kursora.")
    def _basic_candidate_rules(self, item, price, name_color="unknown"):
        return [rule for rule in self.rules
                if basic_matches_rule(item, price, name_color, rule)]

    def scan_step(self):
        if not self.running:return
        cols=self.cols.value(); total=cols*self.rows.value(); i=self.index
        if i>=total:
            self.timer.stop()
            if self.auto_refresh_scan.isChecked():
                self.progress.setText(f"Cykl {self.scan_cycles}: OCR {total} kart zakończony. Odświeżam rynek…")
                self.log(f"Cykl {self.scan_cycles}: zakończono odczyt widocznych kart; rozpoczynam odświeżenie.")
                self._scan_refresh_next()
                return
            self.running=False; self.start.setEnabled(True); self.stop.setEnabled(False); self.overlay.hide(); self.showNormal(); self.raise_(); self.activateWindow()
            self.status.setText("● ZAKOŃCZONO"); self.status.setStyleSheet(f"color:{GREEN};font-weight:bold"); self.progress.setText(f"Zakończono: {self.scanned}/{total} kart."); self.log("Skanowanie strony zakończone."); return
        try:
            if self.card_results is None:
                self.progress.setText("Analizuję 36 widocznych kart OCR…")
                self._prepare_card_scan()
            card=self.card_results[i]
            self.scanned+=1
            self.progress.setText(f"Karta {i+1}/{total} • {card.item or 'brak nazwy'} • {card.price if card.price is not None else 'brak ceny'}")
            if card.item and card.price is not None:
                candidates=self._basic_candidate_rules(card.item, card.price, card.title_color)
                needs_details=any(r.get("enchant_mode","required" if r.get("enchants") else "any") != "any" or r.get("enchants") or r.get("min_repairs") is not None or r.get("max_repairs") is not None for r in candidates)
                # Record every readable card for market-price history, not only
                # cards that already pass a user's buying filter. Detailed filters
                # still require a matching tooltip; a card-only record cannot satisfy
                # enchantment or repair requirements.
                listing=Listing(item=card.item, price=card.price, raw_text=card.raw_text, name_color=card.title_color)
                if candidates and needs_details:
                    x=self.grid.left+int((i%cols+.5)*self.grid.width/cols)
                    y=self.grid.top+int((i//cols+.5)*self.grid.height/self.rows.value())
                    pyautogui.moveTo(x,y,duration=.08)
                    time.sleep(max(.15,min(.8,self.delay.value()/2)))
                    tooltip=parse_tooltip(ocr_image(capture_tooltip_near(x,y)))
                    if tooltip_matches_card(card.item, card.price, tooltip.item, tooltip.price):
                        tooltip.name_color=card.title_color
                        listing=tooltip
                    else:
                        self.log(f"Karta {i+1}: tooltip nie pasuje do nazwy/ceny karty albo jest nieczytelny — zapisano tylko nazwę i cenę karty; filtry szczegółowe nie przejdą.")
                self.process_listing(listing, observation_key=(page_signature(self.card_results), i))
                if self.auto_buy.isChecked() and candidates:
                    if self._attempt_auto_purchase(card, candidates, i):
                        return
            elif i==0 or (i+1)%9==0:
                self.log(f"Karta {i+1}: OCR nie odczytał jednocześnie nazwy i ceny; bez hovera pominięto.")
        except Exception as e:
            self.log(f"Błąd OCR karty {i+1}: {e}")
            if self.card_results is None:
                self.stop_scan()
                QMessageBox.warning(self,"Błąd OCR kart","Nie udało się przygotować odczytu kart. Skanowanie zatrzymano bez klikania w grze. "+str(e))
                return
        self.index+=1; self.overlay.refresh()
        if self.index<total:self.timer.start(100)
        else:self.scan_step()
    def _read_purchase_tooltip(self, x, y, card):
        """Return parsed tooltip evidence and real Tesseract confidence."""
        try:
            image = capture_tooltip_near(x, y)
            text = ocr_image(image)
            data = pytesseract.image_to_data(
                image, lang="eng+pol", config="--psm 6",
                output_type=pytesseract.Output.DICT,
            )
            scores = [float(value) for value in data.get("conf", []) if float(value) >= 0]
            confidence = (sum(scores) / len(scores) / 100.0) if scores else 0.0
            listing = parse_tooltip(text)
            listing.name_color = card.title_color
            return listing, confidence
        except Exception as error:
            self.log("Nie udało się odczytać tooltipa przed zakupem: " + str(error))
            return None, 0.0

    def _attempt_auto_purchase(self, card, candidate_rules, slot_index):
        """Execute at most one explicitly enabled purchase through visible UI only."""
        if not self.auto_buy.isChecked() or not candidate_rules:
            return False
        cols = self.cols.value()
        x = self.grid.left + int((slot_index % cols + .5) * self.grid.width / cols)
        y = self.grid.top + int((slot_index // cols + .5) * self.grid.height / self.rows.value())
        self.progress.setText("AUTO-BUY: weryfikuję tooltip i sprzedawcę…")
        pyautogui.moveTo(x, y, duration=.12)
        time.sleep(max(.6, float(self.delay.value())))
        listing, confidence = self._read_purchase_tooltip(x, y, card)
        if listing is None:
            self.log(f"AUTO-BUY zablokowany dla {card.item}: tooltip nie został odczytany.")
            return False
        if confidence < .85 or not listing.tooltip_verified or not listing.seller.strip():
            self.log(f"AUTO-BUY zablokowany dla {card.item}: tooltip/OCR ({confidence:.0%}) lub sprzedawca nie został potwierdzony.")
            return False
        if not tooltip_matches_card(card.item, card.price, listing.item, listing.price):
            self.log(f"AUTO-BUY zablokowany dla {card.item}: nazwa/cena tooltipa nie zgadza się z kartą.")
            return False
        matching_rule = next((rule for rule in candidate_rules if matches_rule(listing, rule)), None)
        if matching_rule is None:
            self.log(f"AUTO-BUY zablokowany dla {card.item}: tooltip nie spełnia pełnych filtrów.")
            return False

        # Independent second tooltip read catches transient hover changes or
        # a listing that moved while OCR was running.
        time.sleep(0.18)
        fresh_listing, fresh_confidence = self._read_purchase_tooltip(x, y, card)
        if (
            fresh_listing is None or fresh_confidence < .85
            or not fresh_listing.tooltip_verified or not fresh_listing.seller.strip()
            or not tooltip_matches_card(card.item, card.price, fresh_listing.item, fresh_listing.price)
            or fresh_listing.item.casefold() != listing.item.casefold()
            or fresh_listing.seller.strip().casefold() != listing.seller.strip().casefold()
            or fresh_listing.price is None or listing.price is None
            or abs(fresh_listing.price - listing.price) > max(1.0, listing.price * .01)
        ):
            self.log(f"AUTO-BUY zablokowany dla {card.item}: drugi odczyt tooltipa nie potwierdził identycznej oferty i sprzedawcy.")
            return False
        listing = fresh_listing
        matching_rule = next((rule for rule in candidate_rules if matches_rule(listing, rule)), None)
        if matching_rule is None:
            self.log(f"AUTO-BUY zablokowany dla {card.item}: drugi tooltip nie spełnia pełnych filtrów.")
            return False

        # Revalidate that the same desktop origin still shows the market just
        # before opening the listing. Never click a stale grid coordinate.
        current_image, current_origin = self._capture_game_desktop()
        current_grid = grid_bounds_in_capture(
            (self.grid.left, self.grid.top, self.grid.width, self.grid.height),
            current_image.size, current_origin,
        )
        if (
            current_origin != self.card_origin
            or not profile_matches_screen(self.cfg.get("market_profile"), current_image.width, current_image.height)
            or not analyse_market_screen(current_image).market_detected
            or current_grid is None
        ):
            self.log("AUTO-BUY zablokowany: ekran rynku lub pozycja pulpitu zmieniły się przed kliknięciem oferty.")
            self.stop_scan()
            QMessageBox.warning(self, "Zakup zablokowany",
                "Ekran rynku zmienił się przed kliknięciem oferty. Nie kliknięto przedmiotu ani przycisku zakupu.")
            return True

        # The market can change while tooltip OCR is running (another player
        # may buy the listing, or the page may be sorted/refreshed). Re-read
        # the exact slot from the fresh full-screen capture and require the
        # same item, price and known title color before clicking it.
        try:
            fresh_cards = read_visible_cards(
                current_image, current_grid, self.cols.value(), self.rows.value()
            )
            if (
                slot_index < 0 or slot_index >= len(fresh_cards)
                or not card_identity_matches(card, fresh_cards[slot_index])
            ):
                raise RuntimeError(
                    "Oferta w wybranym slocie zmieniła się lub OCR nie potwierdził identycznej nazwy, ceny i koloru. "
                    "Możliwa zmiana strony albo wykupienie oferty."
                )
        except Exception as error:
            self.log("AUTO-BUY zablokowany: świeża karta nie potwierdziła tej samej oferty: " + str(error))
            self.stop_scan()
            QMessageBox.warning(self, "Zakup zablokowany",
                str(error) + "\n\nNie kliknięto oferty ani przycisku potwierdzenia.")
            return True

        # The card click is permitted only after two matching tooltip reads
        # and a fresh full-screen market check.
        self.log(f"AUTO-BUY: dwukrotnie zweryfikowano {listing.item} • {listing.price:g} • sprzedawca {listing.seller}. Otwieram potwierdzenie.")
        self.overlay.hide()
        QApplication.processEvents()
        pyautogui.click(x, y)
        time.sleep(max(.35, float(self.transition_delay.value())))
        first_image, first_offset = self._capture_game_desktop()
        first_dialog = detect_purchase_dialog(first_image)
        time.sleep(.25)
        second_image, second_offset = self._capture_game_desktop()
        second_dialog = detect_purchase_dialog(second_image) if (
            first_offset == second_offset and first_image.size == second_image.size
        ) else None
        authorization = authorize_purchase(
            listing, matching_rule, first_dialog, second_dialog,
            auto_buy_enabled=self.auto_buy.isChecked(),
            expected_item=card.item, expected_price=card.price,
        )
        if not authorization.allowed:
            self.log("AUTO-BUY FAIL-CLOSED: " + authorization.reason)
            self.stop_scan()
            QMessageBox.warning(self, "Zakup zablokowany",
                authorization.reason + "\n\nNie kliknięto przycisku potwierdzenia. Skanowanie zatrzymano.")
            return True

        # Re-read after Confirm Delay. The dialog must still be visible and
        # geometrically stable immediately before the only purchase click.
        time.sleep(self.confirm_slider.value() / 10.0)
        final_image, final_offset = self._capture_game_desktop()
        final_dialog = detect_purchase_dialog(final_image) if (
            final_offset == second_offset and final_image.size == second_image.size
        ) else None
        final_authorization = authorize_purchase(
            listing, matching_rule, second_dialog, final_dialog,
            auto_buy_enabled=self.auto_buy.isChecked(),
            expected_item=card.item, expected_price=card.price,
        )
        if not final_authorization.allowed:
            self.log("AUTO-BUY anulowany przy ostatniej kontroli: " + final_authorization.reason)
            self.stop_scan()
            QMessageBox.warning(self, "Zakup anulowany",
                final_authorization.reason + "\n\nEkran potwierdzenia zmienił się przed kliknięciem. Nie wykonano zakupu.")
            return True

        # One transaction per START session: never chain purchases without a
        # fresh user review. Use the freshly detected green control coordinates.
        pyautogui.click(
            final_dialog.confirm.center[0] + final_offset[0],
            final_dialog.confirm.center[1] + final_offset[1],
        )
        self.log(f"Kliknięto zielone POTWIERDŹ dla {authorization.item} za {authorization.price:g}; czekam na ręczne otwarcie ekwipunku do weryfikacji.")
        self.stop_scan()
        answer = QMessageBox.question(
            self, "Sprawdź zakup w ekwipunku",
            f"Potwierdzenie zostało kliknięte dla {authorization.item}. Przełącz się Alt+Tab do Roblox, otwórz ekwipunek i najedź kursorem na kupiony przedmiot, aby wyświetlić jego tooltip z nazwą. Zostaw tooltip widoczny, wróć Alt+Tab tutaj i wybierz TAK. Aplikacja wykona dwa odczyty OCR. Nie zakładam żadnego skrótu klawiszowego ani nie uznaję samego kliknięcia za udany zakup.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if answer == QMessageBox.Yes:
            try:
                first_inventory, first_origin = self._capture_game_desktop()
                time.sleep(.25)
                second_inventory, second_origin = self._capture_game_desktop()
                if first_origin != second_origin:
                    raise RuntimeError("Pozycja pulpitu zmieniła się między odczytami.")
                verification = analyse_inventory_stable(
                    first_inventory, second_inventory, authorization.item
                )
                if verification.item_found:
                    purchase = {
                        "item": authorization.item,
                        "price": authorization.price,
                        "seller": authorization.seller,
                        "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "source": "auto_buy_verified",
                    }
                    self.buys.append(purchase)
                    write(BUYS, self.buys)
                    self.refresh_tables()
                    self.overlay.refresh()
                    self.log(f"ZAKUP POTWIERDZONY: {authorization.item} • {authorization.price:g} • {authorization.seller}.")
                    QMessageBox.information(self, "Zakup potwierdzony",
                        f"Przedmiot {authorization.item} został odczytany w dwóch kolejnych klatkach ekwipunku. Dodano go do rejestru zakupów.")
                    if self.auto_npc_return.isChecked():
                        resume = QMessageBox.question(
                            self, "Automatycznie otworzyć rynek ponownie?",
                            "Zamknij ekwipunek w Robloxie i wróć do zwykłego widoku świata. Postać powinna nadal stać przy NPC, a kamera nie może być przesunięta względem kalibracji. Po TAK aplikacja ukryje swoje okna, kliknie zapisany punkt NPC dokładnie raz i sprawdzi rynek w dwóch kolejnych zrzutach. Jeśli rynek nie zostanie rozpoznany, nie ponowi kliknięcia.",
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
                        )
                        if resume == QMessageBox.Yes:
                            QTimer.singleShot(250, self.return_to_market_after_purchase)
                    else:
                        resume = QMessageBox.question(
                            self, "Wrócić do skanowania?",
                            "Jeśli chcesz kontynuować, przełącz się do Roblox, ręcznie otwórz rynek u NPC i wróć tutaj przez Alt+Tab. Po kliknięciu TAK aplikacja ponownie sprawdzi rynek, rozdzielczość, zapisany profil i siatkę przed wznowieniem.",
                            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
                        )
                        if resume == QMessageBox.Yes:
                            QTimer.singleShot(250, lambda: self.start_scan(auto_buy_preapproved=True))
                else:
                    self.log("Zakup niezweryfikowany: " + verification.reason)
                    QMessageBox.warning(self, "Nie potwierdzono zakupu",
                        verification.reason + "\n\nNie dodano wpisu do rejestru zakupów. Sprawdź ekwipunek ręcznie.")
            except Exception as error:
                self.log("Błąd weryfikacji zakupu: " + str(error))
                QMessageBox.warning(self, "Weryfikacja zakupu", str(error) + "\n\nNie dodano wpisu do rejestru zakupów.")
        else:
            self.log("Weryfikacja zakupu odłożona przez użytkownika; wpis nie został dodany do rejestru.")
        return True

    def return_to_market_after_purchase(self):
        """Click the calibrated NPC point once, then require two market-positive captures."""
        try:
            point = NPCInteractionPoint.from_dict(self.cfg.get("npc_interaction_point"))
        except Exception as error:
            QMessageBox.warning(self, "Powrót do NPC zablokowany", str(error) + "\n\nUstaw punkt NPC ponownie w Settings.")
            return False

        was_main_visible = self.isVisible()
        was_overlay_visible = self.overlay.isVisible()
        failure = None
        try:
            self.hide()
            if was_overlay_visible:
                self.overlay.hide()
            QApplication.processEvents()
            time.sleep(0.25)

            world_image, world_origin = capture_desktop()
            if analyse_market_screen(world_image).market_detected:
                first_image, first_origin = world_image, world_origin
                self.log("Rynek jest już otwarty — pomijam kliknięcie NPC.")
            else:
                target = point.global_position(world_image.size, world_origin)
                if target is None:
                    raise RuntimeError(
                        "Rozdzielczość, rozmiar pulpitu lub pozycja monitora różni się od kalibracji NPC. "
                        "Kliknięcie zostało zablokowane — ustaw punkt ponownie."
                    )
                pyautogui.click(target[0], target[1])
                self.log(f"Powrót do NPC: wykonano pojedyncze kliknięcie kalibrowanego punktu {point.x}, {point.y}.")
                time.sleep(max(0.8, float(self.transition_delay.value())))
                first_image, first_origin = capture_desktop()

            first_report = analyse_market_screen(first_image)
            time.sleep(0.30)
            second_image, second_origin = capture_desktop()
            second_report = analyse_market_screen(second_image)
            if not market_return_verified(
                first_report.market_detected, second_report.market_detected,
                first_image.size, second_image.size, first_origin, second_origin,
            ):
                failure = "Nie udało się potwierdzić rynku w dwóch kolejnych zrzutach. Wykonano najwyżej jedno kliknięcie; nie będzie ponowienia."
            else:
                self.log("Powrót do rynku potwierdzony w dwóch stabilnych zrzutach.")
        except Exception as error:
            failure = str(error)
        finally:
            if was_main_visible:
                self.showNormal()
                self.raise_()
                self.activateWindow()
            if was_overlay_visible:
                self.overlay.refresh()
                self.overlay.show()

        if failure:
            self.log("Automatyczny powrót do rynku przerwany: " + failure)
            QMessageBox.warning(self, "Nie potwierdzono powrotu do NPC", failure)
            return False

        QTimer.singleShot(350, lambda: self.start_scan(auto_buy_preapproved=True))
        return True

    def process_listing(self,x,observation_key=None):
        key=listing_seen_key(x,observation_key)
        if key in self.seen:return
        self.seen.add(key); observed_at=time.strftime("%Y-%m-%d %H:%M:%S"); x.observed_at=observed_at; self.history.append({"time":observed_at,"item":x.item,"price":x.price,"seller":x.seller,"enchants":x.enchants,"repairs":x.repairs,"expires":x.expires,"raw_text":x.raw_text,"name_color":x.name_color}); self.history=self.history[-3000:]; write(HIST,self.history)
        good=[r for r in self.rules if r.get("enabled",True) and matches_rule(x,r)]
        if good:self.log(f"OKAZJA: {x.item} • {x.price:g} • {x.seller or 'sprzedawca?'}"); QApplication.beep() if self.sound.isChecked() else None
        self.refresh_tables()
    def _rule_from_form(self,enabled=True):
        return {"item":self.item.text().strip(),"limit":self.limit.value(),"enchants":[x.strip() for x in self.enchants.text().split(",") if x.strip()],"enchant_mode":self.enchant_mode.currentData(),"min_repairs":self.minrep.value() if self.minrep_enabled.isChecked() else None,"max_repairs":self.maxrep.value() if self.maxrep_enabled.isChecked() else None,"exact_name":self.exact_name.isChecked(),"ignore_named":self.ignore_named.isChecked(),"name_color":self.name_color.currentData() or None,"enabled":enabled}
    def _clear_rule_form(self):
        self.item.clear(); self.enchants.clear(); self.limit.setValue(5000); self.exact_name.setChecked(False); self.ignore_named.setChecked(True)
        self.minrep_enabled.setChecked(False); self.maxrep_enabled.setChecked(False); self.minrep.setValue(0); self.maxrep.setValue(0); self.enchant_mode.setCurrentIndex(0); self.name_color.setCurrentIndex(0)
        self.add_rule_btn.setText("＋  DODAJ DO REGISTRY"); self.add_rule_btn.setObjectName("go"); self.add_rule_btn.style().unpolish(self.add_rule_btn); self.add_rule_btn.style().polish(self.add_rule_btn)
        self.editing_rule_index=None
    def cancel_rule_edit(self):
        self._clear_rule_form(); self.rules_table.clearSelection()
    def add_rule(self):
        name=self.item.text().strip()
        if not name:QMessageBox.warning(self,"Item Registry","Wpisz nazwę przedmiotu."); return
        current=self.rules_table.currentRow()
        if self.editing_rule_index is not None and 0<=self.editing_rule_index<len(self.rules):
            enabled=self.rules[self.editing_rule_index].get("enabled",True); self.rules[self.editing_rule_index]=self._rule_from_form(enabled); self.log(f"Zaktualizowano filtr: {name}.")
        else:
            self.rules.append(self._rule_from_form(True)); self.log(f"Dodano do Item Registry: {name}.")
        self._clear_rule_form(); self.save_all(); self.refresh_tables()
    def edit_rule(self):
        index=self.rules_table.currentRow()
        if index<0 or index>=len(self.rules):QMessageBox.information(self,"Item Registry","Najpierw wybierz filtr z listy."); return
        rule=self.rules[index]; self.editing_rule_index=index
        self.item.setText(rule.get("item","")); self.limit.setValue(float(rule.get("limit",5000)))
        self.enchants.setText(", ".join(rule.get("enchants",[]))); self.enchant_mode.setCurrentIndex(max(0,self.enchant_mode.findData(rule.get("enchant_mode","required" if rule.get("enchants") else "any"))))
        self.exact_name.setChecked(bool(rule.get("exact_name",False))); self.ignore_named.setChecked(bool(rule.get("ignore_named",True)))
        self.minrep_enabled.setChecked(rule.get("min_repairs") is not None); self.minrep.setValue(int(rule.get("min_repairs") or 0))
        self.maxrep_enabled.setChecked(rule.get("max_repairs") is not None); self.maxrep.setValue(int(rule.get("max_repairs") or 0))
        self.name_color.setCurrentIndex(max(0,self.name_color.findData(rule.get("name_color") or "")))
        self.add_rule_btn.setText("ZAPISZ ZMIANY"); self.tabs.setCurrentIndex(2)
    def duplicate_rule(self):
        index=self.rules_table.currentRow()
        if index<0 or index>=len(self.rules):QMessageBox.information(self,"Item Registry","Najpierw wybierz filtr z listy."); return
        duplicate=dict(self.rules[index]); duplicate["enchants"]=list(self.rules[index].get("enchants",[]))
        self.rules.append(duplicate); self.save_all(); self.refresh_tables(); self.rules_table.selectRow(len(self.rules)-1); self.log(f"Zduplikowano regułę: {duplicate.get('item','')}.")
    def remove_rule(self):
        r=self.rules_table.currentRow()
        if r>=0:
            self.rules.pop(r)
            if self.editing_rule_index==r:self._clear_rule_form()
            elif self.editing_rule_index is not None and self.editing_rule_index>r:self.editing_rule_index-=1
            self.save_all(); self.refresh_tables()
    def toggle_rule(self):
        r=self.rules_table.currentRow()
        if r>=0:self.rules[r]["enabled"]=not self.rules[r].get("enabled",True); self.save_all(); self.refresh_tables()
    def add_buy(self):
        name=self.buyname.text().strip()
        if not name:
            QMessageBox.warning(self,"Rejestr zakupów","Wpisz nazwę przedmiotu."); return
        self.buys.append({"item":name,"price":self.buyprice.value(),"time":time.strftime("%Y-%m-%d %H:%M")})
        write(BUYS,self.buys); self.buyname.clear(); self.refresh_tables(); self.overlay.refresh(); self.log(f"Dodano ręczny wpis zakupu: {name}.")
    def remove_buy(self):
        row=self.buytable.currentRow()
        if row<0:return
        visible=list(reversed(self.buys[-200:]))
        if row>=len(visible):return
        target=visible[row]
        try:self.buys.remove(target)
        except ValueError:return
        write(BUYS,self.buys); self.refresh_tables(); self.overlay.refresh()
    def clear_buys(self):
        if not self.buys:return
        answer=QMessageBox.question(self,"Wyczyścić rejestr?","Usunąć wszystkie ręczne wpisy zakupów?",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        self.buys=[]; write(BUYS,self.buys); self.refresh_tables(); self.overlay.refresh()
    def filter_history(self,text=None):
        query=(self.history_search.text() if text is None else text).strip().casefold()
        for table in (self.histtable,self.pricetable):
            for row in range(table.rowCount()):
                values=[table.item(row,col).text() for col in range(table.columnCount()) if table.item(row,col)]
                table.setRowHidden(row,not history_query_matches(query,values))
        if hasattr(self,"history_count"):
            visible=sum(1 for row in range(self.histtable.rowCount()) if not self.histtable.isRowHidden(row))
            self.history_count.setText(f"{visible}/{len(self.history)} widocznych obserwacji")
    def filter_rules(self,text=None):
        query=(self.rule_search.text() if text is None else text).strip().casefold()
        for row in range(self.rules_table.rowCount()):
            values=[self.rules_table.item(row,col).text() for col in range(self.rules_table.columnCount()) if self.rules_table.item(row,col)]
            self.rules_table.setRowHidden(row,bool(query) and query not in " ".join(values).casefold())
    def export_history_csv(self):
        if not self.history:
            QMessageBox.information(self,"Eksport historii","Historia jest pusta."); return
        path,_=QFileDialog.getSaveFileName(self,"Eksport historii ofert","KosaAutoMarket-history.csv","CSV (*.csv)")
        if not path:return
        if not path.lower().endswith(".csv"):path += ".csv"
        try:
            exported=write_history_csv(path,self.history)
            self.log(f"Wyeksportowano {exported} obserwacji do CSV.")
            QMessageBox.information(self,"Eksport zakończony",f"Zapisano {exported} rekordów.")
        except Exception as error:QMessageBox.warning(self,"Eksport nieudany",str(error))
    def clear_history(self):
        if not self.history:return
        answer=QMessageBox.question(self,"Wyczyścić historię?","Usunąć wszystkie zapisane obserwacje ofert i dane do analizy cen? Tej operacji nie można cofnąć.",QMessageBox.Yes|QMessageBox.No,QMessageBox.No)
        if answer!=QMessageBox.Yes:return
        self.history=[]; write(HIST,self.history); self.refresh_tables(); self.log("Wyczyszczono historię ofert.")
    def toggle_overlay(self):
        self.save_all()
        if self.overlay.isVisible():self.overlay.hide()
        else:self.overlay.refresh(); self.overlay.show()
    def refresh_tables(self):
        if hasattr(self,"kpi_offers"):
            self.kpi_offers.setText(str(len(self.history)))
            self.kpi_rules.setText(str(sum(1 for rule in self.rules if rule.get("enabled",True))))
            self.kpi_buys.setText(str(len(self.buys)))
            self.kpi_prices.setText(str(len(price_summary([Listing(item=x.get("item",""),price=x.get("price"),enchants=x.get("enchants",[]),repairs=x.get("repairs"),name_color=x.get("name_color","unknown")) for x in self.history]))))
        self.rules_table.setRowCount(0)
        for r in self.rules:
            i=self.rules_table.rowCount(); self.rules_table.insertRow(i); vals=[r.get("item",""),r.get("limit",""),", ".join(r.get("enchants",[])) + " [" + {"any":"DOWOLNE","none":"BRAK","required":"WYMAGANE"}.get(r.get("enchant_mode","required" if r.get("enchants") else "any"),"DOWOLNE") + "]",f"{r.get('min_repairs') if r.get('min_repairs') is not None else '—'}–{r.get('max_repairs') if r.get('max_repairs') is not None else '—'}","DOKŁADNA" if r.get("exact_name") else ("IGNORUJ" if r.get("ignore_named",True) else "DOWOLNA"),r.get("name_color") or "—","AKTYWNY" if r.get("enabled",True) else "PAUZA"]
            for c,x in enumerate(vals):self.rules_table.setItem(i,c,QTableWidgetItem(str(x)))
        if hasattr(self,"rule_search"):self.filter_rules()
        self.histtable.setRowCount(0)
        for r in reversed(self.history[-500:]):
            i=self.histtable.rowCount(); self.histtable.insertRow(i); vals=[r.get("time",""),r.get("item",""),r.get("price",""),r.get("seller",""),", ".join(r.get("enchants",[])),r.get("repairs","—"),r.get("name_color","unknown"),r.get("expires","")]
            for c,x in enumerate(vals):self.histtable.setItem(i,c,QTableWidgetItem(str(x)))
        self.pricetable.setRowCount(0)
        price_items=[Listing(item=r.get("item",""),price=r.get("price"),enchants=r.get("enchants",[]),repairs=r.get("repairs"),name_color=r.get("name_color","unknown"),observed_at=r.get("time","")) for r in self.history]
        for key,summary in sorted(price_summary(price_items).items(),key=lambda item:item[0][0]):
            i=self.pricetable.rowCount(); self.pricetable.insertRow(i)
            item_name,enchants,repairs,color=key
            vals=[item_name,", ".join(enchants),repairs if repairs is not None else "—",color,summary["count"],f'{summary["median"]:g}',f'{summary["minimum"]:g}–{summary["maximum"]:g}',summary["newest_sample"] or "—",summary["oldest_sample"] or "—"]
            for col,value in enumerate(vals):self.pricetable.setItem(i,col,QTableWidgetItem(str(value)))
        if hasattr(self,"history_count"):self.history_count.setText(f"{len(self.history)} zapisanych obserwacji • {self.histtable.rowCount()} widocznych")
        if hasattr(self,"history_search"):self.filter_history()
        self.buytable.setRowCount(0)
        for r in reversed(self.buys[-200:]):
            i=self.buytable.rowCount(); self.buytable.insertRow(i)
            for c,x in enumerate([r.get("item",""),r.get("price",""),r.get("time","")]):self.buytable.setItem(i,c,QTableWidgetItem(str(x)))
    def closeEvent(self,e):
        if self.refresh_running:self.stop_page_refresh("Zatrzymano przy zamykaniu aplikacji.")
        if self.running:self.stop_scan()
        self.save_all(); e.accept()

def main():
    if sys.platform == 'win32':
        try: ctypes.windll.user32.SetProcessDPIAware()
        except Exception: pass
    app=QApplication(sys.argv); w=App(); w.show(); QTimer.singleShot(400, w.startup_onboarding); sys.exit(app.exec())
if __name__=="__main__":main()
