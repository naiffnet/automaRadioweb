import 'package:get/get.dart';
import 'package:just_audio/just_audio.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../models/radio_station.dart';
import '../services/radio_api_service.dart';
import '../services/realtime_service.dart';
import '../utils/logger.dart';

class RadioController extends GetxController {
  final _audioPlayer = AudioPlayer();
  final _apiService = RadioApiService();
  final _realtimeService = RealtimeService();

  final _currentStation = Rx<RadioStation?>(null);
  final _isPlaying = false.obs;
  final _volume = 1.0.obs;
  final _isLoading = false.obs;
  final _isBuffering = false.obs;
  final _error = Rx<String?>(null);
  final _currentMetadata = Rx<Map<String, dynamic>>({});
  final _favoriteStations = <RadioStation>[].obs;
  final _availableStations = <RadioStation>[].obs;

  // Real-time track & audio levels telemetry
  final _nowPlayingTitle = 'Rádio Ao Vivo'.obs;
  final _nowPlayingArtist = ''.obs;
  final _nowPlayingCategory = 'MUSIC'.obs;
  final _audioLevelLeft = 0.0.obs;
  final _audioLevelRight = 0.0.obs;

  RadioStation? get currentStation => _currentStation.value;
  bool get isPlaying => _isPlaying.value;
  double get volume => _volume.value;
  bool get isLoading => _isLoading.value;
  bool get isBuffering => _isBuffering.value;
  String? get error => _error.value;
  Map<String, dynamic> get currentMetadata => _currentMetadata.value;
  List<RadioStation> get favoriteStations => _favoriteStations;
  List<RadioStation> get availableStations => _availableStations;

  String get nowPlayingTitle => _nowPlayingTitle.value;
  String get nowPlayingArtist => _nowPlayingArtist.value;
  String get nowPlayingCategory => _nowPlayingCategory.value;
  double get audioLevelLeft => _audioLevelLeft.value;
  double get audioLevelRight => _audioLevelRight.value;

  @override
  void onInit() {
    super.onInit();
    _setupAudioPlayerListeners();
    _setupRealtimeListeners();
    loadAvailableStations();
    _loadLastStation();
    _loadFavoriteStations();
  }

  @override
  void onClose() {
    _realtimeService.disconnect();
    _audioPlayer.dispose();
    super.onClose();
  }

  void _setupAudioPlayerListeners() {
    _audioPlayer.playbackEventStream.listen(
      (event) {
        _isPlaying.value = event.processingState == ProcessingState.ready && _audioPlayer.playing;
        _isBuffering.value = event.processingState == ProcessingState.buffering ||
            event.processingState == ProcessingState.loading;

        if (event.processingState == ProcessingState.completed ||
            event.processingState == ProcessingState.idle) {
          _isPlaying.value = false;
        }
      },
      onError: (error) {
        _error.value = 'Erro na reprodução: $error';
        _isPlaying.value = false;
        Get.snackbar('Erro', _error.value!);
      },
    );

    // Fallback ICY metadata if stream carries it
    _audioPlayer.icyMetadataStream.listen((metadata) {
      if (metadata?.info?.title != null && _nowPlayingArtist.isEmpty) {
        final rawTitle = metadata!.info!.title!;
        if (rawTitle.contains(' - ')) {
          final parts = rawTitle.split(' - ');
          _nowPlayingArtist.value = parts[0].trim();
          _nowPlayingTitle.value = parts.sublist(1).join(' - ').trim();
        } else {
          _nowPlayingTitle.value = rawTitle;
        }
      }
    });
  }

  void _setupRealtimeListeners() {
    _realtimeService.onTrackStarted = (track) {
      _nowPlayingTitle.value = track['title']?.toString() ?? 'Ao Vivo';
      _nowPlayingArtist.value = track['artist']?.toString() ?? '';
      _nowPlayingCategory.value = track['category']?.toString() ?? 'MUSIC';
      _currentMetadata.value = track;
    };

    _realtimeService.onPlaybackStateChanged = (state) {
      if (state == 'STOPPED') {
        _isBuffering.value = false;
      }
    };

    _realtimeService.onAudioLevels = (left, right) {
      _audioLevelLeft.value = left;
      _audioLevelRight.value = right;
    };
  }

  /// Loads stations from RadioHub API
  Future<void> loadAvailableStations() async {
    try {
      final stations = await _apiService.getPublicStations();
      _availableStations.assignAll(stations);
      if (_currentStation.value == null && stations.isNotEmpty) {
        _currentStation.value = stations.first;
      }
    } catch (e) {
      AppLogger.error('Error loading available stations', e);
    }
  }

