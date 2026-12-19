import time

import vlc


def test_vlc_devices():
    print("--- Teste de Enumeração de Dispositivos VLC ---")
    instance = vlc.Instance()
    player = instance.media_player_new()
    
    # Tenta enumerar no player
    print("\n[Player] Tentando enumeração via player...")
    mods = player.audio_output_device_enum()
    if mods:
        curr = mods
        count = 0
        while curr:
            try:
                device_id = curr.contents.device.decode('utf-8', 'ignore')
                description = curr.contents.description.decode('utf-8', 'ignore')
                print(f"  - Device: {description} (ID: {device_id})")
                count += 1
            except Exception as e:
                print(f"  ! Erro ao ler item: {e}")
            curr = curr.contents.next
        vlc.libvlc_audio_output_device_list_release(mods)
        print(f"Total encontrado: {count}")
    else:
        print("Nenhum dispositivo encontrado via player.audio_output_device_enum()")

    # Tenta enumerar via Instance (VLC 3.0+)
    print("\n[Instance] Tentando enumeração via instance.audio_output_enumerate_devices()...")
    try:
        outputs = instance.audio_output_enumerate_devices()
        if outputs:
            curr = outputs
            count = 0
            while curr:
                try:
                    name = curr.contents.name.decode('utf-8', 'ignore')
                    description = curr.contents.description.decode('utf-8', 'ignore')
                    print(f"  - Output: {description} (Name: {name})")
                    count += 1
                except: pass
                curr = curr.contents.next
            vlc.libvlc_audio_output_list_release(outputs)
            print(f"Total encontrado: {count}")
        else:
            print("Nenhum output encontrado via instance.audio_output_enumerate_devices()")
    except Exception as e:
        print(f"Erro ao usar instance.audio_output_enumerate_devices(): {e}")

if __name__ == "__main__":
    test_vlc_devices()
