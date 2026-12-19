"""
Testes unitários da Fase P3 — Grade e execução fiel (PROG).
Cobre P3-1, P3-2, P3-3, P3-4, P3-6, P3-7 e P3-8.
"""

import json
import pytest

from src.spec.log_model import (
    DailyLog,
    LogItem,
    LogItemType,
    LogStore,
    PlayoutMode,
    TimingMode,
    migrate_mpl_to_log,
)
from src.agent.timing_engine import TimingEngine
from src.agent.log_io import (
    export_m3u,
    import_csv,
    import_m3u,
    import_pls,
    import_xspf,
    parse_api_log,
)
from src.agent.contingency_generator import ContingencyLogGenerator, SeparationRules
from src.agent.schedule_to_log import build_bulletin_items, inject_bulletins_into_log
from src.agent.voz_do_brasil import (
    FlexibilizationRule,
    VozDoBrasilConfig,
    VozDoBrasilScheduler,
)


class TestP31LogModelAndMigration:
    def test_sqlite_roundtrip(self, tmp_path):
        store = LogStore(str(tmp_path / "logs.db"))
        log = DailyLog(
            log_date="2026-12-14",
            station_id="rad-1",
            source="API",
            items=[
                LogItem(item_type=LogItemType.MUSIC, title="Song A", artist="Artist 1", path="/a.mp3", duration_sec=200),
                LogItem(item_type=LogItemType.COMMERCIAL, title="Spot 1", artist="Cliente X", path="/s1.mp3", duration_sec=30),
                LogItem(item_type=LogItemType.JINGLE, title="Vinheta", path="/v.mp3", duration_sec=8, timing_mode=TimingMode.HARD_FIXED, scheduled_time_sec=3600),
            ],
        )
        store.save_log(log)
        loaded = store.load_log("2026-12-14", "rad-1")
        assert loaded is not None
        assert len(loaded.items) == 3
        assert loaded.items[0].title == "Song A"
        assert loaded.items[1].item_type == LogItemType.COMMERCIAL
        assert loaded.items[2].timing_mode == TimingMode.HARD_FIXED
        assert loaded.items[2].scheduled_time_sec == 3600.0
        assert "2026-12-14" in store.list_dates("rad-1")

    def test_migrate_mpl_json_without_loss(self, tmp_path):
        mpl = tmp_path / "legacy.mpl"
        mpl.write_text(
            json.dumps([
                {"path": "/music/track1.mp3", "title": "Track 1", "artist": "Band A", "duration": 210, "category": "MUSIC"},
                {"path": "/jingles/id.mp3", "title": "ID 1", "duration": 10, "category": "vinheta"},
                {"path": "", "title": "TTS Intro", "type": "ai_task", "duration": 15},
            ]),
            encoding="utf-8",
        )
        log = migrate_mpl_to_log(str(mpl), "2026-12-14")
        assert len(log.items) == 3
        assert log.source == "MPL_MIGRATED"
        assert log.items[0].item_type == LogItemType.MUSIC
        assert log.items[1].item_type == LogItemType.JINGLE
        assert log.items[2].item_type == LogItemType.VOICE_TRACK
        assert log.items[0].duration_sec == 210.0

    def test_migrate_mpl_text_lines(self, tmp_path):
        mpl = tmp_path / "lines.mpl"
        mpl.write_text("# comment\n/music/a.mp3\n/music/b.mp3\n", encoding="utf-8")
        log = migrate_mpl_to_log(str(mpl), "2026-12-14")
        assert len(log.items) == 2
        assert log.items[0].path == "/music/a.mp3"


