document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('shoppayment_form');
    
    if (form) {
        form.addEventListener('submit', function(e) {
            const amountField = document.getElementById('id_amount');
            
            // Get current debt from either input field or readonly div
            let debt = null;
            const debtField = document.getElementById('id_current_debt');
            if (debtField) {
                debt = parseFloat(debtField.value);
            } else {
                const readonlyDebt = document.querySelector('.field-current_debt .readonly');
                if (readonlyDebt) {
                    debt = parseFloat(readonlyDebt.textContent);
                }
            }
            
            if (amountField && debt !== null && !isNaN(debt)) {
                const amount = parseFloat(amountField.value) || 0;
                
                if (amount > debt) {
                    const overpayment = amount - debt;
                    const confirmation = confirm(
                        '⚠️ ВНИМАНИЕ: ПЕРЕПЛАТА!\n\n' +
                        `Долг магазина: ${debt.toFixed(2)}\n` +
                        `Сумма оплаты: ${amount.toFixed(2)}\n` +
                        `Переплата: ${overpayment.toFixed(2)}\n\n` +
                        'Торговый представитель теперь ДОЛЖЕН магазину товар на эту сумму!\n' +
                        'Этот долг будет погашен при следующих поставках.\n\n' +
                        'Продолжить?'
                    );
                    
                    if (!confirmation) {
                        e.preventDefault();
                        amountField.focus();
                        return false;
                    }
                }
            }
        });
    }
});