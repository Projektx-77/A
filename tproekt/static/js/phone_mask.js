document.addEventListener('DOMContentLoaded', function () {
    const phoneInput = document.querySelector('#id_phone');
    if (phoneInput) {
        phoneInput.addEventListener('input', function (e) {
            let value = phoneInput.value.replace(/\D/g, '');
            if (value.startsWith('993')) {
                value = value.substring(3);
            }
            if (value.length > 2) {
                value = `+993 ${value.slice(0, 2)} ${value.slice(2)}`;
            } else if (value.length > 0) {
                value = `+993 ${value}`;
            } else {
                value = '+993 ';
            }
            phoneInput.value = value;
        });
    }
});
