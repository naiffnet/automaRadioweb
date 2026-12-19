import 'dart:io';
import 'package:logging/logging.dart';
import 'package:path_provider/path_provider.dart';
import 'package:synchronized/synchronized.dart';

class AppLogger {
  static final Logger _logger = Logger('WebRadioApp');
  static bool _initialized = false;
  static final Lock _lock = Lock();
  static late final File _logFile;
  static const int _maxLogSizeBytes = 5 * 1024 * 1024; // 5MB
  static const int _maxBackupFiles = 3;

  static Future<void> init() async {
    await _lock.synchronized(() async {
      if (!_initialized) {
        final appDir = await getApplicationDocumentsDirectory();
        _logFile = File('${appDir.path}/app.log');

        Logger.root.level = Level.ALL;
        Logger.root.onRecord.listen(_handleLogRecord);
        _initialized = true;
      }
    });
  }

  static Future<void> _handleLogRecord(LogRecord record) async {
    final timestamp = record.time.toIso8601String();
    final level = record.level.name.padRight(7);
    final logMessage =
        '[$timestamp] [$level] ${record.loggerName}: ${record.message}';

    // Formatar mensagem de log com detalhes adicionais
    final StringBuffer fullMessage = StringBuffer(logMessage);
    if (record.error != null) {
      fullMessage.write('\n  ├─ Error: ${record.error}');
      if (record.stackTrace != null) {
        fullMessage.write(
            '\n  └─ Stack trace:\n${record.stackTrace.toString().split('\n').map((line) => '     $line').join('\n')}');
      }
    }
    fullMessage.write('\n');

    // Rotação de logs
    await _lock.synchronized(() async {
      try {
        if (await _logFile.exists()) {
          final size = await _logFile.length();
          if (size > _maxLogSizeBytes) {
            await _rotateLogFiles();
          }
        }
        await _logFile.writeAsString(
          fullMessage.toString(),
          mode: FileMode.append,
        );

        // Também exibe no console para desenvolvimento
        print(fullMessage);
      } catch (e) {
        print('Erro ao escrever log: $e');
      }
    });
  }

  static Future<void> _rotateLogFiles() async {
    for (var i = _maxBackupFiles - 1; i >= 0; i--) {
      final backupFile = File('${_logFile.path}.$i');
      if (await backupFile.exists()) {
        if (i == _maxBackupFiles - 1) {
          await backupFile.delete();
        } else {
          await backupFile.rename('${_logFile.path}.${i + 1}');
        }
      }
    }
    await _logFile.rename('${_logFile.path}.0');
    await _logFile.create();
  }

  static Future<void> info(String message) async {
    _logger.info(message);
  }

  static Future<void> warning(String message) async {
    _logger.warning(message);
  }

  static Future<void> error(String message,
      [Object? error, StackTrace? stackTrace]) async {
    _logger.severe(message, error, stackTrace);
  }

  static Future<void> debug(String message) async {
    _logger.fine(message);
  }
}
