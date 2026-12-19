"""
Testes unitários da Fase P5 — Estúdio e plataforma (OPER, PLAT).
Cobre P5-1, P5-2, P5-3, P5-4, P5-5, P5-6, P5-7 e P5-8.
"""

import json
import os
import socket
from unittest.mock import MagicMock

from src.network.gateway_client import AgentGatewayClient
from src.agent.voice_tracking import VoiceTrackEnvelope, VoiceTrackManager
from src.spec.log_model import DailyLog, LogItem, LogItemType
from src.agent.external_inputs import ExternalInputSwitcher, ExternalSource, GpioTriggerRouter, TcpGpioServer
from src.audio.multi_encoder import EncoderProfile, MultiEncoderManager
from src.network.rds_output import RdsOutput, format_rds_ps, format_rds_rt
from src.backend.services.user_service import UserService, hash_password, verify_password
from src.backend.station.service import StationService
from src.utils.secret_store import decrypt_secret, encrypt_secret
from src.network.telemetry_limiter import TelemetryLimiter
from src.agent.listener_messages import ListenerMessageReader
from src.agent.watch_folder import WatchFolderIngestor, prune_missing_files
from src.agent.library_sync import LibrarySyncManager
from src.backend.services.media_index_service import MediaIndexService
from src.modules.ai_voice.modules.history_narrator import HistoryNarrator


class TestP51GatewayAndQueueCommands:
    def test_gateway_dispatches_play_pause_and_queue_commands(self):
        backend = MagicMock()
        sent = []
        client = AgentGatewayClient(
            ws_url="ws://localhost:4000/api/v1/realtime/ws",
            station_id="rad-1",
            agent_token="agt-secret",
            backend=backend,
            send_fn=lambda raw: sent.append(json.loads(raw)),
        )

        # Auth payload
        auth = client.build_auth_payload()
        assert auth["role"] == "AGENT" and auth["agentToken"] == "agt-secret"

        # Play / Pause
        r1 = client.handle_incoming_message(json.dumps({"id": "c1", "type": "cmd.playback.play"}))
        assert r1["status"] == "ok"
        backend.play.assert_called_once()

        r2 = client.handle_incoming_message(json.dumps({"id": "c2", "type": "cmd.playback.pause"}))
        assert r2["status"] == "ok"
        backend.pause.assert_called_once()

        # Queue commands (antes not_implemented)
        r3 = client.handle_incoming_message(json.dumps({
            "id": "c3",
            "type": "cmd.queue.load_playlist",
            "playlistId": "pl-1",
            "tracks": [{"fileUrl": "/a.mp3"}, {"fileUrl": "/b.mp3"}],
            "append": False,
        }))
        assert r3["status"] == "ok"
        assert r3["result"]["trackCount"] == 2
        backend.clearPlaylist.assert_called_once()
        assert backend.addToPlaylist.call_count == 2

        r4 = client.handle_incoming_message(json.dumps({"id": "c4", "type": "cmd.queue.clear"}))
        assert r4["status"] == "ok"
        assert any(m["type"] == "evt.command.ack" and m["commandId"] == "c4" for m in sent)


class TestP52VoiceTracking:
    def test_record_envelope_and_insert_between_tracks(self, tmp_path):
        mgr = VoiceTrackManager(storage_dir=str(tmp_path / "vt"))
        pcm = b"\x00\x01" * 44100  # 1s mono 16-bit @ 44.1kHz
        vt_path, dur = mgr.save_pcm_recording("vt-001", pcm, sample_rate=44100, channels=1, sample_width=2)
        assert os.path.exists(vt_path)
        assert abs(dur - 1.0) < 0.05

        env = VoiceTrackEnvelope(overlap_out_ms=2500, overlap_in_ms=3500, music_duck_db=-12.0, fade_ms=200)
        assert env.music_gain_at(0, 5000) == 1.0
        assert env.music_gain_at(2500, 5000) < 0.30  # ducked
        assert env.music_gain_at(5000, 5000) == 1.0

        log = DailyLog(log_date="2026-12-14", items=[
            LogItem(title="Track A", duration_sec=200),
            LogItem(title="Track B", duration_sec=200),
        ])
        mgr.insert_between_tracks(log, after_index=0, vt_path=vt_path, duration_sec=dur, title="VT Intro B", envelope=env)
        assert len(log.items) == 3
        assert log.items[1].item_type == LogItemType.VOICE_TRACK
        assert log.items[1].metadata["overlap_in_ms"] == 3500

        # Remote upload
        rem_path = mgr.save_remote_upload("vt-remote", "fala.mp3", b"ID3fake")
        assert rem_path.endswith(".mp3") and os.path.exists(rem_path)


