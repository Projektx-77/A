import 'dart:convert';

import 'package:path/path.dart' as p;
import 'package:sqflite/sqflite.dart';

import 'models.dart';

/// Локальная база телефона. Работает без сети.
///
/// cache       — справочники и остатки с сервера (JSON по ключу)
/// operations  — операции торгового + очередь отправки (status)
class AppDatabase {
  AppDatabase._();
  static final AppDatabase instance = AppDatabase._();

  Database? _db;

  Future<Database> get db async => _db ??= await _open();

  Future<Database> _open() async {
    final dir = await getDatabasesPath();
    return openDatabase(
      p.join(dir, 'trade_offline_v3.db'),
      version: 1,
      onCreate: (db, version) async {
        await db.execute('''
          CREATE TABLE cache (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
          )
        ''');
        await db.execute('''
          CREATE TABLE operations (
            uuid TEXT PRIMARY KEY,
            type TEXT NOT NULL,
            data TEXT NOT NULL,
            info TEXT NOT NULL,
            total TEXT NOT NULL,
            created_at TEXT NOT NULL,
            status TEXT NOT NULL,
            server_id INTEGER,
            error TEXT,
            attempts INTEGER NOT NULL DEFAULT 0,
            in_snapshot INTEGER NOT NULL DEFAULT 0,
            origin TEXT NOT NULL DEFAULT 'local'
          )
        ''');
        await db.execute('CREATE INDEX idx_ops_created ON operations(created_at)');
        await db.execute('CREATE INDEX idx_ops_status ON operations(status)');
      },
    );
  }

  // ---------------------------------------------------------------- cache

  Future<void> putCache(Map<String, Object?> values) async {
    final d = await db;
    final batch = d.batch();
    values.forEach((k, v) {
      batch.insert('cache', {'key': k, 'value': jsonEncode(v)}, conflictAlgorithm: ConflictAlgorithm.replace);
    });
    await batch.commit(noResult: true);
  }

  Future<Map<String, Object?>> getAllCache() async {
    final d = await db;
    final rows = await d.query('cache');
    return {for (final r in rows) r['key'] as String: jsonDecode(r['value'] as String)};
  }

  // ---------------------------------------------------------------- operations

  Future<void> insertOperation(Operation op) async {
    final d = await db;
    await d.insert('operations', op.toRow(), conflictAlgorithm: ConflictAlgorithm.abort);
  }

  Future<List<Operation>> operations({DateTime? sinceUtc}) async {
    final d = await db;
    final rows = await d.query(
      'operations',
      where: sinceUtc == null ? null : 'created_at >= ?',
      whereArgs: sinceUtc == null ? null : [sinceUtc.toUtc().toIso8601String()],
      orderBy: 'created_at ASC',
    );
    return rows.map(Operation.fromRow).whereType<Operation>().toList();
  }

  /// Очередь на отправку: новые и временно не отправленные, по порядку создания.
  Future<List<Operation>> queue() async {
    final d = await db;
    final rows = await d.query(
      'operations',
      where: 'status IN (?, ?) AND origin = ?',
      whereArgs: [OpStatus.pending.code, OpStatus.error.code, 'local'],
      orderBy: 'created_at ASC',
    );
    return rows.map(Operation.fromRow).whereType<Operation>().toList();
  }

  Future<void> markResult(String uuid,
      {required OpStatus status, int? serverId, String? total, String? error, bool incAttempts = false}) async {
    final d = await db;
    final values = <String, Object?>{'status': status.code, 'error': error};
    if (serverId != null) values['server_id'] = serverId;
    if (total != null && total.isNotEmpty) values['total'] = total;
    if (incAttempts) {
      await d.rawUpdate('UPDATE operations SET attempts = attempts + 1 WHERE uuid = ?', [uuid]);
    }
    await d.update('operations', values, where: 'uuid = ?', whereArgs: [uuid]);
  }

  /// Отправленные, но ещё не подтверждённые снимком сервера операции.
  Future<List<Operation>> syncedNotInSnapshotOps() async {
    final d = await db;
    final rows = await d.query('operations',
        where: 'status = ? AND in_snapshot = 0', whereArgs: [OpStatus.synced.code]);
    return rows.map(Operation.fromRow).whereType<Operation>().toList();
  }

  Future<void> markInSnapshot(List<String> uuids) async {
    if (uuids.isEmpty) return;
    final d = await db;
    final batch = d.batch();
    for (final u in uuids) {
      batch.update('operations', {'in_snapshot': 1}, where: 'uuid = ?', whereArgs: [u]);
    }
    await batch.commit(noResult: true);
  }

  /// Операции с сервера (включая созданные в React/админке): добавить или обновить.
  Future<void> upsertServerOperations(List<Operation> ops) async {
    // Без "ON CONFLICT DO UPDATE": на Android < 11 SQLite слишком старый для него.
    final d = await db;
    await d.transaction((txn) async {
      for (final op in ops) {
        final updated = await txn.update(
          'operations',
          {
            'total': op.total.toString(),
            'server_id': op.serverId,
            'status': OpStatus.synced.code,
            'error': null,
            'in_snapshot': 1,
          },
          where: 'uuid = ?',
          whereArgs: [op.uuid],
        );
        if (updated == 0) {
          await txn.insert('operations', {
            ...op.toRow(),
            'status': OpStatus.synced.code,
            'in_snapshot': 1,
          });
        }
      }
    });
  }

  Future<void> deleteOperation(String uuid) async {
    final d = await db;
    await d.delete('operations', where: 'uuid = ? AND status != ?', whereArgs: [uuid, OpStatus.synced.code]);
  }

  /// Старые отправленные операции больше не нужны на телефоне.
  Future<void> purgeOld(Duration keep) async {
    final d = await db;
    final border = DateTime.now().toUtc().subtract(keep).toIso8601String();
    await d.delete('operations',
        where: 'status = ? AND in_snapshot = 1 AND created_at < ?', whereArgs: [OpStatus.synced.code, border]);
  }

  Future<int> unsentCount() async {
    final d = await db;
    final r = await d.rawQuery(
        "SELECT COUNT(*) AS c FROM operations WHERE status IN ('pending','error','rejected') AND origin = 'local'");
    return (r.first['c'] as int?) ?? 0;
  }

  Future<void> clearAll() async {
    final d = await db;
    await d.delete('cache');
    await d.delete('operations');
  }
}
