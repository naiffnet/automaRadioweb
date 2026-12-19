import 'dart:convert';
import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../models/radio_station.dart';
import '../utils/logger.dart';

class RadioApiService {
  static final RadioApiService _instance = RadioApiService._internal();
  factory RadioApiService() => _instance;
  RadioApiService._internal();

  /// Resolves the host for the current runtime platform:
  /// - Android emulator uses 10.0.2.2 to reach the development host
  /// - iOS Simulator, Web and Desktop use localhost
  static String get defaultBaseUrl {
    if (kIsWeb) return 'http://localhost:3001/api/v1';
    if (Platform.isAndroid) return 'http://10.0.2.2:3001/api/v1';
    return 'http://localhost:3001/api/v1';
  }

  static String get defaultWsUrl {
    if (kIsWeb) return 'ws://localhost:3001/api/v1/realtime/ws';
    if (Platform.isAndroid) return 'ws://10.0.2.2:3001/api/v1/realtime/ws';
    return 'ws://localhost:3001/api/v1/realtime/ws';
  }

  String baseUrl = defaultBaseUrl;

  /// Fetches public stations directory from RadioHub Control Plane
  Future<List<RadioStation>> getPublicStations() async {
    try {
      final uri = Uri.parse('$baseUrl/radios/public');
      final response = await http.get(uri).timeout(const Duration(seconds: 5));

      if (response.statusCode == 200) {
        final decoded = jsonDecode(response.body) as Map<String, dynamic>;
        final list = (decoded['data'] as List<dynamic>?) ?? [];
        return list.map((item) => RadioStation.fromJson(item as Map<String, dynamic>)).toList();
      } else {
        AppLogger.warning('Failed to fetch public stations: status ${response.statusCode}');
        return _fallbackStations();
      }
    } catch (e) {
      AppLogger.error('Error connecting to RadioHub API, using fallback stations', e);
      return _fallbackStations();
    }
  }

  /// Sends a listener shoutout or music request to the studio
  Future<bool> sendListenerMessage({
    required String radioId,
    required String fromName,
    required String content,
    String? trackRequest,
  }) async {
    try {
      final uri = Uri.parse('$baseUrl/messages/incoming');
      final payload = {
        'radioId': radioId,
        'channel': 'MOBILE_APP',
        'from': fromName,
        'fromName': fromName,
        'content': content,
        'type': trackRequest != null ? 'MUSIC_REQUEST' : 'GENERAL',
        if (trackRequest != null) 'trackRequest': trackRequest,
      };

      final response = await http
          .post(
            uri,
            headers: {'Content-Type': 'application/json'},
            body: jsonEncode(payload),
          )
          .timeout(const Duration(seconds: 5));

      return response.statusCode == 201 || response.statusCode == 200;
    } catch (e) {
      AppLogger.error('Error sending message to studio', e);
      return false;
    }
  }

  /// Fallback stations if API is unreachable (offline mode)
  List<RadioStation> _fallbackStations() {
    return const [
      RadioStation(
        id: 'station_radiohub_live',
        name: 'RadioHub FM Ao Vivo',
        streamUrl: 'http://localhost:8000/live',
        description: 'Transmissão principal da rede RadioHub em alta fidelidade',
        primaryColor: '#3b82f6',
      ),
      RadioStation(
        id: 'station_brasil_hits',
        name: 'RadioHub Brasil Hits',
        streamUrl: 'http://localhost:8000/hits',
        description: 'Os maiores sucessos da música nacional e internacional',
        primaryColor: '#10b981',
      ),
    ];
  }
}
