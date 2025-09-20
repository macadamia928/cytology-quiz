import csv
import os
import time
import random
import sys

# --- 設定 ---
QUIZ_FILE_NAME = '過去問.txt'
# -------------

# --- デザイン ---
# ANSIエスケープコードによる色定義
class Colors:
    RESET = '\033[0m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    
    BLACK = '\033[30m'
    RED = '\033[31m'
    GREEN = '\033[32m'
    YELLOW = '\033[33m'
    BLUE = '\033[34m'
    MAGENTA = '\033[35m'
    CYAN = '\033[36m'
    WHITE = '\033[37m'

    BG_BLACK = '\033[40m'
    BG_RED = '\033[41m'
    BG_GREEN = '\033[42m'
    BG_YELLOW = '\033[43m'
    BG_BLUE = '\033[44m'
    BG_MAGENTA = '\033[45m'
    BG_CYAN = '\033[46m'
    BG_WHITE = '\033[47m'

# ----------------

def clear_screen():
    """画面をクリアする"""
    os.system('cls' if os.name == 'nt' else 'clear')

def load_questions(filename):
    """クイズファイルを読み込む"""
    if not os.path.exists(filename):
        print(f"{Colors.RED}エラー: クイズファイル '{filename}' が見つかりません。{Colors.RESET}")
        print("このスクリプトと同じフォルダにファイルがあるか確認してください。")
        return None
    
    questions = []
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            first_line = f.readline()
            if '問題番号' not in first_line:
                f.seek(0)

            reader = csv.reader(f, delimiter='\t')
            for row in reader:
                if len(row) >= 7:
                    questions.append({
                        'number': row[0],
                        'year': row[1],
                        'category': row[2],
                        'question': row[4].strip('"') ,
                        'explanation': row[5].strip('"') ,
                        'answer': row[6]
                    })
    except Exception as e:
        print(f"{Colors.RED}ファイルの読み込み中にエラーが発生しました: {e}{Colors.RESET}")
        return None
        
    return questions

def print_question_box(q, current_idx, total):
    """整形された問題ボックスを表示する (シンプル版)"""
    header = f"【問題 {current_idx + 1}/{total}】  (年度: {q['year']} | 分野: {q['category']})"
    print(f"{Colors.CYAN}{Colors.BOLD}{header}{Colors.RESET}")
    separator_line = "─" * 70
    print(f"{Colors.CYAN}{separator_line}{Colors.RESET}")
    print("")

    question_lines = q['question'].splitlines()
    
    if question_lines:
        # Print first line (question) in WHITE
        print(f"{Colors.WHITE}{question_lines[0]}{Colors.RESET}")
        print() # Add a blank line for spacing

        # Print lines 2 to 6 (choices) in YELLOW
        # This loop will run for lines 1 to 5 in the 0-indexed array
        for i, line in enumerate(question_lines[1:6]): 
            print(f"{Colors.YELLOW}{line}{Colors.RESET}")
        
        # If there are 7 or more lines, apply the special formatting
        if len(question_lines) >= 7:
            print() # Blank line between 6th and 7th
            # Print 7th line and subsequent lines in WHITE
            for line in question_lines[6:]:
                print(f"{Colors.WHITE}{line}{Colors.RESET}")

    print() # Add a blank line after the question text, before the separator
    print("-" * 50)

def run_quiz(questions):
    """クイズ実行のメインロジック"""
    total_questions = len(questions)
    correct_answers = 0
    wrong_questions = []

    for i, q in enumerate(questions):
        clear_screen()
        print_question_box(q, i, total_questions)
        print() # 視認性向上のための空白行

        while True:
            user_answer = input(f"{Colors.BOLD}あなたの回答 (番号) を入力してください (qで終了): {Colors.RESET}")
            if user_answer.lower() == 'q':
                print("クイズを終了します。")
                return correct_answers, total_questions, wrong_questions, True
            if user_answer.isdigit():
                break
            else:
                print(f"{Colors.RED}番号で入力してください。{Colors.RESET}")

        correct_answer_num = q['answer']

        clear_screen()
        print_question_box(q, i, total_questions)
        
        print(f"あなたの回答: {user_answer}")
        print(f"正解: {correct_answer_num}")
        print("-" * 50)

        if user_answer == correct_answer_num:
            print(f"{Colors.BOLD}{Colors.GREEN}▶ 正解！{Colors.RESET}\n")
            correct_answers += 1
        else:
            print(f"{Colors.BOLD}{Colors.RED}▶ 不正解。{Colors.RESET}\n")
            wrong_questions.append(q)
        
        print(f"{Colors.CYAN}▼ 解説{Colors.RESET}")
        print(f"{Colors.WHITE}{q['explanation']}{Colors.RESET}")
        print("-" * 50)
        
        if i < total_questions - 1:
            input("\nEnterキーを押すと次の問題に進みます...")

    input("\nクイズは以上です。Enterキーを押すと結果を表示します...")
    return correct_answers, total_questions, wrong_questions, False

