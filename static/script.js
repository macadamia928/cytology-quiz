
document.addEventListener('DOMContentLoaded', () => {
    // --- DOM要素の取得 ---
    const screens = {
        menu: document.getElementById('menu-screen'),
        quiz: document.getElementById('quiz-screen'),
        result: document.getElementById('result-screen'),
    };

    const menuElements = {
        categorySelect: document.getElementById('category-select'),
        questionCountInput: document.getElementById('question-count'),
        startBtn: document.getElementById('start-quiz-btn'),
        retakeBtn: document.getElementById('retake-wrong-btn'),
    };

    const quizElements = {
        header: document.getElementById('quiz-header'),
        counter: document.getElementById('question-counter'),
        accuracy: document.getElementById('current-accuracy'),
        backToMenuBtn: document.getElementById('back-to-menu-btn'),
        progressBar: document.getElementById('progress-bar'),
        questionText: document.getElementById('question-text'),
        optionsContainer: document.getElementById('options-container'),
        feedbackContainer: document.getElementById('feedback-container'),
        feedbackText: document.getElementById('feedback-text'),
        explanationText: document.getElementById('explanation-text'),
        nextQuestionBtn: document.getElementById('next-question-btn'),
    };

    const resultElements = {
        scoreText: document.getElementById('score-text'),
        accuracyText: document.getElementById('accuracy-text'),
        restartBtn: document.getElementById('restart-quiz-btn'),
        retakeBtn: document.getElementById('retake-wrong-results-btn'),
    };

    const sounds = {
        correct: document.getElementById('correct-sound'),
        incorrect: document.getElementById('incorrect-sound'),
    };

    // --- グローバル変数 ---
    let allQuestions = [];
    let currentQuestionIndex = 0;
    let correctAnswers = 0;
    let wrongQuestions = [];
    let sessionWrongQuestions = [];

    // --- 初期化処理 ---
    function init() {
        loadCategories();
        addEventListeners();
        showScreen('menu');
    }

    // --- 画面切り替え ---
    function showScreen(screenName) {
        Object.values(screens).forEach(screen => screen.classList.remove('active'));
        screens[screenName].classList.add('active');
    }

    // --- イベントリスナー設定 ---
    function addEventListeners() {
        menuElements.startBtn.addEventListener('click', startQuiz);
        quizElements.nextQuestionBtn.addEventListener('click', showNextQuestion);
        quizElements.backToMenuBtn.addEventListener('click', goBackToMenu);
        resultElements.restartBtn.addEventListener('click', goBackToMenu);
        menuElements.retakeBtn.addEventListener('click', startRetakeQuiz);
        resultElements.retakeBtn.addEventListener('click', startRetakeQuiz);
    }

    // --- メニュー画面のロジック ---
    async function loadCategories() {
        try {
            const response = await fetch('/api/categories');
            const categories = await response.json();
            menuElements.categorySelect.innerHTML = '<option value="全て">全て</option>';
            categories.forEach(category => {
                const option = document.createElement('option');
                option.value = category;
                option.textContent = category;
                menuElements.categorySelect.appendChild(option);
            });
        } catch (error) {
            console.error('カテゴリの読み込みに失敗しました:', error);
            alert('カテゴリの読み込みに失敗しました。');
        }
    }

    // --- クイズ開始処理 ---
    async function startQuiz() {
        const category = menuElements.categorySelect.value;
        const num = menuElements.questionCountInput.value;

        try {
            const response = await fetch(`/api/questions?category=${encodeURIComponent(category)}&num=${num}`);
            if (!response.ok) throw new Error('問題の取得に失敗しました。');
            
            allQuestions = await response.json();
            if (allQuestions.length === 0) {
                alert('このカテゴリには問題がありません。');
                return;
            }

            currentQuestionIndex = 0;
            correctAnswers = 0;
            sessionWrongQuestions = [];
            showScreen('quiz');
            displayQuestion();
        } catch (error) {
            console.error('クイズの開始に失敗しました:', error);
            alert(error.message);
        }
    }

    function startRetakeQuiz() {
        if (wrongQuestions.length === 0) {
            alert('再挑戦する問題がありません。');
            return;
        }
        allQuestions = [...wrongQuestions]; // 間違えた問題のコピーでクイズを開始
        wrongQuestions = []; // 前のセッションのリストをクリア
        currentQuestionIndex = 0;
        correctAnswers = 0;
        sessionWrongQuestions = [];
        showScreen('quiz');
        displayQuestion();
    }

    // --- クイズ画面のロジック ---
    function displayQuestion() {
        // 前回のフィードバックを隠す
        quizElements.feedbackContainer.style.display = 'none';
        quizElements.optionsContainer.innerHTML = '';

        const q = allQuestions[currentQuestionIndex];
        
        // ヘッダー情報更新
        quizElements.counter.textContent = `問題 ${currentQuestionIndex + 1} / ${allQuestions.length}`;
        updateAccuracyDisplay();
        quizElements.progressBar.style.width = `${((currentQuestionIndex) / allQuestions.length) * 100}%`;

        // 問題文と選択肢の解析
        const questionLines = q.question.split('\n').map(line => line.trim());
        let choices = [];
        let questionContent = q.question;

        // 選択肢行を特定するロジック (PyQt版を参考に)
        const lastLine = questionLines[questionLines.length - 1];
        const choicePattern = /[０-９]+．|[0-9]+\./;
        const numPatterns = (lastLine.match(new RegExp(choicePattern, 'g')) || []).length;

        if (numPatterns > 1) { // 複数の選択肢が1行に含まれるパターン
            questionContent = questionLines.slice(0, -1).join('\n');
            choices = lastLine.split(choicePattern).filter(c => c.trim()).map(c => c.trim());
        } else if (numPatterns === 1) { // 選択肢が1つだけの問題 or 選択肢が5個の特殊形式
            questionContent = q.question;
            choices = ["1", "2", "3", "4", "5"]; // 固定で1-5の選択肢
        } else { // 選択肢がないパターン
            questionContent = q.question;
            choices = [];
        }

        quizElements.questionText.textContent = questionContent;

        // 選択肢ボタンを作成
        if (choices.length > 0) {
            choices.forEach((choiceText, index) => {
                const button = document.createElement('button');
                button.className = 'option-btn';
                button.dataset.answerId = index + 1;
                button.textContent = choiceText.length > 2 ? `${index + 1}. ${choiceText}` : choiceText;
                button.addEventListener('click', () => checkAnswer(index + 1));
                quizElements.optionsContainer.appendChild(button);
            });
        } else {
            // 選択肢がない場合の処理
            const noChoiceLabel = document.createElement('p');
            noChoiceLabel.textContent = 'この問題には選択肢がありません。解説を読んで次に進んでください。';
            quizElements.optionsContainer.appendChild(noChoiceLabel);

            // 解説と「次へ」ボタンを表示
            quizElements.explanationText.textContent = q.explanation;
            quizElements.feedbackText.textContent = '情報';
            quizElements.feedbackText.className = ''; // 色をリセット
            quizElements.feedbackContainer.style.display = 'block';
        }
    }

    function checkAnswer(userAnswerId) {
        const q = allQuestions[currentQuestionIndex];
        const correctAnswerId = parseInt(q.answer, 10);
        const isCorrect = userAnswerId === correctAnswerId;

        // 全てのボタンを無効化
        const optionButtons = quizElements.optionsContainer.querySelectorAll('.option-btn');
        optionButtons.forEach(btn => {
            btn.disabled = true;
            const btnAnswerId = parseInt(btn.dataset.answerId, 10);
            if (btnAnswerId === correctAnswerId) {
                btn.classList.add('correct'); // 正解を緑に
            }
            if (btnAnswerId === userAnswerId && !isCorrect) {
                btn.classList.add('incorrect'); // ユーザーの間違いを赤に
            }
        });

        if (isCorrect) {
            correctAnswers++;
            quizElements.feedbackText.textContent = '正解！';
            quizElements.feedbackText.className = 'correct';
            sounds.correct.play();
        } else {
            sessionWrongQuestions.push(q);
            quizElements.feedbackText.textContent = '不正解...';
            quizElements.feedbackText.className = 'incorrect';
            sounds.incorrect.play();
        }

        quizElements.explanationText.textContent = `正解: ${q.answer}\n\n${q.explanation}`;
        quizElements.feedbackContainer.style.display = 'block';
        updateAccuracyDisplay();
    }

    function showNextQuestion() {
        currentQuestionIndex++;
        if (currentQuestionIndex < allQuestions.length) {
            displayQuestion();
        } else {
            showResults();
        }
    }

    function updateAccuracyDisplay() {
        const accuracy = currentQuestionIndex > 0 ? (correctAnswers / currentQuestionIndex) * 100 : 0;
        quizElements.accuracy.textContent = `正答率: ${accuracy.toFixed(2)}%`;
    }

    // --- 結果画面のロジック ---
    function showResults() {
        wrongQuestions = [...new Set([...wrongQuestions, ...sessionWrongQuestions])]; // 間違えた問題をマージ

        showScreen('result');
        const total = allQuestions.length;
        const accuracy = total > 0 ? (correctAnswers / total) * 100 : 0;

        resultElements.scoreText.textContent = `最終結果: ${total}問中 ${correctAnswers}問正解`;
        resultElements.accuracyText.textContent = `正答率: ${accuracy.toFixed(2)}%`;

        quizElements.progressBar.style.width = '100%';

        if (wrongQuestions.length > 0) {
            resultElements.retakeBtn.style.display = 'block';
        } else {
            resultElements.retakeBtn.style.display = 'none';
        }
    }

    // --- メニューに戻る処理 ---
    function goBackToMenu() {
        if (wrongQuestions.length > 0) {
            menuElements.retakeBtn.style.display = 'block';
        } else {
            menuElements.retakeBtn.style.display = 'none';
        }
        showScreen('menu');
    }

    // --- アプリケーション開始 ---
    init();
});
