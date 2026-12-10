document.addEventListener('DOMContentLoaded', function() {
    console.log("VehicleDelivery JS loaded");

    // Поля формы
    const productSelect = document.querySelector('#id_product');
    const warehouseSelect = document.querySelector('#id_warehouse');
    const boxCountInput = document.querySelector('#id_box_count');
    const blockCountInput = document.querySelector('#id_block_count');
    const unitsCountInput = document.querySelector('#id_units_count');
    const kgCountInput = document.querySelector('#id_kg_count');
    const dealerSelect = document.querySelector('#id_dealer');

    // Поля для отображения остатков и конвертации
    const unitsInBlockInput = document.querySelector('#id_units_in_block');
    const weightPerBlockInput = document.querySelector('#id_weight_per_block_kg');
    const blocksInBoxInput = document.querySelector('#id_blocks_in_box');
    const unitsPerBoxInput = document.querySelector('#id_units_per_box');
    const weightPerBoxInput = document.querySelector('#id_weight_per_box');

    // Создаем элемент для отображения информации об остатках
    let stockInfoDiv = document.createElement('div');
    stockInfoDiv.id = 'stock-info';
    stockInfoDiv.style.cssText = 'margin: 10px 0; padding: 15px; background: #e3f2fd; border: 1px solid #90caf9; border-radius: 4px; font-family: monospace;';
    stockInfoDiv.innerHTML = '<strong>Остатки на складе:</strong> <span id="stock-details">Выберите склад и продукт</span>';

    let conversionInfoDiv = document.createElement('div');
    conversionInfoDiv.id = 'conversion-info';
    conversionInfoDiv.style.cssText = 'margin: 10px 0; padding: 15px; background: #f3e5f5; border: 1px solid #ce93d8; border-radius: 4px; font-family: monospace;';
    conversionInfoDiv.innerHTML = '<strong>Распаковка:</strong> <span id="conversion-details">Введите количество для распаковки</span>';

    let remainingInfoDiv = document.createElement('div');
    remainingInfoDiv.id = 'remaining-info';
    remainingInfoDiv.style.cssText = 'margin: 10px 0; padding: 15px; background: #fff3e0; border: 1px solid #ffb74d; border-radius: 4px; font-family: monospace;';
    remainingInfoDiv.innerHTML = '<strong>Останется на складе:</strong> <span id="remaining-details">-</span>';

    // Вставляем элементы после поля выбора продукта
    if (productSelect && productSelect.parentNode) {
        productSelect.parentNode.parentNode.parentNode.appendChild(stockInfoDiv);
        productSelect.parentNode.parentNode.parentNode.appendChild(conversionInfoDiv);
        productSelect.parentNode.parentNode.parentNode.appendChild(remainingInfoDiv);
    }

    // Функция для получения данных продукта и остатков
    function updateStockAndProductInfo() {
        const productId = productSelect ? productSelect.value : null;
        const warehouseId = warehouseSelect ? warehouseSelect.value : null;
        const dealerId = dealerSelect ? dealerSelect.value : null;

        if (!productId || !warehouseId) {
            document.getElementById('stock-details').textContent = 'Выберите склад и продукт';
            return;
        }

        // Получаем данные продукта
        fetch(`/api/product/${productId}/`)
            .then(response => response.json())
            .then(data => {
                if (data.units_in_block) {
                    unitsInBlockInput.value = data.units_in_block;
                }
                if (data.weight_per_block_kg) {
                    weightPerBlockInput.value = data.weight_per_block_kg;
                }
                if (data.blocks_in_box) {
                    blocksInBoxInput.value = data.blocks_in_box;
                }
                if (data.units_per_box) {
                    unitsPerBoxInput.value = data.units_per_box;
                }
                if (data.weight_per_box) {
                    weightPerBoxInput.value = data.weight_per_box;
                }
            });

        // Получаем остатки на складе
        fetch(`/api/warehouse-product/?warehouse_id=${warehouseId}&product_id=${productId}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    stockInfoDiv.style.background = '#e8f5e9';
                    stockInfoDiv.style.borderColor = '#4caf50';
                    document.getElementById('stock-details').innerHTML =
                        `Коробок: <strong>${data.box_count || 0}</strong>, ` +
                        `Блоков: <strong>${data.block_count || 0}</strong>, ` +
                        `Шт.: <strong>${data.units_count || 0}</strong>, ` +
                        `Кг: <strong>${data.kg_count || 0}</strong>`;
                } else {
                    stockInfoDiv.style.background = '#ffebee';
                    stockInfoDiv.style.borderColor = '#f44336';
                    document.getElementById('stock-details').textContent = 'Товар отсутствует на складе!';
                }
            })
            .catch(error => {
                console.error('Error fetching stock:', error);
                document.getElementById('stock-details').textContent = 'Ошибка загрузки остатков';
            });
    }

    // Функция для распаковки и расчета остатков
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

        // Рассчитываем остатки (требуется повторный запрос к серверу)
        updateRemainingStock();
    }

    // Функция для расчета остатков на складе
    function updateRemainingStock() {
        const productId = productSelect ? productSelect.value : null;
        const warehouseId = warehouseSelect ? warehouseSelect.value : null;

        const boxCount = parseInt(boxCountInput.value) || 0;
        const blockCount = parseInt(blockCountInput.value) || 0;
        const unitsCount = parseInt(unitsCountInput.value) || 0;
        const kgCount = parseFloat(kgCountInput.value) || 0;

        const unitsInBlock = parseInt(unitsInBlockInput.value) || 0;
        const blocksInBox = parseInt(blocksInBoxInput.value) || 0;
        const unitsPerBox = parseInt(unitsPerBoxInput.value) || 0;
        const weightPerBlock = parseFloat(weightPerBlockInput.value) || 0;
        const weightPerBox = parseFloat(weightPerBoxInput.value) || 0;

        if (!productId || !warehouseId) {
            document.getElementById('remaining-details').textContent = '-';
            return;
        }

        // Получаем текущие остатки и вычисляем остаток после отправки
        fetch(`/api/warehouse-product/?warehouse_id=${warehouseId}&product_id=${productId}`)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    // Рассчитываем что забираем
                    const takingBoxes = boxCount;
                    const takingBlocks = blockCount + (boxCount * blocksInBox);
                    const takingUnits = unitsCount + (blockCount * unitsInBlock) + (boxCount * unitsPerBox);
                    const takingKg = kgCount + (blockCount * weightPerBlock) + (boxCount * weightPerBox);

                    // Остатки
                    const remainingBoxes = Math.max(0, (data.box_count || 0) - takingBoxes);
                    const remainingBlocks = Math.max(0, (data.block_count || 0) - takingBlocks);
                    const remainingUnits = Math.max(0, (data.units_count || 0) - takingUnits);
                    const remainingKg = Math.max(0, (data.kg_count || 0) - takingKg);

                    // Проверка на недостаток
                    const warnings = [];
                    if (takingBoxes > (data.box_count || 0)) warnings.push('⚠️ Недостаточно коробок!');
                    if (takingBlocks > (data.block_count || 0)) warnings.push('⚠️ Недостаточно блоков!');
                    if (takingUnits > (data.units_count || 0)) warnings.push('⚠️ Недостаточно штук!');
                    if (takingKg > (data.kg_count || 0)) warnings.push('⚠️ Недостаточно кг!');

                    if (warnings.length > 0) {
                        remainingInfoDiv.style.background = '#ffebee';
                        remainingInfoDiv.style.borderColor = '#f44336';
                        document.getElementById('remaining-details').innerHTML = warnings.join('<br>');
                    } else {
                        remainingInfoDiv.style.background = '#fff3e0';
                        remainingInfoDiv.style.borderColor = '#ffb74d';
                        document.getElementById('remaining-details').innerHTML =
                            `Коробок: <strong>${remainingBoxes}</strong>, ` +
                            `Блоков: <strong>${remainingBlocks}</strong>, ` +
                            `Шт.: <strong>${remainingUnits}</strong>, ` +
                            `Кг: <strong>${remainingKg.toFixed(3)}</strong>`;
                    }
                }
            })
            .catch(error => {
                console.error('Error calculating remaining:', error);
            });
    }

    // Обработчики событий
    if (productSelect) {
        productSelect.addEventListener('change', updateStockAndProductInfo);
    }

    if (warehouseSelect) {
        warehouseSelect.addEventListener('change', updateStockAndProductInfo);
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
});