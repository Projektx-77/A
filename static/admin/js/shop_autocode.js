document.addEventListener("DOMContentLoaded", function() {
    const btn = document.getElementById('generate-code-btn');
    const coaField = document.getElementById('id_coa_code');
    
    if (btn && coaField) {
        btn.addEventListener('click', function() {
            const currentValue = coaField.value.trim();
            const match = currentValue.match(/^([A-Za-z]+)-(\d+)$/);
            if (match) {
                const prefix = match[1];
                const numStr = match[2];
                const nextNum = parseInt(numStr, 10) + 1;
                const paddedNum = String(nextNum).padStart(numStr.length, '0');
                coaField.value = prefix + '-' + paddedNum;
                coaField.dispatchEvent(new Event('change', {bubbles: true}));
            } else {
                fetch('/get-next-shop-code/', {
                    method: 'GET',
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                    },
                    credentials: 'same-origin'
                })
                .then(response => {
                    if (!response.ok) throw new Error('Ошибка сервера: ' + response.status);
                    return response.json();
                })
                .then(data => {
                    console.log("Получены данные:", data);  // Добавили лог
                    if (data.coa_code) {
                        coaField.value = data.coa_code;
                        coaField.dispatchEvent(new Event('change', {bubbles: true}));
                    } else {
                        throw new Error('Код не был сгенерирован');
                    }
                })
                .catch(error => {
                    console.error('Ошибка:', error);
                    alert('Ошибка при генерации кода: ' + error.message);
                });
            }
        });
    }
});