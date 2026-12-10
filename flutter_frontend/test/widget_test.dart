import 'package:decimal/decimal.dart';
import 'package:flutter_frontend/core/calc.dart';
import 'package:flutter_frontend/core/models.dart';
import 'package:flutter_frontend/core/server_config.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';

Decimal d(String s) => Decimal.parse(s);

// Товары из базы (db.sqlite3). Ожидаемые суммы/остатки взяты из ответов
// Django-сервера (/api/sync/push/) на тех же данных.
final koke = Product(
    id: 1, name: 'Koke pay (blokly st)', pricePerUnit: d('4.00'), unitsInBlock: 20, blocksInBox: 5, unitsPerBox: 100);
final weekend = Product(
    id: 2, name: 'Weekend 15 gr', pricePerUnit: d('8.00'), manualUnitsPerBox: 50, unitsPerBox: 50);
final gaymakly = Product(
    id: 3,
    name: 'Gaymakly (kg blokda)',
    pricePerKg: d('35.00'),
    weightPerBlockKg: d('3.000'),
    blocksInBox: 10,
    weightBlocksInBox: d('30.000'),
    weightPerBox: d('30.000'));

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('Суммы как в Django', () {
    test('доставка штучного: 3 шт + 2 блока, скидка 5%', () {
      expect(Calc.shopTotal(koke, Qty(units: 3, blocks: 2), d('5')), d('163.40'));
    });
    test('доставка штучного с ручной коробкой', () {
      expect(Calc.shopTotal(weekend, Qty(units: 3), Decimal.zero), d('24.00'));
    });
    test('доставка весового: 1.5 кг + 1 блок', () {
      expect(Calc.shopTotal(gaymakly, Qty(kg: d('1.5'), blocks: 1), Decimal.zero), d('157.50'));
    });
    test('возврат весового 0.25 кг со скидкой 10% (округление вверх)', () {
      expect(Calc.shopTotal(gaymakly, Qty(kg: d('0.25')), d('10')), d('7.88'));
    });
    test('возврат на склад 1 блок', () {
      expect(Calc.mixinTotal(koke, Qty(blocks: 1)), d('80.00'));
    });
    test('товар в машину 1 коробка', () {
      expect(Calc.vehicleDeliveryTotal(koke, Qty(boxes: 1)), d('400.00'));
    });
  });

  group('Остатки с распаковкой', () {
    test('штучный: 1121 шт − 43 − 20', () {
      var s = Qty(units: 1, blocks: 1, boxes: 11);
      s = Calc.adjust(koke, s, Qty(units: 3, blocks: 2), decrease: true);
      s = Calc.adjust(koke, s, Qty(blocks: 1), decrease: true);
      expect([s.boxes, s.blocks, s.units], [10, 2, 18]);
    });
    test('весовой: 62 кг − 4.5 + 0.25 (без раздувания)', () {
      var s = Qty(kg: d('2'), boxes: 2);
      s = Calc.adjust(gaymakly, s, Qty(kg: d('1.5'), blocks: 1), decrease: true);
      s = Calc.adjust(gaymakly, s, Qty(kg: d('0.25')), decrease: false);
      expect([s.boxes, s.blocks, s.units], [1, 9, 0]);
      expect(s.kg, d('0.75'));
      expect(Calc.toKg(gaymakly, s), d('57.75'));
    });
    test('нехватка товара', () {
      final c = Calc.compareStock(koke, Qty(units: 1, blocks: 1, boxes: 11), Qty(boxes: 999));
      expect(c.enough, isFalse);
      expect(Calc.shortageText(koke, Qty(units: 1, blocks: 1, boxes: 11), Qty(boxes: 999)),
          contains('Доступно: 1121 шт, требуется: 99900 шт'));
    });
  });

  group('Валидация как в Django', () {
    test('пусто', () {
      expect(Calc.validateQty(koke, Qty(), kgScale: 2), contains('Укажите количество'));
    });
    test('кг у штучного товара', () {
      expect(Calc.validateQty(weekend, Qty(kg: d('1.5')), kgScale: 2), contains('является штучным'));
    });
    test('штуки у весового товара', () {
      expect(Calc.validateQty(gaymakly, Qty(units: 2), kgScale: 3), contains('продаётся по весу'));
    });
    test('блоки без настроек блока', () {
      expect(Calc.validateQty(weekend, Qty(blocks: 1), kgScale: 2), contains('не имеет настроек блоков'));
    });
    test('точность кг', () {
      expect(Calc.validateQty(gaymakly, Qty(kg: d('1.555')), kgScale: 2), contains('2 знаков'));
      expect(Calc.validateQty(gaymakly, Qty(kg: d('1.555')), kgScale: 3), isNull);
    });
  });

  group('Адреса серверов', () {
    final cfg = ServerConfig.instance;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      await cfg.save(internet: 'https://central.example.com', local: 'http://192.168.1.10:8000');
    });

    test('недоступный центральный сервер не стирает сохранённый адрес', () async {
      // Проверка не прошла → сохраняем только компьютер дилера
      await cfg.save(internet: ServerConfig.keepCurrent, local: 'http://192.168.1.11:8000');
      expect(cfg.internetUrl, 'https://central.example.com');
      expect(cfg.localUrl, 'http://192.168.1.11:8000');

      await cfg.load(); // после перезапуска приложения адрес на месте
      expect(cfg.internetUrl, 'https://central.example.com');
    });

    test('пустое поле удаляет адрес', () async {
      await cfg.save(local: null);
      expect(cfg.localUrl, isNull);
      expect(cfg.internetUrl, 'https://central.example.com');
    });

    test('оба адреса остаются при вызове без параметров', () async {
      await cfg.save();
      expect(cfg.internetUrl, 'https://central.example.com');
      expect(cfg.localUrl, 'http://192.168.1.10:8000');
    });
  });

  group('Нормализация адреса сервера', () {
    test('IP без порта получает :8000', () {
      final (url, err) = ServerConfig.normalize('192.168.1.10');
      expect(err, isNull);
      expect(url, 'http://192.168.1.10:8000');
    });

    test('лишние слэши и /api убираются', () {
      final (url, err) = ServerConfig.normalize('http://192.168.1.10:8000/api/');
      expect(err, isNull);
      expect(url, 'http://192.168.1.10:8000');
    });

    test('числа больше 255 — не IP', () {
      final (url, err) = ServerConfig.normalize('999.999.1.1:8000');
      expect(url, isNull);
      expect(err, contains('IP'));
    });

    test('0.0.0.0 и localhost запрещены', () {
      expect(ServerConfig.normalize('0.0.0.0:8000').$2, isNotNull);
      expect(ServerConfig.normalize('127.0.0.1:8000').$2, isNotNull);
    });

    test('https-адрес без порта остаётся без порта', () {
      final (url, err) = ServerConfig.normalize('https://example.com');
      expect(err, isNull);
      expect(url, 'https://example.com');
    });

    test('пустой ввод — ошибка', () {
      expect(ServerConfig.normalize('   ').$1, isNull);
    });
  });
}