class TestP32TimingEngine:
    def test_24h_simulation_hard_starts_and_no_overlap(self):
        items = []
        # 24 horas: a cada hora um hard start (topo da hora) + 18 músicas de ~210 s (excesso proposital)
        for hour in range(24):
            items.append(
                LogItem(
                    item_type=LogItemType.JINGLE,
                    title=f"Top of Hour {hour:02d}:00",
                    duration_sec=10.0,
                    timing_mode=TimingMode.HARD_FIXED,
                    scheduled_time_sec=float(hour * 3600),
                )
            )
            for m in range(18):
                items.append(
                    LogItem(
                        item_type=LogItemType.MUSIC,
                        title=f"H{hour:02d}-M{m:02d}",
                        duration_sec=210.0,
                        droppable=(m >= 15),
                    )
                )

        fillers = [LogItem(item_type=LogItemType.FILLER, title="Instrumental Filler", duration_sec=60.0)]
        engine = TimingEngine(fillers=fillers)
        log = DailyLog(log_date="2026-12-14", items=items)
        events = engine.simulate_day(log, start_time_sec=0.0)

        # Verifica todos os hard starts a +-1 s
        hard_events = [e for e in events if e.timing_mode == TimingMode.HARD_FIXED.value]
        assert len(hard_events) == 24
        for ev in hard_events:
            assert abs(ev.actual_start_sec - ev.scheduled_time_sec) <= 1.0

        # Verifica nenhuma sobreposição
        for a, b in zip(events, events[1:]):
            assert a.actual_end_sec <= b.actual_start_sec + 1e-6

    def test_backtiming_inserts_filler_before_fixed(self):
        items = [
            LogItem(item_type=LogItemType.MUSIC, title="M1", duration_sec=180.0),
            LogItem(
                item_type=LogItemType.EVENT,
                title="Jornal",
                duration_sec=300.0,
                timing_mode=TimingMode.HARD_FIXED,
                scheduled_time_sec=300.0,
            ),
        ]
        fillers = [LogItem(item_type=LogItemType.FILLER, title="Bed Filler", duration_sec=60.0)]
        engine = TimingEngine(fillers=fillers)
        log = engine.project(DailyLog(log_date="2026-12-14", items=items))
        filler_items = [i for i in log.items if i.item_type == LogItemType.FILLER]
        assert len(filler_items) == 2  # 120s de lacuna preenchidos por 2 fillers de 60s
        assert log.items[-1].projected_start_sec == 300.0


class TestP33AutomationModes:
    def test_playout_mode_transitions(self):
        from src.backend.backend import Backend
        from src.network.remote_security import resolve_command

        b = Backend.__new__(Backend)
        # Simula sinal Qt sem precisar instanciar o backend inteiro
        emitted = []
        b._playout_mode = "AUTO"
        b.playoutModeChanged = type("Sig", (), {"emit": lambda self, v: emitted.append(v)})()

        assert b.playoutMode == "AUTO"
        assert b.setPlayoutMode("ASSIST") is True
        assert b.playoutMode == "ASSIST"
        assert b.setPlayoutMode("MANUAL") is True
        assert b.playoutMode == "MANUAL"
        assert b.setPlayoutMode("INVALID") is False
        assert emitted == ["ASSIST", "MANUAL"]

        # Allowlist remota
        path, args = resolve_command("setPlayoutMode", ["ASSIST"])
        assert path == "setPlayoutMode"
        assert args == ["ASSIST"]


class TestP34LogIO:
    def test_m3u_import_and_export(self):
        raw = "#EXTM3U\n#EXTINF:215,Queen - Bohemian Rhapsody\n/music/queen.mp3\n#EXTINF:180,Solo Track\n/music/solo.mp3\n"
        log = import_m3u(raw, log_date="2026-12-14")
        assert len(log.items) == 2
        assert log.items[0].artist == "Queen"
        assert log.items[0].title == "Bohemian Rhapsody"
        assert log.items[0].duration_sec == 215.0

        exported = export_m3u(log)
        assert "#EXTM3U" in exported
        assert "Queen - Bohemian Rhapsody" in exported
        assert "/music/queen.mp3" in exported

    def test_pls_csv_xspf_and_api_parsers(self):
        pls = "[playlist]\nNumberOfEntries=1\nFile1=/a.mp3\nTitle1=Art - Song\nLength1=120\n"
        assert len(import_pls(pls).items) == 1

        csv_txt = "title,artist,path,duration_sec,category,scheduled_time,timing_mode\nSpot A,Marca,/s.mp3,30,COMMERCIAL,12:00:00,hard\n"
        c_log = import_csv(csv_txt)
        assert len(c_log.items) == 1
        assert c_log.items[0].item_type == LogItemType.COMMERCIAL
        assert c_log.items[0].timing_mode == TimingMode.HARD_FIXED
        assert c_log.items[0].scheduled_time_sec == 43200.0

        xspf = '<?xml version="1.0"?><playlist xmlns="http://xspf.org/ns/0/"><trackList><track><location>/x.mp3</location><title>X</title><creator>Y</creator><duration>180000</duration></track></trackList></playlist>'
        x_log = import_xspf(xspf)
        assert len(x_log.items) == 1
        assert x_log.items[0].duration_sec == 180.0

        api_payload = {
            "radioId": "r1",
            "date": "2026-12-14",
            "items": [
                {"id": "1", "title": "T1", "artist": "A1", "category": "MUSIC", "durationSec": 200, "fileUrl": "/t1.mp3", "isExactTiming": True, "scheduledTime": "08:00:00"}
            ],
        }
        a_log = parse_api_log(api_payload)
        assert len(a_log.items) == 1
        assert a_log.items[0].timing_mode == TimingMode.HARD_FIXED
        assert a_log.items[0].scheduled_time_sec == 28800.0