class TestP53ExternalInputsAndGpio:
    def test_external_switch_and_tcp_gpio_trigger(self):
        events = []
        switcher = ExternalInputSwitcher(
            play_stream_fn=lambda uri: (events.append(("play", uri)), True)[1],
            resume_local_fn=lambda: events.append(("resume", "")),
        )
        src = ExternalSource(id="sat-1", name="Rede Nacional", source_type="stream", uri="http://stream.local/rede")

        router = GpioTriggerRouter({
            "GPI:START_NETWORK": lambda _: switcher.switch_to(src),
            "GPI:END_NETWORK": lambda _: switcher.return_to_local(),
        })

        server = TcpGpioServer(router, host="127.0.0.1", port=0)
        server.start()
        try:
            with socket.create_connection(("127.0.0.1", server.port), timeout=2.0) as s:
                s.sendall(b"GPI:START_NETWORK\n")
                assert s.recv(16).strip() == b"OK"
            assert switcher.is_external_active is True

            with socket.create_connection(("127.0.0.1", server.port), timeout=2.0) as s:
                s.sendall(b"GPI:END_NETWORK\n")
                assert s.recv(16).strip() == b"OK"
            assert switcher.is_external_active is False
        finally:
            server.stop()

        assert events == [("play", "http://stream.local/rede"), ("resume", "")]


class TestP54MultiEncoderAndRds:
    def test_two_encoders_and_rds_output(self):
        chunks = {}

        class FakeEncoder:
            def __init__(self, prof):
                self.prof = prof
                self.started = False
                chunks[prof.id] = []
            def start(self): self.started = True
            def stop(self): self.started = False
            def write_pcm(self, data): chunks[self.prof.id].append(data)

        mgr = MultiEncoderManager(factory=FakeEncoder)
        mgr.add_profile(EncoderProfile(id="aac64", name="AAC 64k", url="http://ice/aac", codec="aac", bitrate_kbps=64))
        mgr.add_profile(EncoderProfile(id="mp3128", name="MP3 128k", url="http://ice/mp3", codec="mp3", bitrate_kbps=128))

        started = mgr.start_all()
        assert set(started) == {"aac64", "mp3128"}
        assert mgr.feed_pcm(b"\x01\x02" * 64) == 2
        assert len(chunks["aac64"]) == 1 and len(chunks["mp3128"]) == 1
        mgr.stop_all()
        assert mgr.active_ids == []

        sent_rds = []
        rds = RdsOutput(station_ps="RADIOHUB FM", transport=lambda b: sent_rds.append(b))
        rt = rds.send_now_playing("Queen", "Bohemian Rhapsody")
        assert format_rds_ps("RADIOHUB FM") == "RADIOHUB"
        assert rt == "Queen - Bohemian Rhapsody"
        assert b"RT=Queen - Bohemian Rhapsody" in sent_rds[0]


class TestP55UsersAndEncryptedSecrets:
    def test_user_password_hashing_and_roles(self, tmp_path):
        h = hash_password("S3nhaForte!")
        assert verify_password("S3nhaForte!", h) is True
        assert verify_password("errada", h) is False

        us = UserService(base_data_path=str(tmp_path / "profiles"))
        us.create_user("maria", password="secret123", role="PRODUCER")
        assert us.login("maria") is False  # exige senha
        assert us.authenticate("maria", "wrong") is False
        assert us.authenticate("maria", "secret123") is True
        assert us.currentRole == "PRODUCER"
        assert us.has_permission("OPERATOR") is True
        assert us.has_permission("ADMIN") is False

    def test_station_json_encrypts_passwords_at_rest(self, tmp_path):
        st_path = tmp_path / "station.json"
        svc = StationService(data_path=str(st_path))
        svc._profile.streaming.senha_stream = "MinhaSenhaUltraSecreta"
        svc._profile.streaming.senha_admin = "AdminPass999"
        assert svc.save() is True

        raw_file = st_path.read_text(encoding="utf-8")
        assert "MinhaSenhaUltraSecreta" not in raw_file
        assert "AdminPass999" not in raw_file

        # Recarrega e confirma decifragem transparente
        svc2 = StationService(data_path=str(st_path))
        assert svc2._profile.streaming.senha_stream == "MinhaSenhaUltraSecreta"
        assert svc2._profile.streaming.senha_admin == "AdminPass999"


