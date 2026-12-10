document.addEventListener('DOMContentLoaded', function() {
    console.log("ShopDelivery JS loaded");
    console.log("SHOPDELIVERY VERSION TEST 12345");
    
    const shopSelect = document.querySelector('#id_shop');
    const coaCodeInput = document.querySelector('#id_coa_code');

    if (shopSelect && coaCodeInput) {
        // Заполняем код сразу при загрузке, если магазин уже выбран
        if (shopSelect.value) {
            updateShopCode(shopSelect.value);
        }

        // Обработчик изменения выбора магазина
        shopSelect.addEventListener('change', function() {
            updateShopCode(this.value);
        });

        function updateShopCode(shopId) {
            if (shopId) {
                fetch(`/api/shop/get-code/${shopId}/`, {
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
                    console.log("Received data:", data);
                    if (data.coa_code) {
                        coaCodeInput.value = data.coa_code;
                        coaCodeInput.dispatchEvent(new Event('change'));
                    } else {
                        console.warn('No coa_code received');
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