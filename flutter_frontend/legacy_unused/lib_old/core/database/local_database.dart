import 'package:sqflite/sqflite.dart';
import 'package:path/path.dart';
import 'package:uuid/uuid.dart';

class LocalDatabase {
  static final LocalDatabase _instance = LocalDatabase._internal();
  factory LocalDatabase() => _instance;
  LocalDatabase._internal();

  static Database? _database;

  Future<Database> get database async {
    if (_database != null) return _database!;
    _database = await _initDatabase();
    return _database!;
  }

  Future<Database> _initDatabase() async {
    final dbPath = await getDatabasesPath();
    final path = join(dbPath, 'trading_app.db');

    return await openDatabase(
      path,
      version: 1,
      onCreate: _onCreate,
    );
  }

  Future<void> _onCreate(Database db, int version) async {
    // Salespersons table
    await db.execute('''
      CREATE TABLE salespersons (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        name TEXT NOT NULL,
        phone TEXT,
        dealer_id TEXT NOT NULL,
        dealer_name TEXT,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Shops table
    await db.execute('''
      CREATE TABLE shops (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        name TEXT NOT NULL,
        owner_name TEXT,
        phone TEXT NOT NULL,
        coa_code TEXT UNIQUE,
        location TEXT,
        initial_debt REAL DEFAULT 0,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Products table (cached from server)
    await db.execute('''
      CREATE TABLE products (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        name TEXT NOT NULL,
        category_name TEXT,
        coa_code TEXT,
        price_per_unit REAL,
        price_per_kg REAL,
        units_in_block INTEGER,
        weight_per_block_kg REAL,
        blocks_in_box INTEGER,
        manual_units_per_box INTEGER,
        manual_weight_per_box REAL,
        sync_status TEXT DEFAULT 'synced',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Categories table (cached from server)
    await db.execute('''
      CREATE TABLE categories (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        name TEXT NOT NULL UNIQUE,
        sync_status TEXT DEFAULT 'synced',
        created_at TEXT NOT NULL
      )
    ''');

    // Drivers table
    await db.execute('''
      CREATE TABLE drivers (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        name TEXT NOT NULL,
        phone TEXT,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Shop Deliveries table
    await db.execute('''
      CREATE TABLE shop_deliveries (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        local_id TEXT UNIQUE,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        shop_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        driver_id TEXT,
        units_count INTEGER DEFAULT 0,
        kg_count REAL DEFAULT 0,
        block_count INTEGER DEFAULT 0,
        box_count INTEGER DEFAULT 0,
        discount_percentage REAL DEFAULT 0,
        total_price REAL DEFAULT 0,
        sent_at TEXT,
        coa_code TEXT,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Shop Returns table
    await db.execute('''
      CREATE TABLE shop_returns (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        local_id TEXT UNIQUE,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        shop_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        driver_id TEXT,
        units_count INTEGER DEFAULT 0,
        kg_count REAL DEFAULT 0,
        block_count INTEGER DEFAULT 0,
        box_count INTEGER DEFAULT 0,
        discount_percentage REAL DEFAULT 0,
        total_price REAL DEFAULT 0,
        sent_at TEXT,
        coa_code TEXT,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Shop Payments table
    await db.execute('''
      CREATE TABLE shop_payments (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        local_id TEXT UNIQUE,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        shop_id TEXT NOT NULL,
        amount REAL NOT NULL,
        payment_method TEXT NOT NULL,
        description TEXT,
        payment_date TEXT NOT NULL,
        current_debt REAL DEFAULT 0,
        shop_code TEXT,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Vehicle Returns table
    await db.execute('''
      CREATE TABLE vehicle_returns (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        local_id TEXT UNIQUE,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        warehouse_id TEXT NOT NULL,
        product_id TEXT NOT NULL,
        driver_id TEXT NOT NULL,
        units_count INTEGER DEFAULT 0,
        kg_count REAL DEFAULT 0,
        block_count INTEGER DEFAULT 0,
        box_count INTEGER DEFAULT 0,
        total_price REAL DEFAULT 0,
        date_returned TEXT NOT NULL,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Salesperson Dealer Payments table
    await db.execute('''
      CREATE TABLE salesperson_dealer_payments (
        id TEXT PRIMARY KEY,
        server_id INTEGER,
        local_id TEXT UNIQUE,
        dealer_id TEXT NOT NULL,
        salesperson_id TEXT NOT NULL,
        amount REAL NOT NULL,
        payment_method TEXT NOT NULL,
        card_destination TEXT DEFAULT 'bank',
        description TEXT,
        payment_date TEXT NOT NULL,
        is_processed INTEGER DEFAULT 0,
        sync_status TEXT DEFAULT 'pending',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
      )
    ''');

    // Sync queue for pending operations
    await db.execute('''
      CREATE TABLE sync_queue (
        id TEXT PRIMARY KEY,
        operation_type TEXT NOT NULL,
        table_name TEXT NOT NULL,
        record_id TEXT NOT NULL,
        data TEXT NOT NULL,
        retry_count INTEGER DEFAULT 0,
        last_error TEXT,
        created_at TEXT NOT NULL
      )
    ''');

    // Device registration for dealer sync
    await db.execute('''
      CREATE TABLE device_registration (
        id TEXT PRIMARY KEY,
        device_uuid TEXT UNIQUE NOT NULL,
        device_name TEXT,
        dealer_id TEXT,
        salesperson_id TEXT,
        last_sync_at TEXT,
        is_registered INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
      )
    ''');

    // Create indexes for better performance
    await db.execute('CREATE INDEX idx_shops_salesperson ON shops(salesperson_id)');
    await db.execute('CREATE INDEX idx_deliveries_salesperson ON shop_deliveries(salesperson_id)');
    await db.execute('CREATE INDEX idx_deliveries_sync ON shop_deliveries(sync_status)');
    await db.execute('CREATE INDEX idx_returns_salesperson ON shop_returns(salesperson_id)');
    await db.execute('CREATE INDEX idx_returns_sync ON shop_returns(sync_status)');
    await db.execute('CREATE INDEX idx_payments_salesperson ON shop_payments(salesperson_id)');
    await db.execute('CREATE INDEX idx_payments_sync ON shop_payments(sync_status)');
    await db.execute('CREATE INDEX idx_sync_queue ON sync_queue(created_at)');
  }

  // Generate UUID for local records
  String generateLocalId() {
    return const Uuid().v4();
  }

  // Generic CRUD operations
  Future<int> insert(String table, Map<String, dynamic> data) async {
    final db = await database;
    return await db.insert(table, data);
  }

  Future<int> update(String table, Map<String, dynamic> data, String where, List<dynamic> whereArgs) async {
    final db = await database;
    return await db.update(table, data, where: where, whereArgs: whereArgs);
  }

  Future<int> delete(String table, String where, List<dynamic> whereArgs) async {
    final db = await database;
    return await db.delete(table, where: where, whereArgs: whereArgs);
  }

  Future<List<Map<String, dynamic>>> query(String table, {String? where, List<dynamic>? whereArgs}) async {
    final db = await database;
    return await db.query(table, where: where, whereArgs: whereArgs);
  }

  Future<Map<String, dynamic>?> getById(String table, String id) async {
    final db = await database;
    final results = await db.query(table, where: 'id = ?', whereArgs: [id]);
    return results.isNotEmpty ? results.first : null;
  }

  // Get all pending sync items
  Future<List<Map<String, dynamic>>> getPendingSyncItems() async {
    final db = await database;
    return await db.query('sync_queue', orderBy: 'created_at ASC');
  }

  // Add to sync queue
  Future<void> addToSyncQueue(String operationType, String tableName, String recordId, Map<String, dynamic> data) async {
    final db = await database;
    await db.insert('sync_queue', {
      'id': generateLocalId(),
      'operation_type': operationType,
      'table_name': tableName,
      'record_id': recordId,
      'data': data.toString(),
      'retry_count': 0,
      'last_error': null,
      'created_at': DateTime.now().toIso8601String(),
    });
  }

  // Remove from sync queue
  Future<void> removeFromSyncQueue(String id) async {
    final db = await database;
    await db.delete('sync_queue', where: 'id = ?', whereArgs: [id]);
  }

  // Update sync queue item
  Future<void> updateSyncQueueItem(String id, {int? retryCount, String? lastError}) async {
    final db = await database;
    final updates = <String, dynamic>{'retry_count': retryCount ?? 0};
    if (lastError != null) updates['last_error'] = lastError;
    await db.update('sync_queue', updates, where: 'id = ?', whereArgs: [id]);
  }

  // Get or create device registration
  Future<Map<String, dynamic>> getOrCreateDeviceRegistration() async {
    final db = await database;
    final results = await db.query('device_registration', limit: 1);
    
    if (results.isNotEmpty) {
      return results.first;
    }

    final deviceUuid = const Uuid().v4();
    final now = DateTime.now().toIso8601String();
    final deviceId = const Uuid().v4();
    
    await db.insert('device_registration', {
      'id': deviceId,
      'device_uuid': deviceUuid,
      'device_name': 'Salesperson Device',
      'dealer_id': null,
      'salesperson_id': null,
      'last_sync_at': null,
      'is_registered': 0,
      'created_at': now,
    });

    return {
      'id': deviceId,
      'device_uuid': deviceUuid,
      'device_name': 'Salesperson Device',
      'dealer_id': null,
      'salesperson_id': null,
      'last_sync_at': null,
      'is_registered': 0,
      'created_at': now,
    };
  }

  // Update device registration
  Future<void> updateDeviceRegistration(Map<String, dynamic> data) async {
    final db = await database;
    await db.update(
      'device_registration',
      data,
      where: 'id = ?',
      whereArgs: [data['id']],
    );
  }

  // Clear all local data (for logout)
  Future<void> clearAllData() async {
    final db = await database;
    final tables = [
      'salespersons',
      'shops',
      'products',
      'categories',
      'drivers',
      'shop_deliveries',
      'shop_returns',
      'shop_payments',
      'vehicle_returns',
      'salesperson_dealer_payments',
      'sync_queue',
    ];
    
    for (final table in tables) {
      await db.delete(table);
    }
  }

  // Get database statistics
  Future<Map<String, int>> getStatistics() async {
    final db = await database;
    final stats = <String, int>{};

    final tables = [
      'salespersons',
      'shops',
      'products',
      'drivers',
      'shop_deliveries',
      'shop_returns',
      'shop_payments',
      'vehicle_returns',
      'salesperson_dealer_payments',
      'sync_queue',
    ];

    for (final table in tables) {
      final result = await db.rawQuery('SELECT COUNT(*) as count FROM $table');
      stats[table] = result.first['count'] as int;
    }

    return stats;
  }
}
