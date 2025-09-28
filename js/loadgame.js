// Get DOM elements
const canvas = document.getElementById('gameCanvas');
const ctx = canvas.getContext('2d');
const answerInput = document.getElementById('answerInput');
const questionDisplay = document.getElementById('questionDisplay');
const timerDisplay = document.getElementById('timerDisplay');

// Game variables
let gameSpeed = 4;
let obstacleX = canvas.width;
const obstacleY = canvas.height - 60;
const obstacleWidth = 50;
const obstacleHeight = 50;

// Character properties
const charX = 50;
let charY = canvas.height - 60; // ground level (assuming char height = 50)
const charWidth = 50;
let charHeight = 50;
let isJumping = false;
let jumpSpeed = 0;
const gravity = 0.5;
const jumpStrength = -12;
let isSliding = false;

// Question & timer variables
let currentQuestion = {};
let timeLeft = 30;
let timerInterval;

function fetchQuestion() {
    return fetch('/get_question1')
      .then(response => response.json());
  }

  // The rest of your code remains similar.
  // For example, loadQuestion() now uses the real endpoint:
function loadQuestion() {
    fetchQuestion().then(q => {
      // Set the current question and update the display.
      currentQuestion = q;
      questionDisplay.innerText = q.question_text;
      startTimer();
    }).catch(err => {
      console.error("Error fetching question:", err);
      questionDisplay.innerText = "Error loading question.";
    });
  }

// Start the countdown timer for the current question.
function startTimer() {
  timeLeft = 30;
  timerDisplay.innerText = "Time: " + timeLeft;
  timerInterval = setInterval(() => {
    timeLeft--;
    timerDisplay.innerText = "Time: " + timeLeft;
    if (timeLeft <= 0) {
      clearInterval(timerInterval);
      gameOver("Time's up! Game Over!");
    }
  }, 1000);
}

function gameOver(message) {
  alert(message);
  // For prototype purposes, simply reload the page.
  window.location.reload();
}

// Load a new question and restart the timer.
function loadQuestion() {
  fetchQuestion().then(q => {
    currentQuestion = q;
    questionDisplay.innerText = q.question_text;
    startTimer();
  });
}

// Game loop: update and render
function update() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  // Draw ground
  ctx.fillStyle = "#654321";
  ctx.fillRect(0, canvas.height - 10, canvas.width, 10);

  // Draw character (blue rectangle)
  ctx.fillStyle = "blue";
  ctx.fillRect(charX, charY, charWidth, charHeight);

  // Draw obstacle (red rectangle)
  ctx.fillStyle = "red";
  ctx.fillRect(obstacleX, obstacleY, obstacleWidth, obstacleHeight);

  // Move obstacle to the left; reset when it leaves canvas.
  obstacleX -= gameSpeed;
  if (obstacleX + obstacleWidth < 0) {
    obstacleX = canvas.width;
  }

  // Update jumping logic
  if (isJumping) {
    charY += jumpSpeed;
    jumpSpeed += gravity;
    if (charY >= canvas.height - charHeight) {
      charY = canvas.height - charHeight;
      isJumping = false;
      jumpSpeed = 0;
    }
  }

  // (Optional) Update sliding logic here if needed.

  // Simple collision detection between obstacle and character.
  if (
    obstacleX < charX + charWidth &&
    obstacleX + obstacleWidth > charX &&
    obstacleY < charY + charHeight &&
    obstacleY + obstacleHeight > charY
  ) {
    gameOver("You were hit by an obstacle!");
  }

  requestAnimationFrame(update);
}

// Handle answer input when the user presses Enter.
answerInput.addEventListener('keydown', function(event) {
  if (event.key === 'Enter') {
    const userAnswer = answerInput.value.trim();
    answerInput.value = '';  // Clear input
    clearInterval(timerInterval);  // Stop the timer
    if (userAnswer === currentQuestion.correct_answer) {
      // Correct answer: decide whether to jump or slide.
      // For this prototype, we'll trigger a jump if the question ID is odd, slide if even.
      if (currentQuestion.id % 2 === 0) {
        // Slide: simulate by reducing character height temporarily.
        isSliding = true;
        charHeight = 30;  // Lower height to simulate sliding.
        setTimeout(() => {
          charHeight = 50;
          isSliding = false;
        }, 1000);
      } else {
        // Jump: if not already jumping, trigger a jump.
        if (!isJumping) {
          isJumping = true;
          jumpSpeed = jumpStrength;
        }
      }
      // Load the next question and restart timer.
      loadQuestion();
    } else {
      gameOver("Incorrect answer! Game Over!");
    }
  }
});

// Initialize the game.
loadQuestion();
update();