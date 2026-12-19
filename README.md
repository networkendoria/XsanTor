# XsanTor

Minecraft Java **1.21.5** icin FPS ve PvP odakli sade texture pack.

## Ozellikler

- **Kisa esyalar:** Kilic, balta, kazma, kurek, capa (tum malzemeler) ve yay, arbalet, olta, mizrak, topuz gripleri daha kucuk cizildi. Darbe alani degismez, sadece ekranda daha az yer kaplar.
- **Temiz ekran:** Vinyet, kabak bulanikligi, mide bulantisi, kar bulanikligi, dürbün cercevesi ve saldiri gostergesi kaldirildi.
- **Azaltilmis efektler:** Dusuk ates, minik parcaciklar (duman, patlama, su sicramasi, kilic izi), sabit ve cok hafif buyu parlamasi, hafif su alti tonu.
- **Sade HUD:** Seffaf ince hotbar, turkuaz secim cercevesi, sade kalp/zirh/aclik ikonlari, ince XP cubugu.
- **Sade bloklar:** Tas, cobblestone, toprak, cimen, kum, cakil, derin tas, oak, glass ve diger temel bloklar duz ve ferah renklerde.
- **FPS:** Buyuk kaplama dosyalari (256x256) seffaf/kucuk dosyalarla degistirildi, parcaciklar kucultuldu, ates animasyonu azaltildi.

## Kurulum

1. `XsanTor.zip` dosyasini indir (veya `XsanTor/` klasorunu kopyala).
2. Minecraft'i ac: **Secenekler -> Kaynak Paketleri -> Paket Klasorunu Ac**.
3. Zip'i (veya `XsanTor` klasorunu) bu klasore at.
4. Paketi sec ve etkinlestir.

## Gelistirme

Tum dosyalar `build_pack.py` tarafindan uretilir. Harici kutuphane gerekmez:

```bash
python3 build_pack.py
```

Bu komut `XsanTor/` klasorunu, `XsanTor.zip` dosyasini ve `preview_*.png` onizleme gorsellerini yeniden uretir.

## Yapi

- `assets/minecraft/textures/item/` - kisa esya gripleri
- `assets/minecraft/textures/block/` - sade bloklar ve dusuk ates
- `assets/minecraft/textures/gui/sprites/hud/` - hotbar, nisan isareti, kalpler, XP bari
- `assets/minecraft/textures/misc/` - kaldirilan/hafifletilen kaplamalar ve parlama
- `assets/minecraft/textures/particle/` - kucultulmus parcaciklar
