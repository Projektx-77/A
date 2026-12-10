(function() {
    function formatDebt(value) {
        const num = parseFloat(value);
        if (isNaN(num)) {
            return '0.00';
        }
        return num.toFixed(2);
    }

    function updateField(inputId, fieldClass, value) {
        const input = document.getElementById(inputId);
        if (input) {
            input.value = value;
            input.dispatchEvent(new Event('change', { bubbles: true }));
            return;
        }
        const readonly = document.querySelector('.' + fieldClass + ' .readonly');
        if (readonly) {
            readonly.textContent = value;
        }
    }

    function updateShopDebt(shopId) {
        if (!shopId) {
            updateField('id_current_debt', 'field-current_debt', '0.00');
            updateField('id_shop_code', 'field-shop_code', '');
            return;
        }

        fetch('/admin/glawnoe/shoppayment/get_shop_info/' + shopId + '/', {
            credentials: 'same-origin',
            headers: {
                'X-Requested-With': 'XMLHttpRequest',
            },
        })
            .then(function(response) {
                if (!response.ok) {
                    throw new Error('HTTP ' + response.status);
                }
                return response.json();
            })
            .then(function(data) {
                if (data.success) {
                    updateField('id_current_debt', 'field-current_debt', formatDebt(data.debt));
                    updateField('id_shop_code', 'field-shop_code', data.shop_code || '');
                } else {
                    console.warn('Shop info error:', data.error);
                }
            })
            .catch(function(error) {
                console.error('Error fetching shop info:', error);
            });
    }

    function bindShopHandlers($) {
        var $shop = $('#id_shop');
        if (!$shop.length) {
            return;
        }

        $shop.off('.shopPayment').on('change.shopPayment', function() {
            updateShopDebt(this.value);
        });

        if ($shop.data('select2')) {
            $shop.off('select2:select.shopPayment').on('select2:select.shopPayment', function() {
                updateShopDebt(this.value);
            });
        }

        if ($shop.val()) {
            updateShopDebt($shop.val());
        }
    }

    function initShopPayment() {
        if (window.django && window.django.jQuery) {
            window.django.jQuery(function($) {
                bindShopHandlers($);

                $('#id_salesperson').on('change.shopPayment', function() {
                    setTimeout(function() {
                        bindShopHandlers($);
                    }, 700);
                });
            });
            return;
        }

        document.addEventListener('change', function(event) {
            if (event.target && event.target.id === 'id_shop') {
                updateShopDebt(event.target.value);
            }
        });

        var shopSelect = document.querySelector('#id_shop');
        if (shopSelect && shopSelect.value) {
            updateShopDebt(shopSelect.value);
        }
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initShopPayment);
    } else {
        initShopPayment();
    }
})();
