import os
import csv
import random
import traceback
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Optional

# --- 設定 ---
QUIZ_FILE_NAME = '過去問.txt'
# -------------

def load_questions(filename):
    """クイズファイルを読み込む"""
    if not os.path.exists(filename):
        # ファイルが存在しない場合は、具体的なエラーを発生させる
        raise FileNotFoundError(f"クイズファイルが見つかりません: '{filename}'")
    
    questions = []
    with open(filename, 'r', encoding='utf-8') as f:
        # ヘッダー行をスキップ
        next(f, None)
        reader = csv.reader(f, delimiter='\t')
        for i, row in enumerate(reader, 1): # 1から始まる行番号
            if len(row) < 7:
                print(f"警告: {i}行目のカラムが不足しています。スキップします。Row: {row}")
                continue
            questions.append({
                'number': row[0],
                'year': row[1],
                'category': row[2],
                'question': row[4].strip('"'),
                'explanation': row[5].strip('"'),
                'answer': row[6]
            })
    return questions

# --- APIモデル定義 ---
class Question(BaseModel):
    number: str
    year: str
    category: str
    question: str
    explanation: str
    answer: str

# --- グローバル変数 ---
all_questions: List[Question] = []
loading_error: Optional[Exception] = None
loading_error_traceback: str = ""

# --- FastAPIアプリの初期化 ---
app = FastAPI()

@app.on_event("startup")
def startup_event():
    """アプリ起動時にクイズデータを読み込む"""
    global all_questions, loading_error, loading_error_traceback
    try:
        all_questions = load_questions(QUIZ_FILE_NAME)
        if not all_questions:
            raise RuntimeError(f"クイズファイル '{QUIZ_FILE_NAME}' から問題が一件も読み込めませんでした。ファイルが空か、形式が正しくない可能性があります。")
    except Exception as e:
        loading_error = e
        loading_error_traceback = traceback.format_exc()

# 'static' ディレクトリを静的ファイルとしてマウント
app.mount("/static", StaticFiles(directory="static"), name="static")

# --- APIエンドポイント ---

@app.get("/", response_class=HTMLResponse)
async def read_root():
    """フロントエンドのHTMLファイルを返すか、エラーを表示する"""
    if loading_error:
        error_html = f"""
        <html>
            <head><title>Application Error</title></head>
            <body style="font-family: sans-serif; background-color: #1e1e1e; color: #d4d4d4; padding: 2em;">
                <h1>アプリケーションの起動に失敗しました</h1>
                <p>クイズデータの読み込み中にエラーが発生しました。以下の詳細を確認してください。</p>
                <h3 style="color: #ff6b6b;">エラーメッセージ:</h3>
                <pre style="background-color: #2a2a2a; padding: 1em; border-radius: 5px; white-space: pre-wrap;">{loading_error}</pre>
                <h3 style="color: #ff6b6b;">エラーの詳細:</h3>
                <pre style="background-color: #2a2a2a; padding: 1em; border-radius: 5px; white-space: pre-wrap;">{loading_error_traceback}</pre>
            </body>
        </html>
        """
        return HTMLResponse(content=error_html, status_code=500)
    
    return FileResponse('templates/index.html')

@app.get("/api/categories", response_model=List[str])
def get_categories():
    """全てのカテゴリのリストを返す"""
    if loading_error:
        raise HTTPException(status_code=500, detail=f"アプリが初期化されていません: {loading_error}")
    categories = sorted(list(set(q['category'] for q in all_questions if q['category'] != "出題範囲")))
    return categories

@app.get("/api/questions", response_model=List[Question])
def get_questions(category: Optional[str] = None, num: Optional[int] = None):
    """
    クイズの問題リストを返す
    - category: 指定された場合、そのカテゴリの問題のみを返す
    - num: 指定された場合、その数だけランダムに問題を返す
    """
    if loading_error:
        raise HTTPException(status_code=500, detail=f"アプリが初期化されていません: {loading_error}")

    questions_pool = all_questions
    
    if category and category != "全て":
        questions_pool = [q for q in all_questions if q['category'] == category]

    if not questions_pool:
        raise HTTPException(status_code=404, detail="指定されたカテゴリの問題が見つかりません。" )

    random.shuffle(questions_pool)
    
    if num and num > 0:
        return questions_pool[:num]
    
    return questions_pool