def show_results(correct, total):
    """結果を表示する"""
    clear_screen()
    title = "クイズ終了！"
    print(f"{Colors.BOLD}{Colors.MAGENTA}{title}{Colors.RESET}")
    print(f"{Colors.MAGENTA}{'─' * 25}{Colors.RESET}")
    print("\n")
    print(f"最終結果: {Colors.BOLD}{total}問中 {correct}問正解{Colors.RESET}")
    
    if total > 0:
        percentage = (correct / total) * 100
        color = Colors.GREEN if percentage >= 80 else Colors.YELLOW if percentage >= 50 else Colors.RED
        print(f"正答率: {color}{Colors.BOLD}{percentage:.2f}%{Colors.RESET}")
    else:
        print("正答率: 0.00%")
    print("\nお疲れ様でした！")
    print("\n")

def get_number_of_questions(max_questions):
    """ユーザーに出題数を尋ねる"""
    while True:
        try:
            num_str = input(f"{Colors.BOLD}何問挑戦しますか？ (1〜{max_questions}, enterで全て): {Colors.RESET}")
            if not num_str:
                return max_questions
            num = int(num_str)
            if 1 <= num <= max_questions:
                return num
            else:
                print(f"{Colors.RED}1から{max_questions}の間で入力してください。{Colors.RESET}")
        except ValueError:
            print(f"{Colors.RED}数字で入力してください。{Colors.RESET}")

def display_menu():
    """メインメニューを表示する"""
    clear_screen()
    title = "クイズメニュー"
    print(f"{Colors.BOLD}{Colors.CYAN}{title}{Colors.RESET}")
    print(f"{Colors.CYAN}{'─' * 25}{Colors.RESET}")
    print("\n")
    print(f"  {Colors.BOLD}1.{Colors.RESET} 全てのの問題から挑戦")
    print(f"  {Colors.BOLD}2.{Colors.RESET} 分野別に挑戦")
    print(f"  {Colors.BOLD}3.{Colors.RESET} 終了")
    print("\n")
    while True:
        choice = input(f"{Colors.BOLD}メニューを選択してください (1-3): {Colors.RESET}")
        if choice in ['1', '2', '3']:
            return choice
        else:
            print(f"{Colors.RED}1から3を入力してください。{Colors.RESET}")

def display_category_menu(categories):
    """分野選択メニューを表示し、選択された分野を返す"""
    clear_screen()
    print(f"{Colors.BOLD}{Colors.CYAN}分野を選択してください{Colors.RESET}")
    print(f"{Colors.CYAN}{'─' * 30}{Colors.RESET}\n")
    for i, category in enumerate(categories):
        print(f"  {Colors.BOLD}{i + 1}.{Colors.RESET} {category}")
    print(f"\n  {Colors.BOLD}0.{Colors.RESET} メニューに戻る")
    print("\n")
    
    while True:
        try:
            choice_str = input(f"{Colors.BOLD}挑戦したい分野の番号を入力してください: {Colors.RESET}")
            choice = int(choice_str)
            if 0 <= choice <= len(categories):
                if choice == 0:
                    return None # Go back
                else:
                    return categories[choice - 1]
            else:
                print(f"{Colors.RED}0から{len(categories)}の間で入力してください。{Colors.RESET}")
        except ValueError:
            print(f"{Colors.RED}数字で入力してください。{Colors.RESET}")

def start_quiz_session(questions):
    """クイズセッションを開始する（問題数選択、実行、再挑戦）"""
    if not questions:
        print(f"{Colors.YELLOW}このカテゴリには問題がありません。{Colors.RESET}")
        time.sleep(2)
        return

    random.shuffle(questions)
    
    num_to_ask = get_number_of_questions(len(questions))
    questions_to_ask = questions[:num_to_ask]
    
    correct, total, wrong_questions, interrupted = run_quiz(questions_to_ask)

    if interrupted:
        return

    show_results(correct, total)

    if wrong_questions:
        while True:
            retry = input(f"{Colors.BOLD}間違えた問題に再挑戦しますか？ (y/n): {Colors.RESET}").lower()
            if retry in ['y', 'n']:
                break
            else:
                print(f"{Colors.RED}'y' または 'n' を入力してください。{Colors.RESET}")
        
        if retry == 'y':
            random.shuffle(wrong_questions)
            correct_retry, total_retry, _, interrupted_retry = run_quiz(wrong_questions)
            if not interrupted_retry:
                show_results(correct_retry, total_retry)
            input("Enterキーを押すとメニューに戻ります...")
        else:
            input("Enterキーを押すとメニューに戻ります...")
    else:
        input("Enterキーを押すとメニューに戻ります...")

def main():
    """メイン関数"""
    if os.name == 'nt':
        os.system('')

    all_questions = load_questions(QUIZ_FILE_NAME)
    
    if not all_questions:
        return

    while True:
        choice = display_menu()

        if choice == '1':
            start_quiz_session(list(all_questions))
        
        elif choice == '2':
            categories = sorted(list(set(q['category'] for q in all_questions)))
            chosen_category = display_category_menu(categories)
            
            if chosen_category:
                category_questions = [q for q in all_questions if q['category'] == chosen_category]
                start_quiz_session(category_questions)

        elif choice == '3':
            print("プログラムを終了します。お疲れ様でした！")
            sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nクイズが中断されました。終了します。")
        sys.exit(0)