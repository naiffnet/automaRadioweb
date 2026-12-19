import 'package:flutter/material.dart';
import 'package:get/get.dart';
import '../controllers/radio_controller.dart';

class RadioPlayerScreen extends StatelessWidget {
  final RadioController controller = Get.put(RadioController());

  RadioPlayerScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: const Color(0xFF0F172A),
      appBar: AppBar(
        backgroundColor: Colors.transparent,
        elevation: 0,
        centerTitle: true,
        title: GestureDetector(
          onTap: () => _showStationPicker(context),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
            decoration: BoxDecoration(
              color: Colors.white.withOpacity(0.08),
              borderRadius: BorderRadius.circular(20),
              border: Border.all(color: Colors.white.withOpacity(0.12)),
            ),
            child: Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                const Icon(Icons.radio, size: 16, color: Color(0xFF38BDF8)),
                const SizedBox(width: 8),
                Obx(() => Text(
                      controller.currentStation?.name ?? 'RadioHub FM',
                      style: const TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: Colors.white,
                      ),
                    )),
                const SizedBox(width: 4),
                const Icon(Icons.keyboard_arrow_down, size: 18, color: Colors.white70),
              ],
            ),
          ),
        ),
        actions: [
          IconButton(
            tooltip: 'Pedir música ou enviar recado',
            icon: const Icon(Icons.chat_bubble_outline, color: Colors.white),
            onPressed: () => _showRequestDialog(context),
          ),
          IconButton(
            tooltip: 'Atualizar emissoras',
            icon: const Icon(Icons.refresh, color: Colors.white70),
            onPressed: () => controller.loadAvailableStations(),
          ),
        ],
      ),
      body: Container(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: [
              const Color(0xFF0F172A),
              const Color(0xFF020617),
            ],
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 12),
              child: Obx(() {
                if (controller.isLoading && !controller.isPlaying) {
                  return _buildLoadingState(context);
                } else if (controller.error != null && !controller.isPlaying) {
                  return _buildErrorState(context);
                }
                return _buildPlayerState(context);
              }),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildLoadingState(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const SizedBox(
          width: 80,
          height: 80,
          child: CircularProgressIndicator(
            strokeWidth: 3,
            valueColor: AlwaysStoppedAnimation<Color>(Color(0xFF38BDF8)),
          ),
        ),
        const SizedBox(height: 24),
        Text(
          controller.isBuffering ? 'Carregando transmissão...' : 'Conectando ao estúdio...',
          style: const TextStyle(color: Colors.white70, fontSize: 16),
        ),
      ],
    );
  }

  Widget _buildErrorState(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        const Icon(Icons.error_outline, size: 64, color: Color(0xFFEF4444)),
        const SizedBox(height: 16),
        Text(
          controller.error ?? 'Erro na conexão',
          textAlign: TextAlign.center,
          style: const TextStyle(color: Colors.white, fontSize: 16),
        ),
        const SizedBox(height: 20),
        ElevatedButton.icon(
          onPressed: () => controller.togglePlayPause(),
          icon: const Icon(Icons.refresh),
          label: const Text('Tentar novamente'),
          style: ElevatedButton.styleFrom(
            backgroundColor: const Color(0xFF2563EB),
            foregroundColor: Colors.white,
          ),
        ),
      ],
    );
  }

  Widget _buildPlayerState(BuildContext context) {
    return Column(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        _buildLiveBadge(),
        const SizedBox(height: 24),
        _buildStationArt(),
        const SizedBox(height: 28),
        _buildTrackMetadata(context),
        const SizedBox(height: 20),
        _buildLiveVisualizer(),
        const SizedBox(height: 32),
        _buildControls(context),
        const SizedBox(height: 24),
        _buildVolumeSlider(context),
      ],
    );
  }

  Widget _buildLiveBadge() {
    return Obx(() {
      final isPlaying = controller.isPlaying;
      return Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 5),
        decoration: BoxDecoration(
          color: isPlaying ? const Color(0xFFEF4444).withOpacity(0.15) : Colors.white10,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(
            color: isPlaying ? const Color(0xFFEF4444).withOpacity(0.4) : Colors.white24,
          ),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 8,
              height: 8,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                color: isPlaying ? const Color(0xFFEF4444) : Colors.grey,
              ),
            ),
            const SizedBox(width: 8),
            Text(
              isPlaying ? 'NO AR • AO VIVO' : 'PAUSADO',
              style: TextStyle(
                color: isPlaying ? const Color(0xFFFCA5A5) : Colors.white60,
                fontSize: 11,
                fontWeight: FontWeight.bold,
                letterSpacing: 1.2,
              ),
            ),
          ],
        ),
      );
    });
  }

  Widget _buildStationArt() {
    return Obx(() {
      final station = controller.currentStation;
      final isPlaying = controller.isPlaying;

      return Container(
        width: 220,
        height: 220,
        decoration: BoxDecoration(
          shape: BoxShape.circle,
          boxShadow: [
            BoxShadow(
              color: isPlaying ? const Color(0xFF38BDF8).withOpacity(0.25) : Colors.black45,
              blurRadius: isPlaying ? 35 : 15,
              spreadRadius: isPlaying ? 4 : 0,
            ),
          ],
          gradient: const LinearGradient(
            begin: Alignment.topLeft,
            end: Alignment.bottomRight,
            colors: [Color(0xFF1E293B), Color(0xFF0F172A)],
          ),
          border: Border.all(
            color: isPlaying ? const Color(0xFF38BDF8).withOpacity(0.5) : Colors.white12,
            width: 2,
          ),
        ),
        child: ClipOval(
          child: station?.imageUrl != null && station!.imageUrl!.startsWith('http')
              ? Image.network(
                  station.imageUrl!,
                  fit: BoxFit.cover,
                  errorBuilder: (_, __, ___) => _buildArtPlaceholder(),
                )
              : _buildArtPlaceholder(),
        ),
      );
    });
  }

  Widget _buildArtPlaceholder() {
    return const Center(
      child: Icon(
        Icons.radio,
        size: 72,
        color: Color(0xFF38BDF8),
      ),
    );
  }

  Widget _buildTrackMetadata(BuildContext context) {
    return Column(
      children: [
        Obx(() {
          final cat = controller.nowPlayingCategory;
          return Container(
            margin: const EdgeInsets.only(bottom: 8),
            padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 3),
            decoration: BoxDecoration(
              color: const Color(0xFF2563EB).withOpacity(0.2),
              borderRadius: BorderRadius.circular(12),
            ),
            child: Text(
              cat.toUpperCase(),
              style: const TextStyle(
                color: Color(0xFF60A5FA),
                fontSize: 10,
                fontWeight: FontWeight.w700,
                letterSpacing: 1.0,
              ),
            ),
          );
        }),
        Obx(() => Text(
              controller.nowPlayingTitle,
              textAlign: TextAlign.center,
              maxLines: 2,
              overflow: TextOverflow.ellipsis,
              style: const TextStyle(
                color: Colors.white,
                fontSize: 20,
                fontWeight: FontWeight.bold,
                letterSpacing: 0.2,
              ),
            )),
        const SizedBox(height: 6),
        Obx(() {
          if (controller.nowPlayingArtist.isEmpty) {
            return const SizedBox.shrink();
          }
          return Text(
            controller.nowPlayingArtist,
            textAlign: TextAlign.center,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: const TextStyle(
              color: Colors.white60,
              fontSize: 15,
              fontWeight: FontWeight.w500,
            ),
          );
        }),
      ],
    );
  }

  Widget _buildLiveVisualizer() {
    return Obx(() {
      final isPlaying = controller.isPlaying;
      final leftLevel = controller.audioLevelLeft;
      final rightLevel = controller.audioLevelRight;

      return Container(
        height: 28,
        width: 160,
        padding: const EdgeInsets.symmetric(horizontal: 12),
        decoration: BoxDecoration(
          color: Colors.white.withOpacity(0.04),
          borderRadius: BorderRadius.circular(14),
        ),
        child: Row(
          mainAxisAlignment: MainAxisAlignment.spaceEvenly,
          children: List.generate(12, (index) {
            final active = isPlaying && (index / 12) < ((leftLevel + rightLevel) / 2 + 0.3);
            return AnimatedContainer(
              duration: const Duration(milliseconds: 100),
              width: 4,
              height: active ? (index % 3 == 0 ? 20 : index % 2 == 0 ? 14 : 8) : 4,
              decoration: BoxDecoration(
                color: active ? const Color(0xFF38BDF8) : Colors.white12,
                borderRadius: BorderRadius.circular(2),
              ),
            );
          }),
        ),
      );
    });
  }

  Widget _buildControls(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.center,
      children: [
        Obx(() {
          final isFav = controller.currentStation != null &&
              controller.isFavorite(controller.currentStation!);
          return IconButton(
            icon: Icon(
              isFav ? Icons.favorite : Icons.favorite_border,
              color: isFav ? const Color(0xFFEF4444) : Colors.white60,
              size: 28,
            ),
            onPressed: () {
              if (controller.currentStation != null) {
                controller.toggleFavorite(controller.currentStation!);
              }
            },
          );
        }),
        const SizedBox(width: 24),
        Obx(() => Container(
              width: 72,
              height: 72,
              decoration: BoxDecoration(
                shape: BoxShape.circle,
                gradient: const LinearGradient(
                  colors: [Color(0xFF38BDF8), Color(0xFF2563EB)],
                ),
                boxShadow: [
                  BoxShadow(
                    color: const Color(0xFF38BDF8).withOpacity(0.4),
                    blurRadius: 20,
                    spreadRadius: 2,
                  ),
                ],
              ),
              child: IconButton(
                iconSize: 36,
                color: Colors.white,
                icon: controller.isPlaying
                    ? const Icon(Icons.pause)
                    : const Icon(Icons.play_arrow),
                onPressed: () => controller.togglePlayPause(),
              ),
            )),
        const SizedBox(width: 24),
        IconButton(
          icon: const Icon(Icons.playlist_play, color: Colors.white60, size: 28),
          onPressed: () => _showStationPicker(context),
        ),
      ],
    );
  }

  Widget _buildVolumeSlider(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
      decoration: BoxDecoration(
        color: Colors.white.withOpacity(0.04),
        borderRadius: BorderRadius.circular(20),
      ),
      child: Row(
        children: [
          Obx(() => Icon(
                controller.volume == 0 ? Icons.volume_off : Icons.volume_up,
                color: Colors.white60,
                size: 20,
              )),
          Expanded(
            child: Obx(() => SliderTheme(
                  data: SliderTheme.of(context).copyWith(
                    trackHeight: 3,
                    activeTrackColor: const Color(0xFF38BDF8),
                    inactiveTrackColor: Colors.white12,
                    thumbColor: Colors.white,
                    thumbShape: const RoundSliderThumbShape(enabledThumbRadius: 6),
                    overlayColor: const Color(0xFF38BDF8).withOpacity(0.2),
                  ),
                  child: Slider(
                    value: controller.volume,
                    onChanged: (val) => controller.setVolume(val),
                  ),
                )),
          ),
        ],
      ),
    );
  }

  void _showStationPicker(BuildContext context) {
    showModalBottomSheet(
      context: context,
      backgroundColor: const Color(0xFF0F172A),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return Container(
          padding: const EdgeInsets.symmetric(vertical: 20, horizontal: 16),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Padding(
                padding: EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                child: Text(
                  'Escolha uma Emissora',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 18,
                    fontWeight: FontWeight.bold,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Obx(() => ListView.builder(
                    shrinkWrap: true,
                    itemCount: controller.availableStations.length,
                    itemBuilder: (ctx, idx) {
                      final station = controller.availableStations[idx];
                      final isSelected = controller.currentStation?.id == station.id;

                      return ListTile(
                        leading: CircleAvatar(
                          backgroundColor: const Color(0xFF1E293B),
                          child: Icon(
                            Icons.radio,
                            color: isSelected ? const Color(0xFF38BDF8) : Colors.white60,
                            size: 20,
                          ),
                        ),
                        title: Text(
                          station.name,
                          style: TextStyle(
                            color: isSelected ? const Color(0xFF38BDF8) : Colors.white,
                            fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                          ),
                        ),
                        subtitle: Text(
                          station.description ?? station.streamUrl,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(color: Colors.white38, fontSize: 12),
                        ),
                        trailing: isSelected
                            ? const Icon(Icons.check, color: Color(0xFF38BDF8))
                            : null,
                        onTap: () {
                          Navigator.pop(ctx);
                          controller.playStation(station);
                        },
                      );
                    },
                  )),
            ],
          ),
        );
      },
    );
  }

  void _showRequestDialog(BuildContext context) {
    final nameCtrl = TextEditingController();
    final msgCtrl = TextEditingController();
    final songCtrl = TextEditingController();

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: const Color(0xFF0F172A),
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) {
        return Padding(
          padding: EdgeInsets.only(
            left: 20,
            right: 20,
            top: 24,
            bottom: MediaQuery.of(ctx).viewInsets.bottom + 24,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Interaja com a Rádio 🎙️',
                style: TextStyle(
                  color: Colors.white,
                  fontSize: 18,
                  fontWeight: FontWeight.bold,
                ),
              ),
              const SizedBox(height: 8),
              const Text(
                'Envie seu recado ou peça uma música diretamente ao estúdio!',
                style: TextStyle(color: Colors.white60, fontSize: 13),
              ),
              const SizedBox(height: 16),
              TextField(
                controller: nameCtrl,
                style: const TextStyle(color: Colors.white),
                decoration: InputDecoration(
                  hintText: 'Seu nome ou apelido',
                  hintStyle: const TextStyle(color: Colors.white38),
                  filled: true,
                  fillColor: Colors.white.withOpacity(0.06),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide.none,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: songCtrl,
                style: const TextStyle(color: Colors.white),
                decoration: InputDecoration(
                  hintText: 'Música pedida (opcional)',
                  hintStyle: const TextStyle(color: Colors.white38),
                  filled: true,
                  fillColor: Colors.white.withOpacity(0.06),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide.none,
                  ),
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: msgCtrl,
                maxLines: 2,
                style: const TextStyle(color: Colors.white),
                decoration: InputDecoration(
                  hintText: 'Mensagem ou recado para a equipe...',
                  hintStyle: const TextStyle(color: Colors.white38),
                  filled: true,
                  fillColor: Colors.white.withOpacity(0.06),
                  border: OutlineInputBorder(
                    borderRadius: BorderRadius.circular(12),
                    borderSide: BorderSide.none,
                  ),
                ),
              ),
              const SizedBox(height: 20),
              SizedBox(
                width: double.infinity,
                height: 48,
                child: ElevatedButton(
                  style: ElevatedButton.styleFrom(
                    backgroundColor: const Color(0xFF2563EB),
                    foregroundColor: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                  ),
                  onPressed: () async {
                    final name = nameCtrl.text.trim();
                    final msg = msgCtrl.text.trim();
                    final song = songCtrl.text.trim();

                    if (name.isEmpty || msg.isEmpty) {
                      Get.snackbar('Aviso', 'Preencha seu nome e a mensagem');
                      return;
                    }

                    Navigator.pop(ctx);
                    final success = await controller.sendListenerMessage(
                      name,
                      msg,
                      trackRequest: song.isNotEmpty ? song : null,
                    );

                    if (success) {
                      Get.snackbar(
                        'Enviado!',
                        'Seu recado chegou ao estúdio da rádio!',
                        backgroundColor: const Color(0xFF10B981),
                        colorText: Colors.white,
                      );
                    } else {
                      Get.snackbar(
                        'Ops',
                        'Não foi possível entregar a mensagem. Tente novamente.',
                        backgroundColor: const Color(0xFFEF4444),
                        colorText: Colors.white,
                      );
                    }
                  },
                  child: const Text(
                    'Enviar ao Estúdio',
                    style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                  ),
                ),
              ),
            ],
          ),
        );
      },
    );
  }
}
