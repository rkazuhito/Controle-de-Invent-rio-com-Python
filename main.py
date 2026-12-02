import sys
import sqlite3
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout,
    QTabWidget, QLabel, QLineEdit, QTextEdit, QComboBox, QPushButton, QTableWidget,
    QTableWidgetItem, QMessageBox, QDialog, QDialogButtonBox, QHeaderView,
    QAbstractItemView, QGroupBox, QInputDialog
)

APP_DIR = Path(__file__).resolve().parent
DB_PATH = APP_DIR / "inventario.db"

DEFAULT_TYPES = [
    "Computador", "Notebook", "Monitor", "Impressora",
    "Nobreak", "Projetor", "Periférico"
]

REMOVED_DEFAULT_TYPES = [
    "Estabilizador", "Outro", "Scanner", "Telefone"
]


def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def ensure_equipment_columns(conn):
    existing = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(equipamentos)").fetchall()
    }
    migrations = {
        "login_responsavel": "ALTER TABLE equipamentos ADD COLUMN login_responsavel TEXT DEFAULT ''",
        "tamanho_tela": "ALTER TABLE equipamentos ADD COLUMN tamanho_tela TEXT DEFAULT ''",
        "sistema_operacional": "ALTER TABLE equipamentos ADD COLUMN sistema_operacional TEXT DEFAULT ''",
        "tipo_impressora": "ALTER TABLE equipamentos ADD COLUMN tipo_impressora TEXT DEFAULT ''",
        "ip_impressora": "ALTER TABLE equipamentos ADD COLUMN ip_impressora TEXT DEFAULT ''",
    }
    for col, sql in migrations.items():
        if col not in existing:
            conn.execute(sql)


