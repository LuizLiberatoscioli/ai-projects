const mainMenu = document.getElementById('main-menu');
const gameArea = document.getElementById('game-area');
const modeTitle = document.getElementById('mode-title');
const btnSingle = document.getElementById('btn-single');
const btnTwo = document.getElementById('btn-two');
const restartBtn = document.getElementById('restart-btn');
const backMenuBtn = document.getElementById('back-menu-btn');

const cells = document.querySelectorAll('.cell');
const turnDisplay = document.getElementById('turn-display');
const statusMsg = document.getElementById('status-msg');
const xScoreDisplay = document.getElementById('x-score');
const oScoreDisplay = document.getElementById('o-score');
const drawsDisplay = document.getElementById('draws-score');

let currentPlayer = 'X';
let gameState = ["", "", "", "", "", "", "", "", ""];
let gameActive = false;
let scores = { X: 0, O: 0, draws: 0 };
let gameMode = 'twoPlayers'; // 'single' or 'twoPlayers'
let computerMoveTimer;

const winningConditions = [
    [0, 1, 2], [3, 4, 5], [6, 7, 8], // Linhas
    [0, 3, 6], [1, 4, 7], [2, 5, 8], // Colunas
    [0, 4, 8], [2, 4, 6]             // Diagonais
];

// Inicializar Modos de Jogo
btnSingle.addEventListener('click', () => startGame('single'));
btnTwo.addEventListener('click', () => startGame('twoPlayers'));

function startGame(mode) {
    gameMode = mode;
    mainMenu.classList.add('hidden');
    gameArea.classList.remove('hidden');
    
    if (mode === 'single') {
        modeTitle.textContent = "Jogador Único";
    } else {
        modeTitle.textContent = "Dois Jogadores";
    }

    resetScores();
    restartGame();
}

function resetScores() {
    scores = { X: 0, O: 0, draws: 0 };
    updateScoreboard();
}

function updateScoreboard() {
    xScoreDisplay.textContent = scores.X;
    oScoreDisplay.textContent = scores.O;
    drawsDisplay.textContent = scores.draws;
}

function restartGame() {
    clearTimeout(computerMoveTimer);
    gameState = ["", "", "", "", "", "", "", "", ""];
    gameActive = true;
    currentPlayer = 'X';
    statusMsg.textContent = "Clique em uma célula para começar!";
    statusMsg.style.color = 'var(--text-main)';
    turnDisplay.innerHTML = `Turno: <span class="x-turn">X</span>`;
    
    cells.forEach(cell => {
        cell.textContent = "";
        cell.classList.remove('x', 'o', 'winner');
    });
}

function handleCellClick(e) {
    const clickedCell = e.target;
    const index = parseInt(clickedCell.getAttribute('data-index'));

    if (gameState[index] !== "" || !gameActive ||
        (gameMode === 'single' && currentPlayer === 'O')) return;

    makeMove(clickedCell, index);
}

function makeMove(cell, index) {
    gameState[index] = currentPlayer;
    cell.textContent = currentPlayer;
    cell.classList.add(currentPlayer.toLowerCase());

    if (checkResult()) {
        return; // Resultado já tratado dentro de checkResult
    }

    currentPlayer = currentPlayer === 'X' ? 'O' : 'X';
    turnDisplay.innerHTML = `Turno: <span class="${currentPlayer.toLowerCase()}-turn">${currentPlayer}</span>`;

    if (gameMode === 'single' && currentPlayer === 'O') {
        computerMoveTimer = setTimeout(computerMove, 500);
    }
}

function computerMove() {
    if (!gameActive) return;

    let availableIndices = [];
    gameState.forEach((val, index) => {
        if (val === "") availableIndices.push(index);
    });

    if (availableIndices.length > 0) {
        const randomIndex = Math.floor(Math.random() * availableIndices.length);
        const chosenIndex = availableIndices[randomIndex];
        
        // Encontra a célula correspondente para atualizar visualmente
        const targetCell = cells[chosenIndex];
        makeMove(targetCell, chosenIndex);
    }
}

function checkResult() {
    let roundWon = false;
    let winningCombo = [];

    for (let i = 0; i < winningConditions.length; i++) {
        const [a, b, c] = winningConditions[i];
        if (gameState[a] && gameState[a] === gameState[b] && gameState[a] === gameState[c]) {
            roundWon = true;
            winningCombo = [a, b, c];
            break;
        }
    }

    if (roundWon) {
        statusMsg.textContent = `Jogador ${currentPlayer} Venceu!`;
        statusMsg.style.color = currentPlayer === 'X' ? 'var(--x-color)' : 'var(--o-color)';
        
        winningCombo.forEach(index => {
            cells[index].classList.add('winner');
        });

        scores[currentPlayer]++;
        updateScoreboard();
        gameActive = false;
        return true;
    }

    if (!gameState.includes("")) {
        statusMsg.textContent = "Empate!";
        statusMsg.style.color = 'var(--text-main)';
        scores.draws++;
        updateScoreboard();
        gameActive = false;
        return true;
    }

    return false;
}

restartBtn.addEventListener('click', restartGame);
backMenuBtn.addEventListener('click', () => {
    clearTimeout(computerMoveTimer);
    gameActive = false;
    gameArea.classList.add('hidden');
    mainMenu.classList.remove('hidden');
});

cells.forEach(cell => cell.addEventListener('click', handleCellClick));