class TestP36ContingencyGenerator:
    def test_offline_generates_3h_respecting_separation(self):
        tracks = [
            {"id": f"t{i}", "title": f"Song {i}", "artist": f"Artist {i}", "category": ["A", "B", "C"][i % 3], "duration_sec": 180.0, "path": f"/m/{i}.mp3"}
            for i in range(45)
        ] + [
            {"id": f"j{i}", "title": f"Vinheta {i}", "artist": "Radio", "category": "JINGLE", "duration_sec": 10.0, "path": f"/j/{i}.mp3"}
            for i in range(5)
        ]
        gen = ContingencyLogGenerator(
            rules=SeparationRules(artist_separation_min=60, title_separation_min=180),
            offline_threshold_min=10.0,
            seed=42,
        )
        assert gen.should_activate(12.0) is True
        assert gen.should_activate(5.0) is False

        log = gen.generate(tracks, hours=3.0, log_date="2026-12-14")
        total_dur = sum(i.duration_sec for i in log.items)
        assert total_dur >= 3 * 3600

        # Verifica separação de artista em músicas
        last_seen = {}
        for item in log.items:
            if item.item_type == LogItemType.MUSIC:
                t = item.projected_start_sec or 0.0
                if item.artist in last_seen:
                    assert (t - last_seen[item.artist]) >= 3600.0 - 1e-3
                last_seen[item.artist] = t


class TestP37ScheduleToLog:
    def test_news_and_weather_become_log_items(self):
        news = [{"time": "08:00", "enabled": True, "days": [0, 1, 2, 3, 4], "category": "brasil", "duration_sec": 120, "hard": True}]
        weather = [{"time": "08:30", "enabled": True, "days": [0, 1, 2, 3, 4], "city": "Curitiba", "duration_sec": 45}]
        items = build_bulletin_items(news, weather, weekday=0)
        assert len(items) == 2
        assert items[0].item_type == LogItemType.NEWS
        assert items[0].timing_mode == TimingMode.HARD_FIXED
        assert items[1].item_type == LogItemType.WEATHER

        base = DailyLog(log_date="2026-12-14", items=[
            LogItem(title="M1", duration_sec=200, projected_start_sec=28000),
            LogItem(title="M2", duration_sec=200, projected_start_sec=32000),
        ])
        inject_bulletins_into_log(base, news, weather, weekday=0)
        types = [i.item_type for i in base.items]
        assert LogItemType.NEWS in types and LogItemType.WEATHER in types


class TestP38VozDoBrasil:
    def test_default_weekday_hard_start_and_return(self):
        sched = VozDoBrasilScheduler(VozDoBrasilConfig())
        # 2026-12-14 é segunda-feira
        item = sched.build_item_for_date("2026-12-14")
        assert item is not None
        assert item.item_type == LogItemType.VOZ_DO_BRASIL
        assert item.timing_mode == TimingMode.HARD_FIXED
        assert item.scheduled_time_sec == 19 * 3600.0
        assert item.duration_sec == 3600.0

        # Sábado (2026-12-19) não tem Voz do Brasil
        assert sched.build_item_for_date("2026-12-19") is None

        # Simulação com TimingEngine: entra às 19:00 e volta à grade às 20:00
        log = DailyLog(
            log_date="2026-12-14",
            items=[
                LogItem(title="Antes", duration_sec=200.0, projected_start_sec=18 * 3600 + 58 * 60),
                LogItem(title="Depois", duration_sec=200.0, projected_start_sec=20 * 3600 + 10),
            ],
        )
        sched.inject_into_log(log)
        events = TimingEngine().simulate_day(log, start_time_sec=18 * 3600 + 58 * 60)
        voz = [e for e in events if e.item_type == LogItemType.VOZ_DO_BRASIL.value][0]
        assert voz.actual_start_sec == 19 * 3600.0
        assert voz.actual_end_sec == 20 * 3600.0
        after = events[events.index(voz) + 1]
        assert after.title == "Depois"
        assert after.actual_start_sec == 20 * 3600.0

    def test_flexibilization_and_dispensation(self):
        cfg = VozDoBrasilConfig()
        cfg.set_override(FlexibilizationRule(date="2026-12-14", start_time="20:30", reason="Jogo da Seleção"))
        cfg.set_override(FlexibilizationRule(date="2026-12-15", dispensed=True, reason="Feriado"))
        sched = VozDoBrasilScheduler(cfg)

        flex = sched.build_item_for_date("2026-12-14")
        assert flex is not None
        assert flex.scheduled_time_sec == 20 * 3600 + 30 * 60
        assert sched.build_item_for_date("2026-12-15") is None
