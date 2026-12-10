document.addEventListener('DOMContentLoaded', function () {
    const productSelect = document.getElementById('id_product');
    const productId = document.getElementById('id_product').value;
    const dealerId = document.getElementById('id_dealer').value;
    
    if (productSelect) {
        productSelect.addEventListener('change', function () {
            const productId = this.value;

            if (!productId) return;

            fetch(`/api/get_product_data/?product_id=${productId}&dealer_id=${dealerId}`)
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        document.getElementById('id_price_per_unit').value = data.price_per_unit;
                        document.getElementById('id_price_per_kg').value = data.price_per_kg;
                        document.getElementById('id_units_in_block').value = data.units_in_block;
                        document.getElementById('id_weight_per_block_kg').value = data.weight_per_block_kg;
                        document.getElementById('id_blocks_in_box').value = data.blocks_in_box;
                        document.getElementById('id_dealer_percentage').value = data.dealer_percentage;
                    }
                });
        });
    }
});