class TestP56TelemetryLimiter:
    def test_position_1hz_and_playlist_diffs(self):
        t = [0.0]
        limiter = TelemetryLimiter(position_interval_sec=1.0, clock=lambda: t[0])

        emitted = 0
        for step in range(50):  # 5 segundos a 100 ms
            t[0] = step * 0.1
            if limiter.should_emit_position():
                emitted += 1
        assert emitted <= 6  # ~1 Hz (<= 5 msg/s)

        p1 = [{"path": "/a.mp3", "title": "A", "duration": "3:00"}, {"path": "/b.mp3", "title": "B", "duration": "3:00"}]
        assert limiter.compute_playlist_diff(p1)["mode"] == "full"
        assert limiter.compute_playlist_diff(p1)["mode"] == "noop"

        p2 = p1 + [{"path": "/c.mp3", "title": "C", "duration": "3:00"}]
        diff = limiter.compute_playlist_diff(p2)
        assert diff["mode"] == "diff"
        assert len(diff["updated"]) == 1


class TestP57TtsQueueAndListenerMessages:
    def test_listener_moderation_and_no_fake_history_facts(self):
        reader = ListenerMessageReader(blocked_words=["palavrao"])
        msgs = reader.parse_and_filter([
            {"id": "m1", "channel": "whatsapp", "fromName": "João", "content": "Manda um abraço!", "trackRequest": "Evidências", "isRead": False},
            {"id": "m2", "channel": "webchat", "fromName": "Troll", "content": "Isso é um palavrao feio", "isRead": False},
            {"id": "m3", "channel": "webchat", "fromName": "Lido", "content": "Já foi lido", "isRead": True},
        ])
        assert len(msgs) == 1
        assert "João" in reader.format_for_tts(msgs[0])
        assert "Evidências" in reader.format_for_tts(msgs[0])

        narrator = HistoryNarrator()
        assert narrator._facts == {}  # Sem dados fixos falsos (D23)


class TestP58WatchFolderAndLibrarySync:
    def test_watch_folder_ingests_and_prunes_orphans(self, tmp_path):
        idx = MediaIndexService(db_path=str(tmp_path / "media.db"))
        watch_dir = tmp_path / "ingest"
        watch_dir.mkdir()
        audio_file = watch_dir / "nova_musica.mp3"
        audio_file.write_bytes(b"fake-mp3")

        ingestor = WatchFolderIngestor(
            str(watch_dir),
            idx,
            analyzer=lambda p: {"lufs": -15.5, "true_peak_dbtp": -1.2, "cue_in_ms": 120, "intro_ms": 5000, "segue_ms": 180000},
        )
        added = ingestor.scan_once()
        assert len(added) == 1
        meta = idx.get_track_metadata(str(audio_file))
        assert meta["lufs"] == -15.5
        assert meta["cue_in_ms"] == 120

        # Remove arquivo e verifica limpeza de órfãos
        audio_file.unlink()
        removed = prune_missing_files(idx.db_path)
        assert removed == 1

    def test_library_sync_caches_for_offline_playback(self, tmp_path):
        idx = MediaIndexService(db_path=str(tmp_path / "media.db"))
        sync = LibrarySyncManager(cache_dir=str(tmp_path / "cache"), indexer=idx)

        def fake_dl(url, dest):
            with open(dest, "wb") as f:
                f.write(b"ID3offline-audio")
            return True

        synced = sync.sync_tracks(
            api_base_url="http://api.local",
            agent_token="tok",
            tracks_payload=[{
                "id": "trk-99",
                "title": "Offline Hit",
                "artist": "Band Z",
                "fileUrl": "/uploads/hit.mp3",
                "isrc": "BR-XYZ-26-00099",
            }],
            downloader=fake_dl,
        )
        assert synced == ["trk-99"]
        local = sync.get_local_path("trk-99")
        assert local is not None and os.path.exists(local)
        assert idx.get_track_metadata(local)["isrc"] == "BR-XYZ-26-00099"
