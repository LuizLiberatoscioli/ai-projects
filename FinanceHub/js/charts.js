const Charts = {
    mainChart: null,
    investmentChart: null,

    init(transactions, investments) {
        const ctxMain = document.getElementById('mainChart').getContext('2d');
        this.mainChart = new Chart(ctxMain, {
            type: 'line',
            data: {
                labels: transactions.map(t => t.date),
                datasets: [{
                    label: 'Saldo Acumulado',
                    data: transactions.map((_, i) => transactions.slice(0, i + 1).reduce((acc, curr) => acc + curr.value, 0)),
                    borderColor: '#3498db',
                    tension: 0.3,
                    fill: true,
                    backgroundColor: 'rgba(52, 152, 219, 0.1)'
                }]
            },
            options: { responsive: true }
        });

        const ctxInv = document.getElementById('investmentChart').getContext('2d');
        this.investmentChart = new Chart(ctxInv, {
            type: 'doughnut',
            data: {
                labels: investments.map(i => i.name),
                datasets: [{
                    data: investments.map(i => i.quantity * i.avgPrice),
                    backgroundColor: ['#2ecc71', '#3498db', '#e74c3c', '#f1c40f']
                }]
            },
            options: { responsive: true }
        });
    },

    update(transactions, investments) {
        if (this.mainChart) {
            this.mainChart.data.labels = transactions.map(t => t.date);
            this.mainChart.data.datasets[0].data = transactions.map((_, i) => transactions.slice(0, i + 1).reduce((acc, curr) => acc + curr.value, 0));
            this.mainChart.update();
        }

        if (this.investmentChart) {
            this.investmentChart.data.labels = investments.map(i => i.name);
            this.investmentChart.data.datasets[0].data = investments.map(i => i.quantity * i.avgPrice);
            this.investmentChart.update();
        }
    }
};