def init_db():
    with connect_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS tipos_equipamento (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS equipamentos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            numero_inventario TEXT NOT NULL UNIQUE,
            tipo TEXT NOT NULL,
            secretaria TEXT NOT NULL,
            setor TEXT NOT NULL,
            login_responsavel TEXT DEFAULT '',
            tamanho_tela TEXT DEFAULT '',
            sistema_operacional TEXT DEFAULT '',
            tipo_impressora TEXT DEFAULT '',
            ip_impressora TEXT DEFAULT '',
            observacoes TEXT DEFAULT '',
            criado_em TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipamento_id INTEGER NOT NULL,
            numero_inventario TEXT NOT NULL,
            observacao TEXT NOT NULL,
            recebido_em TEXT NOT NULL,
            FOREIGN KEY (equipamento_id) REFERENCES equipamentos(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS historico_movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipamento_id INTEGER,
            numero_inventario TEXT NOT NULL,
            observacao_inicial TEXT NOT NULL,
            servico_realizado TEXT NOT NULL,
            recebido_em TEXT NOT NULL,
            concluido_em TEXT NOT NULL
        );
        """)
        ensure_equipment_columns(conn)
        for item in DEFAULT_TYPES:
            conn.execute("INSERT OR IGNORE INTO tipos_equipamento (nome) VALUES (?)", (item,))
        for removed in REMOVED_DEFAULT_TYPES:
            conn.execute("DELETE FROM tipos_equipamento WHERE LOWER(TRIM(nome)) = LOWER(?)", (removed,))


def format_specs(record_or_dict):
    tipo = (record_or_dict["tipo"] or "").strip().lower()
    parts = []
    if tipo == "monitor":
        tela = (record_or_dict["tamanho_tela"] or "").strip()
        if tela:
            parts.append(f"Tela: {tela}")
    elif tipo in ("computador", "pc"):
        so = (record_or_dict["sistema_operacional"] or "").strip()
        if so:
            parts.append(f"SO: {so}")
    elif tipo == "impressora":
        modo = (record_or_dict["tipo_impressora"] or "").strip()
        ip = (record_or_dict["ip_impressora"] or "").strip()
        if modo:
            if modo.lower() == "rede" and ip:
                parts.append(f"Rede (IP: {ip})")
            else:
                parts.append(modo)
    return " | ".join(parts)


def info_box(parent, title, message):
    QMessageBox.information(parent, title, message)


class DynamicTypeFieldsWidget(QWidget):
    """Campos extras exibidos conforme o tipo de equipamento selecionado."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QFormLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)

        self.screen_size_label = QLabel("Tamanho da tela *")
        self.screen_size_input = QLineEdit()
        self.screen_size_input.setPlaceholderText('Ex.: 21.5", 24", 27"')
        layout.addRow(self.screen_size_label, self.screen_size_input)

        self.os_label = QLabel("Sistema operacional *")
        self.os_combo = QComboBox()
        self.os_combo.addItems(["Windows", "Linux"])
        layout.addRow(self.os_label, self.os_combo)

        self.printer_mode_label = QLabel("Tipo de conexão *")
        self.printer_mode_combo = QComboBox()
        self.printer_mode_combo.addItems(["Local", "Rede"])
        self.printer_mode_combo.currentTextChanged.connect(self.update_ip_visibility)
        layout.addRow(self.printer_mode_label, self.printer_mode_combo)

        self.printer_ip_label = QLabel("IP da impressora *")
        self.printer_ip_input = QLineEdit()
        self.printer_ip_input.setPlaceholderText("Ex.: 192.168.1.150")
        layout.addRow(self.printer_ip_label, self.printer_ip_input)

        self.set_equipment_type("Computador")

    def set_equipment_type(self, tipo_nome):
        tipo = (tipo_nome or "").strip().lower()
        is_monitor = tipo == "monitor"
        is_pc = tipo in ("computador", "pc")
        is_printer = tipo == "impressora"

        self.screen_size_label.setVisible(is_monitor)
        self.screen_size_input.setVisible(is_monitor)

        self.os_label.setVisible(is_pc)
        self.os_combo.setVisible(is_pc)

        self.printer_mode_label.setVisible(is_printer)
        self.printer_mode_combo.setVisible(is_printer)

        self.update_ip_visibility()
        self.setVisible(is_monitor or is_pc or is_printer)

    def update_ip_visibility(self):
        is_printer = self.printer_mode_combo.isVisible()
        is_network = is_printer and self.printer_mode_combo.currentText().strip().lower() == "rede"
        self.printer_ip_label.setVisible(is_network)
        self.printer_ip_input.setVisible(is_network)
        if not is_network:
            self.printer_ip_input.clear()

    def clear_fields(self):
        self.screen_size_input.clear()
        self.os_combo.setCurrentIndex(0)
        self.printer_mode_combo.setCurrentIndex(0)
        self.printer_ip_input.clear()

    def load_from_record(self, record):
        self.clear_fields()
        self.set_equipment_type(record["tipo"])
        self.screen_size_input.setText(record["tamanho_tela"] or "")
        if record["sistema_operacional"]:
            self.os_combo.setCurrentText(record["sistema_operacional"])
        if record["tipo_impressora"]:
            self.printer_mode_combo.setCurrentText(record["tipo_impressora"])
        self.update_ip_visibility()
        if (record["tipo_impressora"] or "").strip().lower() == "rede":
            self.printer_ip_input.setText(record["ip_impressora"] or "")

    def validate_and_values(self, tipo_nome):
        tipo = (tipo_nome or "").strip().lower()
        tamanho_tela = ""
        sistema_operacional = ""
        tipo_impressora = ""
        ip_impressora = ""

        if tipo == "monitor":
            tamanho_tela = self.screen_size_input.text().strip()
            if not tamanho_tela:
                return None, "Informe o tamanho da tela do monitor."
        elif tipo in ("computador", "pc"):
            sistema_operacional = self.os_combo.currentText().strip()
            if not sistema_operacional:
                return None, "Selecione o sistema operacional (Linux ou Windows)."
        elif tipo == "impressora":
            tipo_impressora = self.printer_mode_combo.currentText().strip()
            if not tipo_impressora:
                return None, "Informe se a impressora é local ou de rede."
            if tipo_impressora.lower() == "rede":
                ip_impressora = self.printer_ip_input.text().strip()
                if not ip_impressora:
                    return None, "Informe o IP da impressora de rede."

        return {
            "tamanho_tela": tamanho_tela,
            "sistema_operacional": sistema_operacional,
            "tipo_impressora": tipo_impressora,
            "ip_impressora": ip_impressora,
        }, None


class EquipmentDialog(QDialog):
    def __init__(self, parent=None, record=None):
        super().__init__(parent)
        self.setWindowTitle("Cadastrar equipamento" if record is None else "Editar equipamento")
        self.setMinimumWidth(440)
        self.record = record
        self._extra_values = {
            "tamanho_tela": "",
            "sistema_operacional": "",
            "tipo_impressora": "",
            "ip_impressora": "",
        }

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.inventory = QLineEdit()
        self.type_combo = QComboBox()
        self.type_combo.setEditable(False)
        self.load_types()
        self.secretariat = QLineEdit()
        self.sector = QLineEdit()
        self.responsible_login = QLineEdit()
        self.dynamic_fields = DynamicTypeFieldsWidget(self)
        self.notes = QTextEdit()
        self.notes.setFixedHeight(90)

        form.addRow("Número de inventário:", self.inventory)
        type_row = QHBoxLayout()
        type_row.addWidget(self.type_combo, 1)
        add_type = QPushButton("＋")
        add_type.setToolTip("Adicionar novo tipo de equipamento")
        add_type.setFixedWidth(38)
        add_type.clicked.connect(self.add_type)
        type_row.addWidget(add_type)
        form.addRow("Tipo do equipamento:", type_row)
        form.addRow("Secretaria responsável:", self.secretariat)
        form.addRow("Setor:", self.sector)
        form.addRow("Login do responsável:", self.responsible_login)
        form.addRow(self.dynamic_fields)
        form.addRow("Observações:", self.notes)
        layout.addLayout(form)

        self.type_combo.currentTextChanged.connect(self.dynamic_fields.set_equipment_type)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        if record:
            self.inventory.setText(record["numero_inventario"])
            self.inventory.setReadOnly(True)
            self.type_combo.setCurrentText(record["tipo"])
            self.secretariat.setText(record["secretaria"])
            self.sector.setText(record["setor"])
            self.responsible_login.setText(record["login_responsavel"] or "")
            self.dynamic_fields.load_from_record(record)
            self.notes.setPlainText(record["observacoes"] or "")
        else:
            self.dynamic_fields.set_equipment_type(self.type_combo.currentText())

    def load_types(self):
        self.type_combo.clear()
        with connect_db() as conn:
            rows = conn.execute("SELECT nome FROM tipos_equipamento ORDER BY nome").fetchall()
        self.type_combo.addItems([r["nome"] for r in rows])

    def add_type(self):
        name, ok = QInputDialog.getText(self, "Novo tipo", "Nome do tipo de equipamento:")
        if not ok:
            return
        name = name.strip()
        if not name:
            return
        try:
            with connect_db() as conn:
                conn.execute("INSERT INTO tipos_equipamento (nome) VALUES (?)", (name,))
            self.load_types()
            self.type_combo.setCurrentText(name)
        except sqlite3.IntegrityError:
            info_box(self, "Tipo já cadastrado", "Esse tipo de equipamento já existe.")

    def validate(self):
        tipo = self.type_combo.currentText().strip()
        values = [
            self.inventory.text().strip(),
            tipo,
            self.secretariat.text().strip(),
            self.sector.text().strip()
        ]
        if not all(values):
            QMessageBox.warning(self, "Campos obrigatórios", "Preencha número de inventário, tipo, secretaria e setor.")
            return

        extra, error_msg = self.dynamic_fields.validate_and_values(tipo)
        if error_msg:
            QMessageBox.warning(self, "Campo obrigatório", error_msg)
            return

        self._extra_values = extra
        self.accept()

    def values(self):
        return (
            self.inventory.text().strip(),
            self.type_combo.currentText().strip(),
            self.secretariat.text().strip(),
            self.sector.text().strip(),
            self.responsible_login.text().strip(),
            self._extra_values["tamanho_tela"],
            self._extra_values["sistema_operacional"],
            self._extra_values["tipo_impressora"],
            self._extra_values["ip_impressora"],
            self.notes.toPlainText().strip()
        )


class MovementDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Nova movimentação")
        self.setMinimumWidth(430)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.inventory = QLineEdit()
        self.inventory.setPlaceholderText("Digite o número de inventário")
        self.observation = QTextEdit()
        self.observation.setPlaceholderText("Descreva o que precisa ser feito...")
        self.observation.setFixedHeight(110)
        form.addRow("Número de inventário:", self.inventory)
        form.addRow("O que precisa ser feito:", self.observation)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate(self):
        if not self.inventory.text().strip() or not self.observation.toPlainText().strip():
            QMessageBox.warning(self, "Campos obrigatórios", "Informe o inventário e a descrição do serviço.")
            return
        self.accept()


class CompleteMovementDialog(QDialog):
    def __init__(self, parent=None, initial_observation=""):
        super().__init__(parent)
        self.setWindowTitle("Concluir movimentação")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Descreva o serviço realizado. Essa informação ficará registrada no histórico."))
        self.service = QTextEdit()
        self.service.setPlainText(initial_observation)
        self.service.setFixedHeight(130)
        layout.addWidget(self.service)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.validate)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def validate(self):
        if not self.service.toPlainText().strip():
            QMessageBox.warning(self, "Descrição obrigatória", "Informe o serviço realizado para concluir.")
            return
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Inventário Regional")
        self.resize(1240, 740)
        self.setMinimumSize(940, 600)

        central = QWidget()
        root = QVBoxLayout(central)
        header = QHBoxLayout()
        title = QLabel("Inventário Regional")
        title.setObjectName("appTitle")
        subtitle = QLabel("Gestão de equipamentos e movimentações")
        subtitle.setObjectName("subtitle")
        title_box = QVBoxLayout()
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()
        root.addLayout(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self.build_register_tab(), "＋  Cadastrar")
        self.tabs.addTab(self.build_database_tab(), "▦  Banco de dados")
        self.tabs.addTab(self.build_movements_tab(), "⇄  Movimentações")
        root.addWidget(self.tabs)
        self.setCentralWidget(central)

        self.refresh_all()

    def build_register_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        intro = QLabel("Cadastre os equipamentos da Regional. Os campos marcados são obrigatórios.")
        intro.setObjectName("hint")
        layout.addWidget(intro)
        form_box = QGroupBox("Dados do equipamento")
        form = QFormLayout(form_box)
        self.reg_inventory = QLineEdit()
        self.reg_type = QComboBox()
        self.reg_secretariat = QLineEdit()
        self.reg_sector = QLineEdit()
        self.reg_responsible_login = QLineEdit()
        self.reg_dynamic = DynamicTypeFieldsWidget(self)
        self.reg_notes = QTextEdit()
        self.reg_notes.setFixedHeight(110)

        type_row = QHBoxLayout()
        type_row.addWidget(self.reg_type, 1)
        add_type = QPushButton("Adicionar tipo")
        add_type.clicked.connect(self.add_type_from_register)
        type_row.addWidget(add_type)

        form.addRow("Número de inventário *", self.reg_inventory)
        form.addRow("Tipo do equipamento *", type_row)
        form.addRow("Secretaria responsável *", self.reg_secretariat)
        form.addRow("Setor *", self.reg_sector)
        form.addRow("Login do responsável", self.reg_responsible_login)
        form.addRow(self.reg_dynamic)
        form.addRow("Observações", self.reg_notes)
        layout.addWidget(form_box)

        self.reg_type.currentTextChanged.connect(self.reg_dynamic.set_equipment_type)

        buttons = QHBoxLayout()
        buttons.addStretch()
        clear_btn = QPushButton("Limpar")
        clear_btn.clicked.connect(self.clear_register)
        save_btn = QPushButton("Cadastrar equipamento")
        save_btn.setObjectName("primary")
        save_btn.clicked.connect(self.save_equipment)
        buttons.addWidget(clear_btn)
        buttons.addWidget(save_btn)
        layout.addLayout(buttons)
        layout.addStretch()
        return page

    def build_database_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        top = QHBoxLayout()
        self.search_equipment = QLineEdit()
        self.search_equipment.setPlaceholderText("Pesquisar por inventário, secretaria, setor, responsável ou observações...")
        self.search_equipment.textChanged.connect(self.refresh_equipment_table)

        self.filter_type = QComboBox()
        self.filter_type.currentTextChanged.connect(self.refresh_equipment_table)

        self.filter_sector = QComboBox()
        self.filter_sector.currentTextChanged.connect(self.refresh_equipment_table)

        top.addWidget(self.search_equipment, 3)
        top.addWidget(self.filter_type, 1)
        top.addWidget(self.filter_sector, 1)
        layout.addLayout(top)

        self.equipment_table = self.make_table([
            "Nº Inventário", "Tipo", "Secretaria responsável", "Setor",
            "Login do responsável", "Especificações", "Observações"
        ])
        layout.addWidget(self.equipment_table)

        actions = QHBoxLayout()
        self.equipment_count = QLabel("0 equipamentos")
        actions.addWidget(self.equipment_count)
        actions.addStretch()
        edit_btn = QPushButton("Editar selecionado")
        edit_btn.clicked.connect(self.edit_equipment)
        delete_btn = QPushButton("Excluir selecionado")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_equipment)
        export_btn = QPushButton("Exportar Excel")
        export_btn.clicked.connect(self.export_equipment)
        actions.addWidget(edit_btn)
        actions.addWidget(delete_btn)
        actions.addWidget(export_btn)
        layout.addLayout(actions)
        return page

    def build_movements_tab(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        top = QHBoxLayout()
        title = QLabel("Movimentações em aberto")
        title.setObjectName("sectionTitle")
        top.addWidget(title)
        top.addStretch()
        add_btn = QPushButton("＋ Nova movimentação")
        add_btn.setObjectName("primary")
        add_btn.clicked.connect(self.add_movement)
        top.addWidget(add_btn)
        layout.addLayout(top)

        self.open_table = self.make_table(["Nº Inventário", "Tipo", "Setor", "O que precisa ser feito", "Recebido em"])
        layout.addWidget(self.open_table)
        actions = QHBoxLayout()
        actions.addStretch()
        edit_btn = QPushButton("Editar observação")
        edit_btn.clicked.connect(self.edit_movement)
        complete_btn = QPushButton("Concluir movimentação")
        complete_btn.setObjectName("primary")
        complete_btn.clicked.connect(self.complete_movement)
        delete_btn = QPushButton("Excluir movimentação")
        delete_btn.setObjectName("danger")
        delete_btn.clicked.connect(self.delete_movement)
        actions.addWidget(edit_btn)
        actions.addWidget(complete_btn)
        actions.addWidget(delete_btn)
        layout.addLayout(actions)

        history_title = QLabel("Histórico de movimentações concluídas")
        history_title.setObjectName("sectionTitle")
        layout.addWidget(history_title)
        self.history_search = QLineEdit()
        self.history_search.setPlaceholderText("Pesquisar histórico por número de inventário ou descrição...")
        self.history_search.textChanged.connect(self.refresh_history_table)
        layout.addWidget(self.history_search)
        self.history_table = self.make_table(["Nº Inventário", "Serviço solicitado", "Serviço realizado", "Recebido em", "Concluído em"])
        layout.addWidget(self.history_table)
        return page

    def make_table(self, headers):
        table = QTableWidget(0, len(headers))
        table.setHorizontalHeaderLabels(headers)
        table.setSelectionBehavior(QAbstractItemView.SelectRows)
        table.setSelectionMode(QAbstractItemView.SingleSelection)
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setAlternatingRowColors(True)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        table.setWordWrap(True)
        return table

    def refresh_type_combos(self):
        with connect_db() as conn:
            types = [r["nome"] for r in conn.execute("SELECT nome FROM tipos_equipamento ORDER BY nome")]
        current = self.reg_type.currentText() if hasattr(self, "reg_type") else ""
        self.reg_type.clear()
        self.reg_type.addItems(types)
        if current and current in types:
            self.reg_type.setCurrentText(current)
        if hasattr(self, "reg_dynamic"):
            self.reg_dynamic.set_equipment_type(self.reg_type.currentText())

        current_filter = self.filter_type.currentText() if hasattr(self, "filter_type") else "Todos os tipos"
        self.filter_type.blockSignals(True)
        self.filter_type.clear()
        self.filter_type.addItem("Todos os tipos")
        self.filter_type.addItems(types)
        self.filter_type.setCurrentText(current_filter if current_filter in ["Todos os tipos"] + types else "Todos os tipos")
        self.filter_type.blockSignals(False)

    def refresh_sector_combo(self):
        if not hasattr(self, "filter_sector"):
            return
        with connect_db() as conn:
            sectors = [
                r["setor"]
                for r in conn.execute(
                    "SELECT DISTINCT setor FROM equipamentos WHERE TRIM(setor) != '' ORDER BY setor COLLATE NOCASE"
                ).fetchall()
            ]
        current_sector = self.filter_sector.currentText()
        options = ["Todos os setores"] + sectors
        self.filter_sector.blockSignals(True)
        self.filter_sector.clear()
        self.filter_sector.addItems(options)
        self.filter_sector.setCurrentText(current_sector if current_sector in options else "Todos os setores")
        self.filter_sector.blockSignals(False)

    def add_type_from_register(self):
        name, ok = QInputDialog.getText(self, "Novo tipo", "Nome do tipo de equipamento:")
        if ok and name.strip():
            try:
                with connect_db() as conn:
                    conn.execute("INSERT INTO tipos_equipamento (nome) VALUES (?)", (name.strip(),))
                self.refresh_type_combos()
                self.reg_type.setCurrentText(name.strip())
            except sqlite3.IntegrityError:
                info_box(self, "Tipo já cadastrado", "Esse tipo já existe.")

    def clear_register(self):
        self.reg_inventory.clear()
        self.reg_secretariat.clear()
        self.reg_sector.clear()
        self.reg_responsible_login.clear()
        self.reg_notes.clear()
        self.reg_dynamic.clear_fields()
        self.reg_type.setCurrentIndex(0)
        self.reg_dynamic.set_equipment_type(self.reg_type.currentText())

    def save_equipment(self):
        inventory = self.reg_inventory.text().strip()
        tipo = self.reg_type.currentText().strip()
        secretaria = self.reg_secretariat.text().strip()
        setor = self.reg_sector.text().strip()
        responsible_login = self.reg_responsible_login.text().strip()
        notes = self.reg_notes.toPlainText().strip()

        if not all([inventory, tipo, secretaria, setor]):
            QMessageBox.warning(self, "Campos obrigatórios", "Preencha número de inventário, tipo, secretaria e setor.")
            return

        extra, error_msg = self.reg_dynamic.validate_and_values(tipo)
        if error_msg:
            QMessageBox.warning(self, "Campo obrigatório", error_msg)
            return

        try:
            with connect_db() as conn:
                conn.execute("""INSERT INTO equipamentos
                    (numero_inventario, tipo, secretaria, setor, login_responsavel, tamanho_tela,
                     sistema_operacional, tipo_impressora, ip_impressora, observacoes, criado_em)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        inventory, tipo, secretaria, setor, responsible_login,
                        extra["tamanho_tela"], extra["sistema_operacional"],
                        extra["tipo_impressora"], extra["ip_impressora"],
                        notes, datetime.now().strftime("%d/%m/%Y %H:%M")
                    ))
            info_box(self, "Cadastro realizado", "Equipamento cadastrado com sucesso.")
            self.clear_register()
            self.refresh_all()
        except sqlite3.IntegrityError:
            QMessageBox.warning(self, "Inventário já cadastrado", "Já existe um equipamento com esse número de inventário.")

    def refresh_all(self):
        self.refresh_type_combos()
        self.refresh_sector_combo()
        self.refresh_equipment_table()
        self.refresh_movement_table()
        self.refresh_history_table()

    def refresh_equipment_table(self):
        if not hasattr(self, "equipment_table"):
            return
        query = """SELECT * FROM equipamentos
                   WHERE (numero_inventario LIKE ? OR secretaria LIKE ? OR setor LIKE ?
                          OR login_responsavel LIKE ? OR tamanho_tela LIKE ?
                          OR sistema_operacional LIKE ? OR tipo_impressora LIKE ?
                          OR ip_impressora LIKE ? OR observacoes LIKE ?)"""
        term = f"%{self.search_equipment.text().strip()}%"
        params = [term] * 9

        selected_type = self.filter_type.currentText()
        if selected_type and selected_type != "Todos os tipos":
            query += " AND tipo = ?"
            params.append(selected_type)

        selected_sector = self.filter_sector.currentText()
        if selected_sector and selected_sector != "Todos os setores":
            query += " AND setor = ?"
            params.append(selected_sector)

        query += " ORDER BY numero_inventario"
        with connect_db() as conn:
            rows = conn.execute(query, params).fetchall()

        table_rows = [
            [
                r["numero_inventario"],
                r["tipo"],
                r["secretaria"],
                r["setor"],
                r["login_responsavel"],
                format_specs(r),
                r["observacoes"]
            ]
            for r in rows
        ]
        self.fill_table(self.equipment_table, table_rows, [r["id"] for r in rows])
        self.equipment_count.setText(f"{len(rows)} equipamento(s)")

    def selected_id(self, table, column=0):
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, column)
        return item.data(Qt.UserRole) if item else None

    def edit_equipment(self):
        equipment_id = self.selected_id(self.equipment_table)
        if equipment_id is None:
            QMessageBox.information(self, "Selecione um equipamento", "Selecione um equipamento na tabela.")
            return
        with connect_db() as conn:
            record = conn.execute("SELECT * FROM equipamentos WHERE id=?", (equipment_id,)).fetchone()
        dialog = EquipmentDialog(self, record)
        if dialog.exec() == QDialog.Accepted:
            _, tipo, sec, setor, login_resp, tela, so, modo_imp, ip_imp, notes = dialog.values()
            with connect_db() as conn:
                conn.execute("""UPDATE equipamentos
                             SET tipo=?, secretaria=?, setor=?, login_responsavel=?, tamanho_tela=?,
                                 sistema_operacional=?, tipo_impressora=?, ip_impressora=?, observacoes=?
                             WHERE id=?""",
                             (tipo, sec, setor, login_resp, tela, so, modo_imp, ip_imp, notes, equipment_id))
            self.refresh_all()

    def delete_equipment(self):
        equipment_id = self.selected_id(self.equipment_table)
        if equipment_id is None:
            QMessageBox.information(self, "Selecione um equipamento", "Selecione um equipamento na tabela.")
            return
        answer = QMessageBox.question(self, "Confirmar exclusão", "Deseja excluir este equipamento? As movimentações em aberto vinculadas também serão removidas; o histórico concluído será preservado.")
        if answer == QMessageBox.Yes:
            with connect_db() as conn:
                conn.execute("DELETE FROM equipamentos WHERE id=?", (equipment_id,))
            self.refresh_all()

    def export_equipment(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill
            from PySide6.QtWidgets import QFileDialog
            path, _ = QFileDialog.getSaveFileName(self, "Exportar inventário", "inventario_regional.xlsx", "Planilha Excel (*.xlsx)")
            if not path:
                return
            rows = []
            for r in range(self.equipment_table.rowCount()):
                rows.append([self.equipment_table.item(r, c).text() if self.equipment_table.item(r, c) else "" for c in range(self.equipment_table.columnCount())])
            wb = Workbook()
            ws = wb.active
            ws.title = "Inventário"
            headers = [
                "Número de inventário", "Tipo", "Secretaria responsável", "Setor",
                "Login do responsável", "Especificações", "Observações"
            ]
            ws.append(headers)
            for row in rows:
                ws.append(row)
            for cell in ws[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="243247")
            for col in ws.columns:
                letter = col[0].column_letter
                ws.column_dimensions[letter].width = min(max(max(len(str(c.value or "")) for c in col) + 3, 14), 45)
            wb.save(path)
            info_box(self, "Exportação concluída", f"Arquivo salvo em:\n{path}")
        except ImportError:
            QMessageBox.warning(self, "Dependência ausente", "Instale o OpenPyXL com: pip install openpyxl")

    def add_movement(self):
        dialog = MovementDialog(self)
        if dialog.exec() != QDialog.Accepted:
            return
        inventory = dialog.inventory.text().strip()
        observation = dialog.observation.toPlainText().strip()
        with connect_db() as conn:
            equipment = conn.execute("SELECT * FROM equipamentos WHERE numero_inventario=?", (inventory,)).fetchone()
            if not equipment:
                QMessageBox.warning(self, "Equipamento não encontrado", "Não existe equipamento cadastrado com esse número de inventário.")
                return
            exists = conn.execute("SELECT id FROM movimentacoes WHERE equipamento_id=?", (equipment["id"],)).fetchone()
            if exists:
                QMessageBox.warning(self, "Movimentação já aberta", "Esse equipamento já possui uma movimentação em aberto.")
                return
            conn.execute("""INSERT INTO movimentacoes
                (equipamento_id, numero_inventario, observacao, recebido_em)
                VALUES (?, ?, ?, ?)""",
                (equipment["id"], inventory, observation, datetime.now().strftime("%d/%m/%Y %H:%M")))
        self.refresh_movement_table()

    def refresh_movement_table(self):
        if not hasattr(self, "open_table"):
            return
        with connect_db() as conn:
            rows = conn.execute("""SELECT m.*, e.tipo, e.setor FROM movimentacoes m
                JOIN equipamentos e ON e.id=m.equipamento_id ORDER BY m.id DESC""").fetchall()
        data = []
        for r in rows:
            data.append([r["numero_inventario"], r["tipo"], r["setor"], r["observacao"], r["recebido_em"]])
        self.fill_table(self.open_table, data, [r["id"] for r in rows])

    def edit_movement(self):
        movement_id = self.selected_id(self.open_table)
        if movement_id is None:
            QMessageBox.information(self, "Selecione uma movimentação", "Selecione uma movimentação em aberto.")
            return
        with connect_db() as conn:
            row = conn.execute("SELECT * FROM movimentacoes WHERE id=?", (movement_id,)).fetchone()
        text, ok = QInputDialog.getMultiLineText(self, "Editar movimentação", "O que precisa ser feito?", row["observacao"])
        if ok and text.strip():
            with connect_db() as conn:
                conn.execute("UPDATE movimentacoes SET observacao=? WHERE id=?", (text.strip(), movement_id))
            self.refresh_movement_table()

    def complete_movement(self):
        movement_id = self.selected_id(self.open_table)
        if movement_id is None:
            QMessageBox.information(self, "Selecione uma movimentação", "Selecione uma movimentação em aberto.")
            return
        with connect_db() as conn:
            row = conn.execute("SELECT * FROM movimentacoes WHERE id=?", (movement_id,)).fetchone()
        dialog = CompleteMovementDialog(self, row["observacao"])
        if dialog.exec() != QDialog.Accepted:
            return
        completed = datetime.now().strftime("%d/%m/%Y %H:%M")
        with connect_db() as conn:
            conn.execute("""INSERT INTO historico_movimentacoes
                (equipamento_id, numero_inventario, observacao_inicial, servico_realizado, recebido_em, concluido_em)
                VALUES (?, ?, ?, ?, ?, ?)""",
                (row["equipamento_id"], row["numero_inventario"], row["observacao"],
                 dialog.service.toPlainText().strip(), row["recebido_em"], completed))
            conn.execute("DELETE FROM movimentacoes WHERE id=?", (movement_id,))
        self.refresh_movement_table()
        self.refresh_history_table()
        info_box(self, "Movimentação concluída", "A movimentação foi arquivada no histórico.")

    def delete_movement(self):
        movement_id = self.selected_id(self.open_table)
        if movement_id is None:
            QMessageBox.information(self, "Selecione uma movimentação", "Selecione uma movimentação em aberto.")
            return
        answer = QMessageBox.question(self, "Excluir movimentação", "Deseja excluir esta movimentação em aberto? Ela não será enviada ao histórico.")
        if answer == QMessageBox.Yes:
            with connect_db() as conn:
                conn.execute("DELETE FROM movimentacoes WHERE id=?", (movement_id,))
            self.refresh_movement_table()

    def refresh_history_table(self):
        if not hasattr(self, "history_table"):
            return
        term = f"%{self.history_search.text().strip()}%"
        with connect_db() as conn:
            rows = conn.execute("""SELECT * FROM historico_movimentacoes
                WHERE numero_inventario LIKE ? OR observacao_inicial LIKE ? OR servico_realizado LIKE ?
                ORDER BY id DESC""", (term, term, term)).fetchall()
        data = [[r["numero_inventario"], r["observacao_inicial"], r["servico_realizado"], r["recebido_em"], r["concluido_em"]] for r in rows]
        self.fill_table(self.history_table, data, [r["id"] for r in rows])

    def fill_table(self, table, rows, ids=None):
        table.setRowCount(len(rows))
        for r, values in enumerate(rows):
            for c, value in enumerate(values):
                item = QTableWidgetItem(str(value or ""))
                if c == 0 and ids is not None:
                    item.setData(Qt.UserRole, ids[r])
                table.setItem(r, c, item)


def apply_style(app):
    app.setStyle("Fusion")
    app.setStyleSheet("""
        QWidget { font-family: 'Segoe UI'; font-size: 10pt; color: #243247; }
        QMainWindow { background: #F4F6F9; }
        QLabel#appTitle { font-size: 22pt; font-weight: 700; color: #172337; }
        QLabel#subtitle, QLabel#hint { color: #64748B; }
        QLabel#sectionTitle { font-size: 13pt; font-weight: 650; margin-top: 8px; }
        QTabWidget::pane { border: 1px solid #DCE2EA; background: white; border-radius: 8px; }
        QTabBar::tab { background: #E9EEF4; padding: 11px 20px; margin-right: 4px; border-top-left-radius: 7px; border-top-right-radius: 7px; }
        QTabBar::tab:selected { background: white; color: #2563EB; font-weight: 650; }
        QLineEdit, QComboBox, QTextEdit { background: white; border: 1px solid #CBD5E1; border-radius: 6px; padding: 8px; selection-background-color: #BFDBFE; }
        QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border: 1px solid #3B82F6; }
        QGroupBox { background: white; border: 1px solid #DCE2EA; border-radius: 8px; margin-top: 12px; padding: 14px; font-weight: 650; }
        QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
        QPushButton { background: #E8EDF4; border: none; border-radius: 6px; padding: 9px 14px; font-weight: 600; }
        QPushButton:hover { background: #DCE5F0; }
        QPushButton#primary { background: #2563EB; color: white; }
        QPushButton#primary:hover { background: #1D4ED8; }
        QPushButton#danger { background: #FEE2E2; color: #991B1B; }
        QPushButton#danger:hover { background: #FECACA; }
        QTableWidget { background: white; alternate-background-color: #F8FAFC; border: 1px solid #DCE2EA; border-radius: 7px; gridline-color: #E8EDF3; }
        QHeaderView::section { background: #EEF2F7; padding: 9px; border: none; border-bottom: 1px solid #DCE2EA; font-weight: 650; }
        QTableWidget::item { padding: 6px; }
    """)


def main():
    init_db()
    app = QApplication(sys.argv)
    app.setApplicationName("Inventário Regional")
    apply_style(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()