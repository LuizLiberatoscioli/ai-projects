const Storage = {
    saveTransactions(transactions) {
        localStorage.setItem('fh_transactions', JSON.stringify(transactions));
    },
    getTransactions() {
        const data = localStorage.getItem('fh_transactions');
        return data ? JSON.parse(data) : [
            { id: 1, date: '2023-10-01', description: 'Salário Mensal', category: 'Trabalho', value: 5000 },
            { id: 2, date: '2023-10-02', description: 'Aluguel', category: 'Moradia', value: -1200 },
            { id: 3, date: '2023-10-05', description: 'Supermercado', category: 'Alimentação', value: -400 }
        ];
    },
    saveInvestments(investments) {
        localStorage.setItem('fh_investments', JSON.stringify(investments));
    },
    getInvestments() {
        const data = localStorage.getItem('fh_investments');
        return data ? JSON.parse(data) : [
            { name: 'Ações Apple', ticker: 'AAPL', quantity: 10, avgPrice: 150 },
            { name: 'Bitcoin', ticker: 'BTC', quantity: 0.5, avgPrice: 30000 }
        ];
    }
};