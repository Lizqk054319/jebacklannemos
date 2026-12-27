import json, re, sys, time
from pathlib import Path
import mss, pytesseract
from PIL import Image
from PySide6.QtCore import QTimer, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QLineEdit,QDoubleSpinBox,QTableWidget,QTableWidgetItem,QHeaderView,QTabWidget,QFrame,QPlainTextEdit,QSpinBox,QFileDialog,QMessageBox,QAbstractItemView,QCheckBox

DATA=Path.home()/'AppData'/'Roaming'/'KosaAutoMarket'; DATA.mkdir(parents=True,exist_ok=True)
CFG=DATA/'settings.json'; HIST=DATA/'history.json'
PURPLE='#a855f7'; BG='#0c0b12'; PANEL='#171321'; TEXT='#f3efff'; MUTED='#a49ab5'; GREEN='#55d68b'; RED='#ff637d'
def load(path,default):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except Exception: return default
def prices(text):
    # Only accept explicitly marked currency values. Plain numbers such as page 1/525
    # or stack counts must never be treated as prices.
    out=[]
    pattern=r'\\$\\s*([0-9]+(?:[.,][0-9]{1,2})?)|([0-9]+(?:[.,][0-9]{1,2})?)\\s*\\$'
    for match in re.finditer(pattern,text):
        token=match.group(1) or match.group(2)
        try: out.append(float(token.replace(',','.')))
        except ValueError: pass
    return out
