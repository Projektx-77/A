document.addEventListener('DOMContentLoaded', function() {
    console.log("ShopReturn JS loaded");
    
    const shopSelect = document.querySelector('#id_shop');
    const coaCodeInput = document.querySelector('#id_coa_code');

    if (shopSelect && coaCodeInput) {
        // Заполняем код сразу при загрузке
        if (shopSelect.value) {
            updateShopCode(shopSelect.value);
        }

        // Обработчик изменения выбора магазина
        shopSelect.addEventListener('change', function() {
            updateShopCode(this.value);
        });

        function updateShopCode(shopId) {
            if (shopId) {
                fetch(`/api/shop-return/get-code/${shopId}/`, {
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest',
                        'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value,
                    }
                })
                .then(response => {
                    if (!response.ok) throw new Error('Network error');
                    return response.json();
                })
                .then(data => {
                    console.log("Received shop code:", data);
                    if (data.coa_code) {
                        coaCodeInput.value = data.coa_code;
                        coaCodeInput.dispatchEvent(new Event('change'));
                    }
                })
                .catch(error => {
                    console.error('Error fetching shop code:', error);
                    alert('Ошибка при получении кода магазина: ' + error.message);
                });
            } else {
                coaCodeInput.value = '';
            }
        }
    }
});