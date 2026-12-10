import 'dart:convert';
import 'dart:io';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:network_info_plus/network_info_plus.dart';
import 'package:flutter/foundation.dart';

class NetworkService extends ChangeNotifier {
  static final NetworkService _instance = NetworkService._internal();
  factory NetworkService() => _instance;
  NetworkService._internal() {
    _initNetworkMonitoring();
  }

  final Connectivity _connectivity = Connectivity();
  final NetworkInfo _networkInfo = NetworkInfo();
  
  // Callback for network status changes
  Function(bool)? onNetworkStatusChanged;

  void _initNetworkMonitoring() {
    _connectivity.onConnectivityChanged.listen((result) async {
      final connected = await isConnectedToInternet();
      final ip = await getWifiIpAddress();
      final devices = await scanForDealerDevices();
      updateNetworkStatus(connected, ip, devices);
      
      // Notify callback if set
      if (onNetworkStatusChanged != null) {
        onNetworkStatusChanged!(connected);
      }
      
      notifyListeners();
    });
  }

  // Check if device is connected to internet
  Future<bool> isConnectedToInternet() async {
    final connectivityResult = await _connectivity.checkConnectivity();
    return connectivityResult == ConnectivityResult.wifi || 
           connectivityResult == ConnectivityResult.mobile ||
           connectivityResult == ConnectivityResult.ethernet;
  }

  // Check if connected to WiFi
  Future<bool> isConnectedToWifi() async {
    final connectivityResult = await _connectivity.checkConnectivity();
    return connectivityResult == ConnectivityResult.wifi;
  }

  // Get current WiFi IP address
  Future<String?> getWifiIpAddress() async {
    try {
      final interfaces = await NetworkInterface.list();
      
      for (final interface in interfaces) {
        for (final addr in interface.addresses) {
          // Look for private network IPs (192.168.x.x, 10.x.x.x, 172.16.x.x)
          if (_isPrivateIp(addr.address)) {
            return addr.address;
          }
        }
      }
      
      return null;
    } catch (e) {
      return null;
    }
  }

  // Check if IP is private
  bool _isPrivateIp(String ip) {
    final parts = ip.split('.');
    if (parts.length != 4) return false;
    
    final first = int.tryParse(parts[0]);
    final second = int.tryParse(parts[1]);
    
    if (first == null || second == null) return false;
    
    // 10.0.0.0 - 10.255.255.255
    if (first == 10) return true;
    
    // 172.16.0.0 - 172.31.255.255
    if (first == 172 && second >= 16 && second <= 31) return true;
    
    // 192.168.0.0 - 192.168.255.255
    if (first == 192 && second == 168) return true;
    
    return false;
  }

  // Get WiFi network name (SSID)
  Future<String?> getWifiSSID() async {
    try {
      return await _networkInfo.getWifiName();
    } catch (e) {
      return null;
    }
  }

  // Scan for dealer devices on local network
  Future<List<DealerDevice>> scanForDealerDevices() async {
    final List<DealerDevice> devices = [];
    
    if (!await isConnectedToWifi()) {
      return devices;
    }

    final wifiIp = await getWifiIpAddress();
    if (wifiIp == null) return devices;

    // Get network prefix (e.g., 192.168.1)
    final parts = wifiIp.split('.');
    if (parts.length != 4) return devices;
    
    final networkPrefix = '${parts[0]}.${parts[1]}.${parts[2]}';

    // Scan common ports for dealer server
    final ports = [8000, 8080, 3000, 5000];
    
    for (int i = 1; i < 255; i++) {
      final ip = '$networkPrefix.$i';
      
      for (final port in ports) {
        try {
          final socket = await Socket.connect(ip, port, timeout: const Duration(milliseconds: 200));
          final device = DealerDevice(
            ip: ip,
            port: port,
            name: 'Dealer Device $ip',
            isOnline: true,
          );
          devices.add(device);
          socket.destroy();
          break; // Found one port, move to next IP
        } catch (e) {
          // Device not available on this port
        }
      }
    }

    return devices;
  }

  // Quick check if dealer server is reachable
  Future<bool> isDealerServerReachable(String ip, int port) async {
    try {
      final socket = await Socket.connect(ip, port, timeout: const Duration(seconds: 3));
      socket.destroy();
      return true;
    } catch (e) {
      return false;
    }
  }

  // Get connection status stream
  Stream<ConnectivityResult> get connectivityStream {
    return _connectivity.onConnectivityChanged;
  }

  // Convenience methods for easy access
  Future<bool> get isConnected => isConnectedToInternet();
  Future<String?> get wifiIP => getWifiIpAddress();
  Future<List<DealerDevice>> get dealerDevices => scanForDealerDevices();
  
  // Synchronous properties for easy access (will be updated when network status changes)
  bool get isConnectedSync => _isConnected;
  String? get wifiIPSyn => _wifiIP;
  List<DealerDevice> get dealerDevicesSyn => _dealerDevices;
  
  // Internal variables for synchronous access
  bool _isConnected = false;
  String? _wifiIP;
  List<DealerDevice> _dealerDevices = [];
  
  // Update synchronous values from async methods
  void updateNetworkStatus(bool connected, String? ip, List<DealerDevice> devices) {
    _isConnected = connected;
    _wifiIP = ip;
    _dealerDevices = devices;
  }
}

class DealerDevice {
  final String ip;
  final int port;
  final String name;
  final bool isOnline;

  DealerDevice({
    required this.ip,
    required this.port,
    required this.name,
    required this.isOnline,
  });

  String get fullAddress => 'http://$ip:$port';

  @override
  String toString() => '$name ($fullAddress)';
}