class App(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle('Kosa AutoMarket'); self.resize(1100,730)
        saved=load(CFG,{}); self.rules=saved.get('rules',[]); self.history=load(HIST,[]); self.reader=None; self.running=False; self.scans=0; self.seen=set()
        self.setStyleSheet('QWidget{background:'+BG+';color:'+TEXT+';font-family:Segoe UI} QPushButton{background:#251b33;border:1px solid #49345f;border-radius:8px;padding:9px;color:white} QPushButton:hover{border:1px solid '+PURPLE+'} QLineEdit,QDoubleSpinBox,QSpinBox{background:#100e17;border:1px solid #49345f;border-radius:7px;padding:8px;color:white} QTableWidget{background:#100e17;gridline-color:#30253f} QHeaderView::section{background:#251b33;padding:8px} QTabBar::tab{background:#211a2d;padding:10px 18px} QTabBar::tab:selected{background:#49305f}')
        root=QWidget(); self.setCentralWidget(root); v=QVBoxLayout(root); v.setContentsMargins(22,18,22,18)
        h=QHBoxLayout(); title=QLabel('KOSA AUTOMARKET'); title.setStyleSheet('font-size:25pt;font-weight:800;color:white'); h.addWidget(title); h.addStretch(); self.status=QLabel('● GOTOWY'); self.status.setStyleSheet('color:#f4df59;font-weight:bold'); h.addWidget(self.status); v.addLayout(h)
        self.tabs=QTabWidget(); v.addWidget(self.tabs)
        p=QWidget(); a=QVBoxLayout(p); row=QHBoxLayout(); self.start=QPushButton('START SKANOWANIA'); self.start.clicked.connect(self.toggle); row.addWidget(self.start); b=QPushButton('SKANUJ TERAZ'); b.clicked.connect(self.scan); row.addWidget(b); t=QPushButton('TEST OCR'); t.clicked.connect(self.test); row.addWidget(t); row.addStretch(); a.addLayout(row)
        self.info=QLabel('Skanowanie odczytuje widoczny tekst i ceny z ekranu.'); a.addWidget(self.info)
        self.deals=QTableWidget(0,4); self.deals.setHorizontalHeaderLabels(['PRZEDMIOT','CENA','LIMIT','WYNIK']); self.table_style(self.deals); a.addWidget(self.deals)
        self.log=QPlainTextEdit(); self.log.setReadOnly(True); self.log.setMaximumHeight(120); a.addWidget(self.log); self.tabs.addTab(p,'Dashboard')
        p=QWidget(); a=QVBoxLayout(p); row=QHBoxLayout(); self.name=QLineEdit(); self.name.setPlaceholderText('Nazwa przedmiotu, np. Diamond Helmet'); self.limit=QDoubleSpinBox(); self.limit.setRange(0,999999999); self.limit.setPrefix('$ '); self.limit.setValue(30); add=QPushButton('DODAJ FILTR'); add.clicked.connect(self.add_rule); row.addWidget(self.name,3); row.addWidget(self.limit); row.addWidget(add); a.addLayout(row)
        self.rt=QTableWidget(0,3); self.rt.setHorizontalHeaderLabels(['PRZEDMIOT','LIMIT CENY','AKTYWNY']); self.table_style(self.rt); a.addWidget(self.rt)
        row=QHBoxLayout(); rem=QPushButton('USUŃ'); rem.clicked.connect(self.remove_rule); tog=QPushButton('WŁĄCZ / WYŁĄCZ'); tog.clicked.connect(self.toggle_rule); row.addWidget(rem); row.addWidget(tog); row.addStretch(); a.addLayout(row); self.tabs.addTab(p,'Item Finder')
        p=QWidget(); a=QVBoxLayout(p); self.ht=QTableWidget(0,4); self.ht.setHorizontalHeaderLabels(['CZAS','PRZEDMIOT','CENA','LIMIT']); self.table_style(self.ht); a.addWidget(self.ht); self.tabs.addTab(p,'Historia')
        p=QWidget(); a=QVBoxLayout(p); row=QHBoxLayout(); row.addWidget(QLabel('Interwał skanowania')); self.interval=QSpinBox(); self.interval.setRange(2,60); self.interval.setValue(saved.get('interval',5)); self.interval.setSuffix(' s'); row.addWidget(self.interval); row.addStretch(); a.addLayout(row)
        self.tess=QLineEdit(saved.get('tesseract_path','')); self.tess.setPlaceholderText('Ścieżka do tesseract.exe (opcjonalnie)'); a.addWidget(self.tess); choose=QPushButton('WSKAŻ TESSERACT'); choose.clicked.connect(self.choose_tess); a.addWidget(choose,alignment=Qt.AlignLeft)
        self.sound=QCheckBox('Sygnał dźwiękowy przy okazji'); self.sound.setChecked(True); a.addWidget(self.sound); save=QPushButton('ZAPISZ USTAWIENIA'); save.clicked.connect(self.save); a.addWidget(save,alignment=Qt.AlignLeft); self.ocr=QLabel('OCR: sprawdzanie...'); a.addWidget(self.ocr); a.addStretch(); self.tabs.addTab(p,'Ustawienia')
        self.timer=QTimer(self); self.timer.timeout.connect(self.scan); self.refresh_rules(); self.refresh_history(); self.check_ocr(); self.logline('Aplikacja uruchomiona.')
        foot=QLabel('TRYB TYLKO DO ODCZYTU — bez automatycznego klikania i kupowania.'); foot.setStyleSheet('color:'+MUTED); v.addWidget(foot)
    def table_style(self,t):
        t.setSelectionBehavior(QAbstractItemView.SelectRows); t.setEditTriggers(QAbstractItemView.NoEditTriggers); t.verticalHeader().hide(); t.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    def logline(self,s): self.log.appendPlainText('[{}] {}'.format(time.strftime('%H:%M:%S'),s))
    def refresh_rules(self):
        self.rt.setRowCount(0)
        for r in self.rules:
            n=self.rt.rowCount(); self.rt.insertRow(n)
            for c,x in enumerate([r['item'],'${:.2f}'.format(r['limit']),'TAK' if r.get('enabled',True) else 'NIE']): self.rt.setItem(n,c,QTableWidgetItem(str(x)))
    def refresh_history(self):
        self.ht.setRowCount(0)
        for e in reversed(self.history[-500:]):
            n=self.ht.rowCount(); self.ht.insertRow(n)
            for c,x in enumerate([e['time'],e['item'],'${:.2f}'.format(e['price']),'${:.2f}'.format(e['limit'])]): self.ht.setItem(n,c,QTableWidgetItem(str(x)))
    def add_rule(self):
        name=self.name.text().strip()
        if not name: QMessageBox.warning(self,'Brak nazwy','Wpisz nazwę przedmiotu.'); return
        if any(x['item'].casefold()==name.casefold() for x in self.rules): QMessageBox.information(self,'Istnieje','Ten filtr już istnieje.'); return
        self.rules.append({'item':name,'limit':self.limit.value(),'enabled':True}); self.name.clear(); self.persist(); self.logline('Dodano filtr: '+name)
    def remove_rule(self):
        n=self.rt.currentRow()
        if n>=0: self.rules.pop(n); self.persist()
    def toggle_rule(self):
        n=self.rt.currentRow()
        if n>=0: self.rules[n]['enabled']=not self.rules[n].get('enabled',True); self.persist()
    def persist(self):
        CFG.write_text(json.dumps({'rules':self.rules,'interval':self.interval.value(),'tesseract_path':self.tess.text()},indent=2,ensure_ascii=False),encoding='utf-8'); self.refresh_rules()
    def choose_tess(self):
        path,_=QFileDialog.getOpenFileName(self,'Wybierz tesseract.exe','','Program (*.exe)')
        if path: self.tess.setText(path); pytesseract.pytesseract.tesseract_cmd=path; self.check_ocr()
    def check_ocr(self):
        try: self.ocr.setText('OCR: Tesseract '+str(pytesseract.get_tesseract_version())); self.ocr.setStyleSheet('color:'+GREEN)
        except Exception: self.ocr.setText('OCR: nie znaleziono Tesseract. Zainstaluj go i wskaż ścieżkę.'); self.ocr.setStyleSheet('color:'+RED)
    def save(self):
        if self.tess.text().strip(): pytesseract.pytesseract.tesseract_cmd=self.tess.text().strip()
        self.persist(); self.timer.setInterval(self.interval.value()*1000); self.logline('Ustawienia zapisane.')
    def toggle(self):
        if self.running: self.timer.stop(); self.running=False; self.start.setText('START SKANOWANIA'); self.status.setText('● WSTRZYMANO'); return
        try:
            if self.tess.text().strip(): pytesseract.pytesseract.tesseract_cmd=self.tess.text().strip()
            self.reader=mss.mss(); self.running=True; self.timer.start(self.interval.value()*1000); self.start.setText('STOP'); self.status.setText('● SKANUJE'); self.status.setStyleSheet('color:'+GREEN); self.scan()
        except Exception as e: QMessageBox.critical(self,'Błąd',str(e))
    def scan(self):
        try:
            if self.reader is None: self.reader=mss.mss()
            mon=self.reader.monitors[1]; shot=self.reader.grab(mon); im=Image.frombytes('RGB',shot.size,shot.rgb); im=im.resize((im.width*2,im.height*2))
            text=pytesseract.image_to_string(im,lang='eng+pol',config='--psm 6'); self.scans+=1; self.info.setText('Odczyt {} • {} znaków • {}'.format(self.scans,len(text),time.strftime('%H:%M:%S')))
            norm=re.sub(r'\s+',' ',text).casefold()
            for r in self.rules:
                if r.get('enabled',True) and r['item'].casefold() in norm:
                    for price in prices(text):
                        key=(r['item'].casefold(),price,text[-80:])
                        if price<=r['limit'] and key not in self.seen: self.seen.add(key); self.add_deal(r['item'],price,r['limit'])
        except Exception as e: self.logline('Błąd skanowania: '+str(e))
    def add_deal(self,item,price,limit):
        e={'time':time.strftime('%Y-%m-%d %H:%M:%S'),'item':item,'price':price,'limit':limit}; self.history.append(e); self.history=self.history[-1000:]; HIST.write_text(json.dumps(self.history,indent=2,ensure_ascii=False),encoding='utf-8')
        n=self.deals.rowCount(); self.deals.insertRow(n)
        for c,x in enumerate([item,'${:.2f}'.format(price),'${:.2f}'.format(limit),'PONIŻEJ LIMITU']):
            cell=QTableWidgetItem(x)
            if c==3: cell.setForeground(QColor(GREEN))
            self.deals.setItem(n,c,cell)
        self.refresh_history(); self.logline('OKAZJA: {} — ${:.2f}'.format(item,price))
        if self.sound.isChecked(): QApplication.beep()
    def test(self):
        try:
            if self.reader is None: self.reader=mss.mss()
            mon=self.reader.monitors[1]; shot=self.reader.grab(mon); im=Image.frombytes('RGB',shot.size,shot.rgb); text=pytesseract.image_to_string(im,lang='eng+pol',config='--psm 6'); QMessageBox.information(self,'Test OCR',text[:4000] or 'Nie wykryto tekstu.')
        except Exception as e: QMessageBox.critical(self,'Test OCR',str(e))
    def closeEvent(self,event):
        self.timer.stop()
        if self.reader: self.reader.close()
        event.accept()
if __name__=='__main__':
    app=QApplication(sys.argv); win=App(); win.show(); sys.exit(app.exec())