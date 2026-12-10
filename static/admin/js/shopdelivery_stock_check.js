document.addEventListener('DOMContentLoaded', function() {
    console.log("ShopDelivery Stock Check JS loaded");

    // Поля формы
    const driverSelect = document.querySelector('#id_driver');
    const productSelect = document.querySelector('#id_product');
    const boxCountInput = document.querySelector('#id_box_count');
    const blockCountInput = document.querySelector('#id_block_count');
    const unitsCountInput = document.querySelector('#id_units_count');
    const kgCountInput = document.querySelector('#id_kg_count');

    // Поля упаковки
    const unitsInBlockInput = document.querySelector('#id_units_in_block');
    const weightPerBlockInput = document.querySelector('#id_weight_per_block_kg');
    const blocksInBoxInput = document.querySelector('#id_blocks_in_box');
    const unitsPerBoxInput = document.querySelector('#id_units_per_box');
    const weightPerBoxInput = document.querySelector('#id_weight_per_box');

    // Создаем элементы для отображения информации
    let vehicleInfoDiv = document.createElement('div');
    vehicleInfoDiv.id = 'vehicle-info';
    vehicleInfoDiv.style.cssText = 'margin: 10px 0; padding: 15px; background: #e3f2fd; border: 1px solid #90caf9; border-radius: 4px; font-family: monospace;';
    vehicleInfoDiv.innerHTML = '<strong>Остатки в машине:</strong> <span id="vehicle-details">Выберите водителя и продукт</span>';

    let conversionInfoDiv = document.createElement('div');
    conversionInfoDiv.id = 'conversion-info';
    conversionInfoDiv.style.cssText = 'margin: 10px 0; padding: 15px; background: #f3e5f5; border: 1px solid #ce93d8; border-radius: 4px; font-family: monospace;';
    conversionInfoDiv.innerHTML = '<strong>Распаковка:</strong> <span id="conversion-details">Введите количество для распаковки</span>';

    // Вставляем элементы после поля выбора продукта
    if (productSelect && productSelect.parentNode) {
        productSelect.parentNode.parentNode.parentNode.appendChild(vehicleInfoDiv);
        productSelect.parentNode.parentNode.parentNode.appendChild(conversionInfoDiv);
    }

    // Функция для распаковки
    function calculateUnpacking() {
        const boxCount = parseInt(boxCountInput.value) || 0;
        const blockCount = parseInt(blockCountInput.value) || 0;
        const unitsCount = parseInt(unitsCountInput.value) || 0;
        const kgCount = parseFloat(kgCountInput.value) || 0;

        const unitsInBlock = parseInt(unitsInBlockInput.value) || 0;
        const blocksInBox = parseInt(blocksInBoxInput.value) || 0;
        const unitsPerBox = parseInt(unitsPerBoxInput.value) || 0;
        const weightPerBlock = parseFloat(weightPerBlockInput.value) || 0;
        const weightPerBox = parseFloat(weightPerBoxInput.value) || 0;

        // Распаковка: сколько получается
        const totalUnits = unitsCount + (blockCount * unitsInBlock) + (boxCount * unitsPerBox);
        const totalKg = kgCount + (blockCount * weightPerBlock) + (boxCount * weightPerBox);

        // Отображаем распаковку
        document.getElementById('conversion-details').innerHTML =
            `Всего: <strong>${totalUnits}</strong> шт. (${totalKg.toFixed(3)} кг)<br>` +
            `Из ${boxCount} коробок → ${boxCount * blocksInBox} блоков, ${boxCount * unitsPerBox} шт.<br>` +
            `Из ${blockCount} блоков → ${blockCount * unitsInBlock} шт.<br>` +
            `1 коробка = ${blocksInBox} блоков = ${unitsPerBox} шт. = ${weightPerBox.toFixed(3)} кг<br>` +
            `1 блок = ${unitsInBlock} шт. = ${weightPerBlock.toFixed(3)} кг`;
    }

    // Функция для получения остатков в машине
    function updateVehicleStock() {
        const driverId = driverSelect ? driverSelect.value : null;
        const productId = productSelect ? productSelect.value : null;

        if (!driverId || !productId) {
            document.getElementById('vehicle-details').textContent = 'Выберите водителя и продукт';
            return;
        }

        fetch(`/api/vehicle-product/?driver_id=${driverId}&product_id=${productId}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    vehicleInfoDiv.style.background = '#e8f5e9';
                    vehicleInfoDiv.style.borderColor = '#4caf50';
                    document.getElementById('vehicle-details').innerHTML =
                        `Коробок: <strong>${data.box_count || 0}</strong>, ` +
                        `Блоков: <strong>${data.block_count || 0}</strong>, ` +
                        `Шт.: <strong>${data.units_count || 0}</strong>, ` +
                        `Кг: <strong>${data.kg_count || 0}</strong>`;
                } else {
                    vehicleInfoDiv.style.background = '#ffebee';
                    vehicleInfoDiv.style.borderColor = '#f44336';
                    document.getElementById('vehicle-details').textContent = 'Продукт отсутствует в машине!';
                }
            })
            .catch(error => {
                console.error('Error fetching vehicle stock:', error);
                document.getElementById('vehicle-details').textContent = 'Ошибка загрузки остатков';
            });
    }

    // Обработчики событий
    if (productSelect) {
        productSelect.addEventListener('change', function() {
            updateVehicleStock();
            calculateUnpacking();
        });
    }

    if (driverSelect) {
        driverSelect.addEventListener('change', updateVehicleStock);
    }

    if (boxCountInput) {
        boxCountInput.addEventListener('input', calculateUnpacking);
    }

    if (blockCountInput) {
        blockCountInput.addEventListener('input', calculateUnpacking);
    }

    if (unitsCountInput) {
        unitsCountInput.addEventListener('input', calculateUnpacking);
    }

    if (kgCountInput) {
        kgCountInput.addEventListener('input', calculateUnpacking);
    }

    // Инициализация при загрузке если значения уже есть
    if (driverSelect && driverSelect.value && productSelect && productSelect.value) {
        updateVehicleStock();
    }
    calculateUnpacking();
});