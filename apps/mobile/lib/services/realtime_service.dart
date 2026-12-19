import 'dart:async';
import 'dart:convert';
import 'dart:io';
import '../utils/logger.dart';
import 'radio_api_service.dart';

typedef TrackStartedCallback = void Function(Map<String, dynamic> track);
typedef PlaybackStateCallback = void Function(String state);
typedef AudioLevelsCallback = void Function(double left, double right);

class RealtimeService {
  WebSocket? _socket;
  Timer? _reconnectTimer;
  String? _currentRadioId;
  bool _isDisposed = false;

  TrackStartedCallback? onTrackStarted;
  PlaybackStateCallback? onPlaybackStateChanged;
  AudioLevelsCallback? onAudioLevels;

  void connect(String radioId) {
    if (_currentRadioId == radioId && _socket != null) {
      return;
    }

    _currentRadioId = radioId;
    _isDisposed = false;
    _reconnectTimer?.cancel();
    _connectInternal();
  }

  Future<void> _connectInternal() async {
    if (_isDisposed || _currentRadioId == null) return;

    try {
      final wsUrl = '${RadioApiService.defaultWsUrl}?radioId=$_currentRadioId&role=LISTENER';
      AppLogger.info('[RealtimeService] Connecting to $wsUrl');

      _socket = await WebSocket.connect(wsUrl).timeout(const Duration(seconds: 5));
      AppLogger.info('[RealtimeService] Connected successfully');

      _socket!.listen(
        _handleMessage,
        onError: (err) {
          AppLogger.warning('[RealtimeService] WebSocket error: $err');
          _scheduleReconnect();
        },
        onDone: () {
          AppLogger.info('[RealtimeService] WebSocket connection closed');
          _scheduleReconnect();
        },
      );
    } catch (e) {
      AppLogger.warning('[RealtimeService] Connection failed: $e');
      _scheduleReconnect();
    }
  }

  void _handleMessage(dynamic data) {
    try {
      final parsed = jsonDecode(data.toString()) as Map<String, dynamic>;
      final type = parsed['type'] as String? ?? '';

      if (type == 'evt.playback.track_started') {
        final payload = parsed['payload'] as Map<String, dynamic>? ?? parsed;
        onTrackStarted?.call(payload);
      } else if (type == 'evt.playback.state_changed') {
        final state = (parsed['payload']?['state'] ?? parsed['state'] ?? 'PLAYING').toString();
        onPlaybackStateChanged?.call(state);
      } else if (type == 'evt.audio.levels') {
        final payload = parsed['payload'] as Map<String, dynamic>? ?? {};
        final left = (payload['peakL'] as num?)?.toDouble() ?? 0.0;
        final right = (payload['peakR'] as num?)?.toDouble() ?? 0.0;
        onAudioLevels?.call(left, right);
      }
    } catch (e) {
      AppLogger.error('[RealtimeService] Error parsing message', e);
    }
  }

  void _scheduleReconnect() {
    if (_isDisposed) return;
    _socket = null;
    _reconnectTimer?.cancel();
    _reconnectTimer = Timer(const Duration(seconds: 4), () {
      _connectInternal();
    });
  }

  void disconnect() {
    _isDisposed = true;
    _reconnectTimer?.cancel();
    _reconnectTimer = null;
    _socket?.close();
    _socket = null;
    _currentRadioId = null;
  }
}
