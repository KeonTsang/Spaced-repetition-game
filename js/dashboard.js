document.addEventListener('DOMContentLoaded', () => {
    const totalAnsweredEl = document.getElementById('total-answered');
    const questionListEl = document.getElementById('questionList');
    const refreshBtn = document.getElementById('refreshBtn');
    const ctx = document.getElementById('leitnerChart').getContext('2d');
  
    let leitnerChart;
  
    //function to call the backend API and fetch user progress data
    async function fetchProgressData() {
      try {
        const response = await fetch('/api/leitner_progress', {
          method: 'GET',
          credentials: 'include', 
          headers: {
            'Content-Type': 'application/json'
          }
        });
  
        if (!response.ok) {
          throw new Error(`Network response was not ok: ${response.statusText}`);
        }
  
        return await response.json();
      } catch (error) {
        console.error('Error fetching user progress:', error);
        return null;
      }
    }
  
    //  update the dashboard with the latest user progress data
    async function updateDashboard() {
      const data = await fetchProgressData();
      if (!data) {
        console.error("No data received from the API.");
        return;
      }
  
      // Update the total answered count
      totalAnsweredEl.textContent = data.totalAnswered;
  
      // calc counts for each leitner box
      const boxCounts = { 1: 0, 2: 0, 3: 0 };
      data.progress.forEach(item => {
        if (boxCounts.hasOwnProperty(item.leitner_box)) {
          boxCounts[item.leitner_box]++;
        }
      });
  
      //update pie chart
      updateChart(boxCounts);
  
      //update the list of due questions
      questionListEl.innerHTML = '';
      data.progress
        .filter(item => item.due)
        .forEach(item => {
          const li = document.createElement('li');
          li.textContent = item.question_text;
          questionListEl.appendChild(li);
        });
    }
  
    // Function to create or update pie chart
    function updateChart(boxCounts) {
      const chartData = {
        labels: ['Box 1', 'Box 2', 'Box 3'],
        datasets: [{
          data: [boxCounts[1], boxCounts[2], boxCounts[3]],
          backgroundColor: ['#ff9800', '#8bc34a', '#03a9f4']
        }]
      };
  
      if (leitnerChart) {
        leitnerChart.data.datasets[0].data = chartData.datasets[0].data;
        leitnerChart.update();
      } else {
        leitnerChart = new Chart(ctx, {
          type: 'pie',
          data: chartData,
          options: {
            responsive: true,
            plugins: {
              legend: {
                position: 'bottom'
              },
              title: {
                display: true,
                text: 'Leitner Box Distribution'
              }
            }
          }
        });
      }
    }
  
    // Refresh
    refreshBtn.addEventListener('click', updateDashboard);
  
    // load at start
    updateDashboard();
  });