document.addEventListener('DOMContentLoaded', () => {
    const transactionBody = document.getElementById('transaction-body');
    const addBtn = document.getElementById('add-transaction-btn');
    const transDesc = document.getElementById('trans-desc');
    const transCat = document.getElementById('trans-category');
    const transVal = document.getElementById('trans-value');

    // Stats elements
    const totalWealthEl = document.getElementById('total-wealth');
    const totalIncomeEl = document.getElementById('total-income');
    const totalExpenseEl = document.getElementById('total-expense');
    const balanceEl = document.getElementById('available-balance');

    let transactions = Storage.getTransactions();
    let investments = Storage.getInvestments();

    function updateUI() {
        // Update Stats
        const income = transactions.filter(t => t.value > 0).reduce((acc, t) => acc + t.value, 0);
        const expense = transactions.filter(t => t.value < 0).reduce((acc, t) => acc + t.value, 0);
        const balance = income + expense;

        totalIncomeEl.textContent = `R$ ${income.toFixed(2)}`;
        totalExpenseEl.textContent = `R$ ${expense.toFixed(2)}`;
        balanceEl.textContent = `R$ ${balance.toFixed(2)}`;
        totalWealthEl.textContent = `R$ ${(balance + (investments.reduce((acc, inv) => acc + (inv.quantity * inv.avgPrice), 0))).toFixed(2)}`;

        // Update Table
        transactionBody.innerHTML = '';
        transactions.forEach(t => {
            const tr = document.createElement('tr');
            tr.innerHTML = `
                <td>${t.date}</td>
                <td>${t.description}</td>
                <td>${t.category}</td>
                <td>R$ ${t.value.toFixed(2)} <button class="btn-danger" onclick="deleteTransaction(${t.id})">x</button></td>
            `;
            transactionBody.appendChild(tr);
        });

        // Update Charts
        Charts.update(transactions, investments);
    }

    function deleteTransaction(id) {
        transactions = transactions.filter(t => t.id !== id);
        Storage.saveTransactions(transactions);
        updateUI();
    }

    addBtn.addEventListener('click', () => {
        const desc = transDesc.value;
        const cat = transCat.value;
        const val = parseFloat(transVal.value);

        if (desc && !isNaN(val)) {
            const newTrans = {
                id: Date.now(),
                date: new Date().toISOString().split('T')[0],
                description: desc,
                category: cat,
                value: val
            };
            transactions.push(newTrans);
            Storage.saveTransactions(transactions);
            updateUI();

            // Clear form
            transDesc.value = '';
            transVal.value = '';
        }
    });

    // Initial Load
    Charts.init(transactions, investments);
    updateUI();

    // Global scope for delete function
    window.deleteTransaction = deleteTransaction;
});