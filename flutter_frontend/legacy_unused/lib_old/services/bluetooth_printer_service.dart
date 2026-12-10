import 'dart:typed_data';
import 'package:flutter_bluetooth_serial/flutter_bluetooth_serial.dart';
import 'package:esc_pos_utils/esc_pos_utils.dart';
import 'package:esc_pos_utils/esc_pos_utils.dart' as esc_pos;
import 'package:flutter/foundation.dart';

class BluetoothPrinterService extends ChangeNotifier {
  BluetoothConnection? _connection;
  bool _isConnected = false;
  BluetoothDevice? _connectedDevice;
  List<BluetoothDevice> _availableDevices = [];
  bool _isScanning = false;

  bool get isConnected => _isConnected;
  BluetoothDevice? get connectedDevice => _connectedDevice;
  List<BluetoothDevice> get availableDevices => _availableDevices;
  bool get isScanning => _isScanning;

  Future<void> startScan() async {
    _isScanning = true;
    _availableDevices.clear();
    notifyListeners();

    try {
      final devices = await FlutterBluetoothSerial.instance.getBondedDevices();
      _availableDevices = devices;
      _isScanning = false;
      notifyListeners();
    } catch (e) {
      _isScanning = false;
      notifyListeners();
      rethrow;
    }
  }

  Future<void> connectToDevice(BluetoothDevice device) async {
    try {
      if (_isConnected) {
        await disconnect();
      }

      _connection = await BluetoothConnection.toAddress(device.address);
      _isConnected = true;
      _connectedDevice = device;
      notifyListeners();
    } catch (e) {
      _isConnected = false;
      _connectedDevice = null;
      notifyListeners();
      rethrow;
    }
  }

  Future<void> disconnect() async {
    try {
      await _connection?.close();
      _connection = null;
      _isConnected = false;
      _connectedDevice = null;
      notifyListeners();
    } catch (e) {
      rethrow;
    }
  }

  Future<void> printData(List<int> data) async {
    if (_connection == null || !_isConnected) {
      throw Exception('Принтер не подключен');
    }

    try {
      _connection!.output.add(Uint8List.fromList(data));
      await _connection!.output.allSent;
    } catch (e) {
      rethrow;
    }
  }

  Future<void> printReceipt(String receiptText) async {
    final profile = await CapabilityProfile.load();
    final generator = Generator(PaperSize.mm58, profile);
    
    final bytes = await generator.text(receiptText);
    await printData(bytes);
    
    // Feed and cut
    final feedBytes = await generator.feed(3);
    await printData(feedBytes);
    
    final cutBytes = await generator.cut();
    await printData(cutBytes);
  }

  Future<void> printFormattedReceipt({
    required String header,
    required List<String> lines,
    required String footer,
  }) async {
    final profile = await CapabilityProfile.load();
    final generator = Generator(PaperSize.mm58, profile);
    
    // Header
    await printData(await generator.text(header, styles: const PosStyles(
      align: PosAlign.center,
      bold: true,
      width: PosTextSize.size2,
    )));
    
    await printData(await generator.emptyLines(1));
    
    // Content
    for (final line in lines) {
      await printData(await generator.text(line));
    }
    
    await printData(await generator.emptyLines(1));
    
    // Footer
    await printData(await generator.text(footer, styles: const PosStyles(
      align: PosAlign.center,
    )));
    
    // Feed and cut
    await printData(await generator.feed(3));
    await printData(await generator.cut());
  }

  @override
  void dispose() {
    disconnect();
    super.dispose();
  }
}