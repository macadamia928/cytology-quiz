import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QVBoxLayout, QHBoxLayout, QWidget, QLabel, QPushButton, QButtonGroup, QTextEdit, QMessageBox, QSpinBox, QDialog, QDialogButtonBox, QListWidget, QAbstractItemView, QProgressBar, QFileDialog, QComboBox, QSlider, QStyle
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import Qt, QTimer, QUrl, QSize
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
import random
import re
from quiz import load_questions, QUIZ_FILE_NAME
from qt_material import apply_stylesheet
import json
import os

class SettingsDialog(QDialog):
    """設定画面のダイアログ"""
    def __init__(self, current_theme, current_volume, current_font_size, parent=None):
        super().__init__(parent)
        self.setWindowTitle("設定")
        self.setMinimumWidth(450)

        self.layout = QVBoxLayout(self)

        # --- テーマ選択 ---
        theme_layout = QHBoxLayout()
        theme_label = QLabel("テーマ:")
        self.theme_combo = QComboBox()
        themes = [
            'dark_blue.xml', 'dark_cyan.xml', 'dark_green.xml', 'dark_pink.xml', 
            'dark_purple.xml', 'dark_red.xml', 'dark_teal.xml', 'dark_yellow.xml',
            'light_blue.xml', 'light_cyan.xml', 'light_green.xml', 'light_pink.xml',
            'light_purple.xml', 'light_red.xml', 'light_teal.xml', 'light_yellow.xml'
        ]
        self.theme_combo.addItems(themes)
        self.theme_combo.setCurrentText(current_theme)
        self.theme_combo.currentTextChanged.connect(self.apply_theme_preview)
        theme_layout.addWidget(theme_label)
        theme_layout.addWidget(self.theme_combo)
        self.layout.addLayout(theme_layout)

        # --- 音量調整 ---
        volume_layout = QHBoxLayout()
        volume_label = QLabel("音量:")
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(current_volume)
        self.volume_value_label = QLabel(str(current_volume))
        self.volume_slider.valueChanged.connect(lambda v: self.volume_value_label.setText(str(v)))
        volume_layout.addWidget(volume_label)
        volume_layout.addWidget(self.volume_slider)
        volume_layout.addWidget(self.volume_value_label)
        self.layout.addLayout(volume_layout)

        # --- フォントサイズ選択 ---
        font_layout = QHBoxLayout()
        font_label = QLabel("文字サイズ (問題文):")
        self.font_combo = QComboBox()
        self.font_map = {'小': 18, '中': 24, '大': 30}
        self.font_combo.addItems(self.font_map.keys())
        # 現在のフォントサイズに対応するキーをセット
        current_font_key = [k for k, v in self.font_map.items() if v == current_font_size][0]
        self.font_combo.setCurrentText(current_font_key)
        font_layout.addWidget(font_label)
        font_layout.addWidget(self.font_combo)
        self.layout.addLayout(font_layout)

        # --- ボタン ---
        self.button_box = QDialogButtonBox()
        self.reset_button = self.button_box.addButton("設定をリセット", QDialogButtonBox.ResetRole)
        self.reset_button.clicked.connect(self.reset_settings)
        self.button_box.addButton(QDialogButtonBox.Ok)
        self.button_box.addButton(QDialogButtonBox.Cancel)
        self.button_box.accepted.connect(self.accept)
        self.button_box.rejected.connect(self.reject)
        self.layout.addWidget(self.button_box)

    def reset_settings(self):
        """設定をデフォルト値に戻す"""
        self.theme_combo.setCurrentText('dark_blue.xml')
        self.volume_slider.setValue(50)
        self.font_combo.setCurrentText('中')

    def apply_theme_preview(self, theme_name):
        """コンボボックスで選択されたテーマをリアルタイムで適用する"""
        try:
            apply_stylesheet(QApplication.instance(), theme=theme_name)
        except Exception as e:
            print(f"テーマの適用中にエラー: {e}")

class QuizApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("クイズアプリ")
        self.load_settings() # ★設定を読み込む
        self.setGeometry(100, 100, 800, 600)

        # スタイルシートはqt-materialライブラリで適用

        self.all_questions = load_questions(QUIZ_FILE_NAME)
        if not self.all_questions:
            QMessageBox.critical(self, "エラー", f"クイズファイル '{QUIZ_FILE_NAME}' が見つからないか、読み込めませんでした。")
            sys.exit(1)
        
        self.questions = []
        self.current_question_index = 0
        self.correct_answers = 0
        self.wrong_questions = [] # 間違えた問題を保存するリスト

        self.central_widget = QWidget()
        self.setCentralWidget(self.central_widget)
        self.main_layout = QVBoxLayout(self.central_widget)

        # --- 効果音プレイヤーの初期化 ---
        self.correct_player = QMediaPlayer()
        self.correct_player.setMedia(QMediaContent(QUrl.fromLocalFile("correct.mp3")))
        self.correct_player.setVolume(self.current_volume)

        self.incorrect_player = QMediaPlayer()
        self.incorrect_player.setMedia(QMediaContent(QUrl.fromLocalFile("incorrect.mp3")))
        self.incorrect_player.setVolume(self.current_volume)

        self.create_menu_widgets()

    def clear_layout(self, layout):
        if layout is not None:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
                else:
                    self.clear_layout(item.layout())

    def create_menu_widgets(self):
        self.clear_layout(self.main_layout)
        self.main_layout.setContentsMargins(20, 20, 20, 10) # ウィンドウ全体の余白

        # --- テキストベースのロゴ ---
        logo_text = "<p style='font-size: 68px; font-weight: 600;'><span style='font-size: 60px;'>🔬</span>&nbsp;Cytology Quiz</p>"
        logo_label = QLabel(logo_text)
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setStyleSheet("padding-top: 30px; padding-bottom: 5px;")
        self.main_layout.addWidget(logo_label)

        self.main_layout.addWidget(logo_label)
        self.main_layout.addStretch(1) # ボタンを中央に寄せるためのスペーサー

        # --- メニューボタン ---
        button_layout = QVBoxLayout()
        button_layout.setSpacing(15) # ボタン間のスペース
        button_layout.setAlignment(Qt.AlignCenter)

        # ボタンのデータ: (テキスト, アイコン, 接続先)
        buttons_data = [
            ("全てのクイズに挑戦", self.style().standardIcon(QStyle.SP_MediaPlay), lambda: self.select_question_count(self.all_questions)),
            ("分野別に挑戦", self.style().standardIcon(QStyle.SP_DirIcon), self.select_category),
            ("設定", self.style().standardIcon(QStyle.SP_FileDialogDetailedView), self.open_settings_dialog),
            ("終了", self.style().standardIcon(QStyle.SP_DialogCloseButton), self.close)
        ]

        for text, icon, connection in buttons_data:
            btn = QPushButton(f"  {text}")
            btn.setIcon(icon)
            btn.setIconSize(QSize(28, 28))
            btn.setFixedSize(380, 65)
            btn.setStyleSheet("font-size: 20px; text-align: left; padding-left: 25px;")
            btn.clicked.connect(connection)
            button_layout.addWidget(btn)
        
        self.main_layout.addLayout(button_layout)
        self.main_layout.addStretch(2) # 下部のスペーサー

        # --- フッター ---
        footer_label = QLabel("Version 2.0")
        footer_label.setAlignment(Qt.AlignRight | Qt.AlignBottom)
        footer_label.setStyleSheet("color: #888888; font-size: 12px;")
        self.main_layout.addWidget(footer_label)

    def load_settings(self):
        """設定ファイルを読み込む"""
        try:
            with open('settings.json', 'r') as f:
                settings = json.load(f)
                self.current_theme = settings.get('theme', 'dark_blue.xml')
                self.current_volume = settings.get('volume', 50)
                self.current_font_size = settings.get('font_size', 24) # フォントサイズを追加
        except (FileNotFoundError, json.JSONDecodeError):
            self.current_theme = 'dark_blue.xml'
            self.current_volume = 50
            self.current_font_size = 24 # デフォルトフォントサイズ

    def save_settings(self):
        """設定をファイルに保存する"""
        settings = {
            'theme': self.current_theme,
            'volume': self.current_volume,
            'font_size': self.current_font_size # フォントサイズを追加
        }
        with open('settings.json', 'w') as f:
            json.dump(settings, f, indent=4)

    def open_settings_dialog(self):
        """設定ダイアログを開く"""
        dialog = SettingsDialog(self.current_theme, self.current_volume, self.current_font_size, self) # Pass font size
        if dialog.exec_() == QDialog.Accepted:
            # OKが押されたら設定を更新・保存
            self.current_theme = dialog.theme_combo.currentText()
            self.current_volume = dialog.volume_slider.value()
            self.current_font_size = dialog.font_map[dialog.font_combo.currentText()] # Get selected font size
            self.save_settings()
            # 音量とテーマを即時反映
            self.correct_player.setVolume(self.current_volume)
            self.incorrect_player.setVolume(self.current_volume)
            apply_stylesheet(QApplication.instance(), theme=self.current_theme)
            
            # フォントサイズ変更を反映するために、現在のクイズ画面を再描画（もしクイズ中なら）
            if self.current_question_index < len(self.questions): # Check if a quiz is active
                self.create_quiz_widgets() # Re-create widgets to apply new font size
        else:
            # キャンセルされたら元の設定に戻す
            apply_stylesheet(QApplication.instance(), theme=self.current_theme)

    def select_question_count(self, questions_pool):
        dialog = QDialog(self)
        dialog.setWindowTitle("出題数を選択")
        dialog.setGeometry(self.x() + self.width() // 4, self.y() + self.height() // 4, 500, 350) # Larger dialog
        dialog_layout = QVBoxLayout(dialog)

        max_questions = len(questions_pool)
        
        label = QLabel(f"何問挑戦しますか？ (最大 {max_questions} 問)")
        label.setStyleSheet("font-size: 20px;")
        dialog_layout.addWidget(label)

        # プリセットボタンのレイアウト
        preset_buttons_layout = QHBoxLayout()
        preset_buttons_layout.addStretch(1)

        counts = [5, 10, 50, 100]
        for count in counts:
            if count <= max_questions:
                btn = QPushButton(str(count))
                btn.setFixedSize(80, 50)
                btn.clicked.connect(lambda checked, c=count: dialog.done(c)) # Use dialog.done to return value
                preset_buttons_layout.addWidget(btn)
        
        # 全問ボタン
        all_btn = QPushButton("全問")
        all_btn.setFixedSize(80, 50)
        all_btn.clicked.connect(lambda: dialog.done(max_questions))
        preset_buttons_layout.addWidget(all_btn)

        preset_buttons_layout.addStretch(1)
        dialog_layout.addLayout(preset_buttons_layout)

        # カスタム入力部分
        custom_layout = QHBoxLayout()
        custom_layout.addStretch(1)
        
        custom_label = QLabel("カスタム:")
        custom_label.setStyleSheet("font-size: 20px;")
        custom_layout.addWidget(custom_label)

        spin_box = QSpinBox()
        spin_box.setRange(1, max_questions)
        spin_box.setValue(max_questions) # デフォルトは全て
        spin_box.setStyleSheet("font-size: 24px; padding: 8px;")
        spin_box.setFixedSize(120, 50)
        custom_layout.addWidget(spin_box)

        custom_ok_btn = QPushButton("OK")
        custom_ok_btn.setFixedSize(80, 50)
        custom_ok_btn.clicked.connect(lambda: dialog.done(spin_box.value()))
        custom_layout.addWidget(custom_ok_btn)

        custom_layout.addStretch(1)
        dialog_layout.addLayout(custom_layout)

        # キャンセルボタン
        cancel_button = QPushButton("キャンセル")
        cancel_button.clicked.connect(dialog.reject)
        cancel_button.setFixedSize(120, 50)
        dialog_layout.addWidget(cancel_button, alignment=Qt.AlignCenter)

        # dialog.exec_()の代わりにdialog.exec()を使用し、戻り値を取得
        result = dialog.exec_()
        if result != QDialog.Rejected:
            num_to_ask = result # dialog.done()で設定された値
            
            self.questions = random.sample(questions_pool, num_to_ask) if num_to_ask < len(questions_pool) else list(questions_pool)
            random.shuffle(self.questions)
            self.current_question_index = 0
            self.correct_answers = 0
            self.wrong_questions = [] # 新しいクイズセッション開始時にリセット
            self.create_quiz_widgets()

    def select_category(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("分野を選択")
        dialog.setGeometry(self.x() + self.width() // 4, self.y() + self.height() // 4, 450, 500) # Larger dialog
        dialog_layout = QVBoxLayout(dialog)

        categories = sorted(list(set(q['category'] for q in self.all_questions)))
        # 「出題範囲」をカテゴリリストから除外
        if "出題範囲" in categories:
            categories.remove("出題範囲")
        
        list_widget = QListWidget()
        list_widget.setSelectionMode(QAbstractItemView.SingleSelection)
        list_widget.setStyleSheet("font-size: 20px;") # Larger font
        for category in categories:
            list_widget.addItem(category)
        dialog_layout.addWidget(list_widget)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(dialog.accept)
        button_box.rejected.connect(dialog.reject)
        dialog_layout.addWidget(button_box)

        if dialog.exec_() == QDialog.Accepted:
            selected_items = list_widget.selectedItems()
            if selected_items:
                chosen_category = selected_items[0].text()
                category_questions = [q for q in self.all_questions if q['category'] == chosen_category]
                self.select_question_count(category_questions) # カテゴリ選択後、問題数選択へ
            else:
                QMessageBox.warning(self, "警告", "分野を選択してください。")
                self.select_category() # 再度カテゴリ選択を促す

    def create_quiz_widgets(self):
        self.clear_layout(self.main_layout)

        if self.current_question_index < len(self.questions):
            q = self.questions[self.current_question_index]
            
            # 上部フレーム (問題番号とカテゴリ)
            top_info_layout = QHBoxLayout()
            question_header = f"問題 {self.current_question_index + 1}/{len(self.questions)}  |  カテゴリ: {q['category']}  |  年度: {q['year']}"
            header_label = QLabel(question_header)
            header_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #00FFFF;") # Cyan, larger
            top_info_layout.addWidget(header_label)
            top_info_layout.addStretch(1)

            # 現在の正答率表示
            self.current_correct_rate_label = QLabel("現在の正答率: 0.00%")
            self.current_correct_rate_label.setStyleSheet("font-size: 20px; font-weight: bold; color: #FFFF00;") # Yellow
            top_info_layout.addWidget(self.current_correct_rate_label)

            # メニューに戻るボタン
            back_to_menu_button = QPushButton("メニューに戻る")
            back_to_menu_button.clicked.connect(self.create_menu_widgets)
            back_to_menu_button.setStyleSheet("font-size: 18px;")
            top_info_layout.addWidget(back_to_menu_button)

            self.main_layout.addLayout(top_info_layout)

            # 進捗バー
            self.progress_bar = QProgressBar(self)
            self.progress_bar.setRange(0, len(self.questions))
            self.progress_bar.setValue(self.current_question_index)
            self.progress_bar.setStyleSheet("font-size: 16px;")
            self.main_layout.addWidget(self.progress_bar)

            # 問題文
            self.question_text_edit = QTextEdit()
            self.question_text_edit.setReadOnly(True)
            self.question_text_edit.setStyleSheet(f"font-size: {self.current_font_size}px; padding: 15px; color: #FFFFFF;") # White, larger padding
            self.main_layout.addWidget(self.question_text_edit)

            # 選択肢
            self.options_group = QButtonGroup(self)
            self.options_layout = QVBoxLayout()
            self.main_layout.addLayout(self.options_layout)

            display_question_content = ""

            # 問題文の最後の行から選択肢を抽出
            question_lines = q['question'].splitlines()
            # 各行の先頭・末尾の空白を除去
            question_lines = [line.strip() for line in question_lines]
            if question_lines:
                last_line = question_lines[-1]
                
                # N. パターンの出現回数を数える
                num_patterns = len(re.findall(r'[０-９]+\．|[0-9]+\.', last_line))

                if num_patterns == 1:
                    # 単一ステートメントの問題として扱う
                    display_question_content = "\n".join(question_lines[:-1]) # 最後の行を除外した問題文
                    if display_question_content: 
                        display_question_content += "\n" 
                    display_question_content += last_line.strip() # 最後の行の番号を除去せずそのまま追加

                    # 1から5までのラジオボタンを作成
                    for i in range(1, 6):
                        radio_button = QPushButton(str(i)) # New QPushButton
                        radio_button.setCheckable(True) # Make it checkable
                        radio_button.setStyleSheet("font-size: 22px; color: #FFFF00; padding: 10px;") # Yellow, larger font and padding
                        self.options_layout.addWidget(radio_button)
                        self.options_group.addButton(radio_button, i) # Value is 1-5
                    
                elif num_patterns > 1:
                    # 複数の選択肢が抽出された場合、通常通り処理
                    choices_raw = re.split(r'[０-９]+\．|[0-9]+\.', last_line)
                    actual_choices = [c.strip() for c in choices_raw if c.strip()]

                    for i, choice_text in enumerate(actual_choices):
                        radio_button = QPushButton(f"{i+1}．{choice_text}") # New QPushButton
                        radio_button.setCheckable(True) # Make it checkable
                        radio_button.setStyleSheet("font-size: 22px; color: #FFFF00; padding: 10px;") # Yellow, larger font and padding
                        self.options_layout.addWidget(radio_button)
                        self.options_group.addButton(radio_button, i + 1) # Value is 1-based index
                    
                    # 問題文から選択肢の行を除外して表示
                    display_question_content = "\n".join(question_lines[:-1]) if len(question_lines) > 1 else ""

                else:
                    # 選択肢が全く抽出されなかった場合 (num_patterns == 0)
                    no_choice_label = QLabel("この問題には選択肢がありません、または形式が特殊です。")
                    no_choice_label.setStyleSheet("color: orange; font-size: 20px;") # Larger font
                    self.options_layout.addWidget(no_choice_label)
                    self.submit_button = QPushButton("次の問題へ")
                    self.submit_button.clicked.connect(self.create_quiz_widgets)
                    self.main_layout.addWidget(self.submit_button)
                    display_question_content = "\n".join(question_lines) # 全ての問題文を表示

            # 最終的な問題文の表示
            self.question_text_edit.setText(display_question_content)

            # 回答ボタン
            self.submit_button = QPushButton("回答する")
            self.submit_button.clicked.connect(self.check_answer)
            self.submit_button.setStyleSheet("font-size: 22px;") # Larger font
            self.main_layout.addWidget(self.submit_button)

        else:
            self.show_results()

        # 問題が表示された時点で正答率を更新
        self.update_correct_rate_display()

    def update_correct_rate_display(self):
        # current_question_index は次に表示される問題のインデックスなので、
        # 完了した問題数は current_question_index となる
        completed_questions = self.current_question_index
        if completed_questions == 0:
            current_rate = 0.00
        else:
            current_rate = (self.correct_answers / completed_questions) * 100
        
        self.current_correct_rate_label.setText(f"現在の正答率: {current_rate:.2f}%")
        self.current_correct_rate_label.setStyleSheet(f"font-size: 20px; font-weight: bold; color: {{'#00FF00' if current_rate >= 80 else '#FFFF00' if current_rate >= 50 else '#FF0000'}}; ")


    def check_answer(self):
        selected_id = self.options_group.checkedId()
        if selected_id == -1:
            QMessageBox.warning(self, "警告", "回答を選択してください。")
            return
        
        user_answer = str(selected_id)
        q = self.questions[self.current_question_index]
        correct_answer = q['answer']
        
        is_correct = (user_answer == correct_answer)

        # 正解数を更新
        if is_correct:
            self.correct_answers += 1
            self.correct_player.stop()
            self.correct_player.play()
        else:
            # 間違えた問題をリストに追加
            self.wrong_questions.append(q)
            self.incorrect_player.stop()
            self.incorrect_player.play()

        # --- 視覚的なフィードバック ---
        self.question_text_edit.setReadOnly(True)
        self.submit_button.setEnabled(False)
        for button in self.options_group.buttons():
            button.setEnabled(False)

        user_button = self.options_group.checkedButton()
        correct_button = self.options_group.button(int(correct_answer))

        # 不正解の場合、ユーザーが選んだボタンを赤くする
        if not is_correct and user_button:
            user_button.setStyleSheet(user_button.styleSheet() + "background-color: #B22222;") # FireBrick

        # 正解のボタンを緑にする
        if correct_button:
            correct_button.setStyleSheet(correct_button.styleSheet() + "background-color: #2E8B57;") # SeaGreen

        # 結果と解説を表示する新しいレイアウト
        result_explanation_layout = QVBoxLayout()
        result_explanation_layout.setContentsMargins(0, 20, 0, 0) # 上部に余白

        result_label = QLabel("正解！" if is_correct else "不正解...")
        result_label.setAlignment(Qt.AlignCenter)
        result_label.setStyleSheet(f"font-size: 36px; font-weight: bold; color: {{'#00FF00' if is_correct else '#FF0000'}};") # Green/Red, larger
        result_explanation_layout.addWidget(result_label)

        answer_info_label = QLabel(f"正解: {correct_answer}\n\n解説:\n{q['explanation']}")
        answer_info_label.setWordWrap(True)
        answer_info_label.setStyleSheet("font-size: 20px; color: #FFFFFF;") # White, larger
        result_explanation_layout.addWidget(answer_info_label)

        # メインレイアウトに結果と解説のレイアウトを追加
        self.main_layout.addLayout(result_explanation_layout)

        # current_question_index は次の問題のインデックスになるので、ここでインクリメント
        self.current_question_index += 1

        next_button = QPushButton("次の問題へ")
        next_button.clicked.connect(self.create_quiz_widgets)
        next_button.setStyleSheet("font-size: 22px;") # Larger font
        self.main_layout.addWidget(next_button)

        # 正答率を更新（次の問題が表示される前に）
        self.update_correct_rate_display()

    def show_results(self):
        self.clear_layout(self.main_layout)

        header_label = QLabel("クイズ終了！")
        header_label.setAlignment(Qt.AlignCenter)
        header_label.setStyleSheet("font-size: 48px; font-weight: bold; color: #FF00FF;") # Magenta, larger
        self.main_layout.addWidget(header_label)

        total = len(self.questions)
        score_text = f"最終結果: {total}問中 {self.correct_answers}問正解"
        score_label = QLabel(score_text)
        score_label.setAlignment(Qt.AlignCenter)
        score_label.setStyleSheet("font-size: 24px; color: #f0f0f0;")
        self.main_layout.addWidget(score_label)

        if total > 0:
            percentage = (self.correct_answers / total) * 100
            percentage_text = f"正答率: {percentage:.2f}%"
            percentage_label = QLabel(percentage_text)
            percentage_label.setAlignment(Qt.AlignCenter)
            percentage_label.setStyleSheet(f"font-size: 24px; color: {{'#00FF00' if percentage >= 80 else '#FFFF00' if percentage >= 50 else '#FF0000'}}; ")
            self.main_layout.addWidget(percentage_label)

        # 間違えた問題に再挑戦ボタン
        if self.wrong_questions:
            retake_button = QPushButton("間違えた問題に再挑戦")
            retake_button.clicked.connect(self.retake_wrong_questions)
            retake_button.setStyleSheet("font-size: 22px; background-color: #FF8C00;") # Orange
            self.main_layout.addWidget(retake_button)

        back_to_menu_button = QPushButton("メニューに戻る")
        back_to_menu_button.clicked.connect(self.create_menu_widgets)
        back_to_menu_button.setStyleSheet("font-size: 22px;") # Larger font
        self.main_layout.addWidget(back_to_menu_button)

        exit_button = QPushButton("終了")
        exit_button.clicked.connect(self.close)
        exit_button.setStyleSheet("font-size: 22px;") # Larger font
        self.main_layout.addWidget(exit_button)

    def retake_wrong_questions(self):
        if not self.wrong_questions:
            QMessageBox.information(self, "情報", "間違えた問題はありませんでした！")
            self.create_menu_widgets() # 間違えた問題がなければメニューに戻る
            return
        
        # 新しいセッションとして間違えた問題に再挑戦
        self.questions = list(self.wrong_questions) # 間違えた問題リストをコピー
        random.shuffle(self.questions)
        self.current_question_index = 0
        self.correct_answers = 0
        self.wrong_questions = [] # 再挑戦セッションのためにリセット
        self.create_quiz_widgets()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    # アプリのメインウィンドウを作成する前に設定を読み込む
    # ダミーのウィンドウを作成して設定を読み込む
    temp_window = QMainWindow()
    settings = {}
    try:
        with open('settings.json', 'r') as f:
            settings = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        pass
    
    theme_to_apply = settings.get('theme', 'dark_blue.xml')
    apply_stylesheet(app, theme=theme_to_apply)

    window = QuizApp()
    window.show()
    sys.exit(app.exec_())