  Future<void> playStation(RadioStation station, {int retryCount = 3}) async {
    try {
      _isLoading.value = true;
      _error.value = null;
      _currentStation.value = station;

      // Connect to Realtime Gateway for this station
      _realtimeService.connect(station.id);

      await _audioPlayer.setUrl(station.streamUrl);
      await _audioPlayer.play();
      _saveLastStation(station);
    } catch (e) {
      String errorMessage = 'Não foi possível reproduzir a rádio';
      if (e.toString().contains('Connection refused')) {
        errorMessage = 'Servidor de streaming indisponível no momento';
      } else if (e.toString().contains('No Internet')) {
        errorMessage = 'Sem conexão com a Internet';
        if (retryCount > 0) {
          await Future.delayed(const Duration(seconds: 2));
          return playStation(station, retryCount: retryCount - 1);
        }
      }
      _error.value = errorMessage;
      Get.snackbar('Erro', _error.value!);
      AppLogger.error('Error playing station', e);
    } finally {
      _isLoading.value = false;
    }
  }

  Future<void> togglePlayPause() async {
    try {
      if (_audioPlayer.playing) {
        await _audioPlayer.pause();
      } else if (_currentStation.value != null) {
        _error.value = null;
        _isLoading.value = true;
        await _audioPlayer.play();
      } else if (_availableStations.isNotEmpty) {
        await playStation(_availableStations.first);
      } else {
        Get.snackbar('Aviso', 'Nenhuma estação disponível para reprodução');
      }
    } catch (e) {
      _error.value = 'Erro ao controlar reprodução';
      Get.snackbar('Erro', _error.value!);
      AppLogger.error('Error toggling playback', e);
    } finally {
      _isLoading.value = false;
    }
  }

  Future<void> setVolume(double value) async {
    try {
      _volume.value = value.clamp(0.0, 1.0);
      await _audioPlayer.setVolume(_volume.value);
    } catch (e) {
      AppLogger.error('Error setting volume', e);
    }
  }

  Future<void> stop() async {
    try {
      _isLoading.value = true;
      await _audioPlayer.stop();
      _realtimeService.disconnect();
      _error.value = null;
      _isPlaying.value = false;
      _isBuffering.value = false;
    } catch (e) {
      AppLogger.error('Error stopping playback', e);
    } finally {
      _isLoading.value = false;
    }
  }

  /// Sends a listener request to the station studio
  Future<bool> sendListenerMessage(String name, String content, {String? trackRequest}) async {
    if (_currentStation.value == null) return false;

    return await _apiService.sendListenerMessage(
      radioId: _currentStation.value!.id,
      fromName: name,
      content: content,
      trackRequest: trackRequest,
    );
  }

  Future<void> _saveLastStation(RadioStation station) async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString('lastStationId', station.id);
    await prefs.setString('lastStationUrl', station.streamUrl);
    if (station.imageUrl != null) {
      await prefs.setString('lastStationImage', station.imageUrl!);
    }
    await prefs.setString('lastStationName', station.name);
  }

  Future<void> _loadLastStation() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final lastStationUrl = prefs.getString('lastStationUrl');
      final lastStationImage = prefs.getString('lastStationImage');
      final lastStationName = prefs.getString('lastStationName');
      final lastStationId = prefs.getString('lastStationId') ?? 'default';

      if (lastStationUrl != null && lastStationName != null) {
        final lastStation = RadioStation(
          id: lastStationId,
          name: lastStationName,
          streamUrl: lastStationUrl,
          imageUrl: lastStationImage,
        );
        _currentStation.value = lastStation;
      }
    } catch (e) {
      AppLogger.error('Error loading last station', e);
    }
  }

  Future<void> _loadFavoriteStations() async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final favoritesList = prefs.getStringList('favoriteStations') ?? [];
      _favoriteStations.clear();

      for (var stationKey in favoritesList) {
        try {
          final stationJson = prefs.getString(stationKey);
          if (stationJson != null) {
            final Map<String, dynamic> stationMap =
                Map<String, dynamic>.from(stationJson as Map);
            final station = RadioStation.fromJson(stationMap);
            if (!_favoriteStations.any((s) => s.streamUrl == station.streamUrl)) {
              _favoriteStations.add(station);
            }
          }
        } catch (e) {
          await prefs.remove(stationKey);
        }
      }
    } catch (e) {
      AppLogger.error('Error loading favorite stations', e);
    }
  }

  Future<void> toggleFavorite(RadioStation station) async {
    try {
      final prefs = await SharedPreferences.getInstance();
      final stationKey = 'station_${station.streamUrl}';
      final favoritesList = prefs.getStringList('favoriteStations') ?? [];

      if (_favoriteStations.any((s) => s.streamUrl == station.streamUrl)) {
        _favoriteStations.removeWhere((s) => s.streamUrl == station.streamUrl);
        favoritesList.remove(stationKey);
        await prefs.remove(stationKey);
      } else {
        _favoriteStations.add(station);
        favoritesList.add(stationKey);
        await prefs.setString(stationKey, station.toJson().toString());
      }

      await prefs.setStringList('favoriteStations', favoritesList);
    } catch (e) {
      AppLogger.error('Error toggling favorite', e);
      Get.snackbar('Erro', 'Não foi possível atualizar os favoritos');
    }
  }

  bool isFavorite(RadioStation station) {
    return _favoriteStations.any((s) => s.streamUrl == station.streamUrl);
  }
}
