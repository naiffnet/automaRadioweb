
import socket
import subprocess
import threading
import time


def run_poker(ports):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    ts_null = b'\x47\x1F\xFF\x10' + b'\xFF' * 184
    print("Poker: Iniciando envio de pulso...")
    for _ in range(10):
        for p in ports:
            try: sock.sendto(ts_null, ('127.0.0.1', p))
            except: pass
        time.sleep(0.5)
    sock.close()

def test_ffmpeg_startup():
    ports = [12101, 12102, 12103] # Usando portas de teste
    
    cmd = ["ffmpeg", "-hide_banner", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    for p in ports:
        # Sem probesize/analyzeduration para ver o delay
        cmd.extend(["-f", "mpegts", "-i", f"udp://127.0.0.1:{p}?listen=1&timeout=5000000"])
    
    cmd.extend(["-filter_complex", f"amix=inputs={len(ports)+1}:duration=first", "-f", "null", "-"])
    
    print(f"Executando comando: {' '.join(cmd)}")
    
    # Inicia poker em thread separada
    threading.Thread(target=run_poker, args=(ports,), daemon=True).start()
    
    start_time = time.time()
    process = subprocess.Popen(cmd, stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    
    try:
        # Aguarda até 10 segundos para ver se o FFmpeg começa a processar frames
        # (FFmpeg costuma imprimir 'frame=' ou 'size=' no stderr)
        while time.time() - start_time < 15:
            line = process.stderr.readline()
            if "Press [q] to stop" in line:
                print(f"✅ FFmpeg iniciou em {time.time() - start_time:.2f}s!")
                process.terminate()
                return
            if line:
                print(f"FFmpeg Output: {line.strip()}")
        
        print("❌ FFmpeg demorou demais para iniciar!")
        process.kill()
    except Exception as e:
        print(f"Erro: {e}")
        process.kill()

if __name__ == "__main__":
    test_ffmpeg_startup()
