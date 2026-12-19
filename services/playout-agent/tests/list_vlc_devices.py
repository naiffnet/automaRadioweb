import time

import vlc


def list_vlc_output_devices():
    instance = vlc.Instance()
    player = instance.media_player_new()
    
    # Needs to be playing or have been playing to get devices sometimes, 
    # but we can try getting the list directly from the instance or player.
    mods = player.audio_output_device_enum()
    if mods:
        print("Dispositivos de Saída (VLC):")
        curr = mods
        while curr:
            device = curr.contents.device
            description = curr.contents.description
            print(f"- Description: {description.decode('utf-8', 'ignore')}, ID: {device.decode('utf-8', 'ignore')}")
            curr = curr.contents.next
        vlc.libvlc_audio_output_device_list_release(mods)
    else:
        print("Nenhum dispositivo de saída encontrado pelo VLC.")

if __name__ == "__main__":
    list_vlc_output_devices()
