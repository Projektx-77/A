(function () {
    function setFundsText(text) {
        const row = document.querySelector('.field-available_funds_display');
        if (!row) {
            return;
        }

        let target = row.querySelector('.readonly');
        if (!target) {
            target = row.querySelector('div');
        }

        if (target) {
            target.textContent = text;
        }
    }

    function updateFunds() {
        const salespersonSelect = document.getElementById('id_salesperson');
        if (!salespersonSelect || !salespersonSelect.value) {
            setFundsText('Выберите торгового');
            return;
        }

        const basePath = window.location.pathname.replace(/(?:add\/|\d+\/change\/)?$/, '');

        fetch(`${basePath}salesperson-funds/${salespersonSelect.value}/`)
            .then((response) => response.json())
            .then((data) => {
                setFundsText(data.display || 'У торгового пока нет денежного счета');
            })
            .catch(() => {
                setFundsText('Не удалось получить доступные средства');
            });
    }

    function updateCardDestinationVisibility() {
        const paymentMethodSelect = document.getElementById('id_payment_method');
        const cardDestinationRow = document.querySelector('.field-card_destination');
        if (paymentMethodSelect && cardDestinationRow) {
            if (paymentMethodSelect.value === 'card') {
                cardDestinationRow.style.display = '';
            } else {
                cardDestinationRow.style.display = 'none';
            }
        }
    }

    document.addEventListener('DOMContentLoaded', function () {
        const salespersonSelect = document.getElementById('id_salesperson');
        if (salespersonSelect) {
            salespersonSelect.addEventListener('change', updateFunds);
            if (window.django && django.jQuery) {
                django.jQuery(salespersonSelect).on('change', updateFunds);
            }
            updateFunds();
        }

        const paymentMethodSelect = document.getElementById('id_payment_method');
        if (paymentMethodSelect) {
            paymentMethodSelect.addEventListener('change', updateCardDestinationVisibility);
            if (window.django && django.jQuery) {
                django.jQuery(paymentMethodSelect).on('change', updateCardDestinationVisibility);
            }
            updateCardDestinationVisibility();
        }
    });
})();
