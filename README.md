# TCG İSTANBUL (F-515) – 1:600 3D baskı maketi

> **Uyarı:** Kişisel, hayran yapımı bir maket çalışmasıdır. STM, TAİS, SSB, Deniz Kuvvetleri veya başka bir resmi kurumla bağlantısı yoktur.
> Gerçek geminin birebir kopyası değildir. Teknik veri veya referans olarak kullanılmamalıdır.

İstif (İ) sınıfının ilk gemisi TCG İstanbul'un 3D yazıcıda basılabilir dış görünüş maketi.
Gemi 19 Ocak 2024'te Deniz Kuvvetleri'ne teslim edildi ([STM](https://www.stm.com.tr/en/tcg-istanbul-f-515)).
22 Aralık 2026 itibarıyla sınıfın hizmetteki en yeni gemisi budur; sonraki gemiler henüz teslim edilmedi.

![ön çapraz](render_on_capraz.png)

## Ölçüler (1:600)

| | Gerçek | Maket |
|---|---|---|
| Tam boy | 113,2 m | 188,7 mm |
| En | 14,4 m | 24 mm |
| Su çekimi | 4,15 m | 6,9 mm |
| Yükseklik (omurgadan direk tepesine) | yayınlanmadı | 60,8 mm |

Stand 150 × 44 mm; standla birlikte toplam yükseklik yaklaşık 79 mm.

Boy, en ve su çekimi [STM İ sınıfı sayfasından](https://www.stm.com.tr/en/i-class-frigate). Diğer bütün oranlar fotoğraflardan göz kararı alındı.

## Emin olunmayanlar

Su altı biçimi (balb, yalpa kanatçıkları, pervane ve dümenler) tek bir tanıtım görseline ve sergi maketine dayanıyor. Kıçtan çekilmiş fotoğraf bulunamadı: hangar kapısının biçimi ve ölçüsü, can salı bidonlarının yeri ve sayısı tahmindir. Panel çizgileri, güverte kapakları, merdiven, ızgara ve bağlama noktalarının yerleri de göze uygun yerleştirildi. Sergi maketinde balbın altında görülen sonar kubbesi eklenmedi. Bordadaki kırılma çizgisinin altı bazı fotoğraflarda daha koyu görünüyor; gölge sayıldı ve boyanmadı. Panjurların ve alttaki dikdörtgenlerin yeri ve ölçüsü fotoğraftan göz kararıdır. Bot yuvası yalnız iskelede var; sancak fotoğrafında görünmüyor. Antenler ve korkuluk dikmeleri gerçek orandan kalındır, ağlar yapılmadı.

## Ayrıntılar

- Kıçtan buruna kesintisiz borda kırılma çizgisi, bordada F 515 yazıları, köprüüstü altında uzun gömme alan, can simidi
- Köprüüstü camları, cam çerçeveleri ve silecekler, kapılar, merdivenler, havalandırma ızgaraları, dolaplar, panel çizgileri
- Baş güvertede ırgatlar, zincirler, babalar, makaralar, kapaklar, dikey lançer kapakları, baş topu
- İki bordada üç dikey kahve panjur; kıç blokta her iki bordada aynı renkte birer dikdörtgen (iskelede bot yuvasının altında)
- Orta bölümde füze kutuları, bot yuvası ve bot, can salı bidonları, baca ızgaraları, radomlar, yakın savunma sistemi
- Ana direkte platformlar, tepede geniş yassı anten, radomlar, fenerler ve paneller
- Kıçta hangar kapısı, uçuş güvertesi dairesi, çizgileri ve bağlama noktaları, küpeşteler, bayrak
- Su altında balb, yalpa omurgası ve kanatçıkları, şaft, pervane, dümenler

![yakın plan 1](render_yakin_1.png)
![yakın plan 2](render_yakin_2.png)

## Parçalar

| Dosya | Parça | Baskı yönü | Boyut (mm) | Renk önerisi |
|---|---|---|---|---|
| `1_alt_govde.stl` | su altı gövdesi | ters, su hattı yüzü tablada | 182 × 22,8 × 7 | kızıl |
| `2_ust_govde.stl` | güverteye kadar gövde | su hattı yüzü tablada | 188,7 × 24 × 19,3 | gri |
| `3_on_ust_yapi.stl` | köprüüstü bloğu | alt yüzü tablada | 46,9 × 24,4 × 26,2 | gri |
| `4_arka_ust_yapi.stl` | baca ve hangar bloğu | alt yüzü tablada | 51,4 × 24,4 × 29 | gri |
| `5_ana_direk.stl` | ana direk | tabanı tablada | 17,2 × 12 × 27,5 | gri |
| `6_bas_topu.stl` | baş topu | arka yüzü tablada, namlu yukarı | 5,5 × 8,6 × 15,2 | gri |
| `7_kama.stl` | iki gövde yarısını hizalayan kama | yatık | 56 × 8 × 8 | herhangi |
| `8_stand.stl` | stand | tabanı tablada | 150 × 44,4 × 21,8 | siyah |

## Baskı ayarı

0,4 mm uç, 0,12–0,16 mm katman, 3 çevre, %15 dolgu, destek yok. Soket tavanları kısa köprü olarak basılır.
En uzun parça 188,7 mm'dir, 220 mm tablaya sığar. 180 mm tablada (A1 mini) `1_alt_govde` ve `2_ust_govde`yi 45° çevirin. Baş topu ve direk küçüktür; kenar (brim) kullanmak iyi olur.
İnce ayrıntıların (korkuluk, anten ucu, panel kabartmaları) çoğu 0,4 mm ve üstüdür; bazı uçlar 0,1 mm'ye iner ve yer yer basılmayabilir. 0,4 mm uçla dış çevreyi yavaş basın (yaklaşık 20–30 mm/s), dilimleyicide ince duvar algılamayı açın ve katmanları önizlemede kontrol edin.
Bu maket henüz basılarak denenmedi. Geçmeler sıkı gelirse pim kenarlarını hafifçe zımparalayın.

## Montaj

Bütün pimler yamuk kesitlidir (baş tarafı geniş), her parça tek yönde oturur. Boşluk her yanda yaklaşık 0,13 mm. Önce kuru deneyin, sonra yapıştırın.

1. Kamayı `1_alt_govde` içindeki yuvaya koyun; geniş ucu başa gelir.
2. `2_ust_govde`yi kamanın üstüne indirin.
3. `3_on_ust_yapi`yı güvertedeki ön pime, `4_arka_ust_yapi`yı arka pime geçirin.
4. `5_ana_direk`i köprüüstü tavanındaki pime takın.
5. `6_bas_topu`nu baş güvertedeki kaideye takın.
6. Gemiyi standdaki pime oturtun (yapıştırmayın).

![parçalar](render_parcalar.png)
![yarım kesit](render_montaj.png)

Güverteler koyu gri, su hattında siyah şerit, helikopter güvertesi çizgileri ve F 515 yazısı beyaz, panjurlar kahve, bayrak kırmızı-beyaz boyanır. Güverte çizgileri ve panel hatları STL'de sığ girinti veya alçak kabartmadır. İki üst yapı parçası arasında 0,2 mm ayrım vardır; renkli modelde bu aralık ince bir dolguyla kapatılmıştır.

## Klasörler

- `renksiz_STL/` baskı dosyaları
- `renkli_OBJ/`, `renkli_GLB/` renkli modeller (`0_istanbul_tamami` ve parça parça, montaj konumunda)
- `istanbul.py`, `istanbul_blender.py` modeli ve görselleri üreten kodlar
- `istanbul.blend`, `render_*.png`

## Yeniden üretme

```
python istanbul.py .
blender --background --factory-startup --python istanbul_blender.py -- .
```
Gereken: Python 3, `manifold3d`, `numpy`, `matplotlib`, Blender 4.2 veya üstü. Yazılar Arial Bold ile üretilir; kod yazı tipini `C:\Windows\Fonts\arialbd.ttf` yolunda arar.

## Kaynaklar

Yalnız görünüş ve ölçü için bakıldı; buradaki dosyalarda bu kaynaklara ait görsel veya model yoktur.

- https://www.stm.com.tr/en/i-class-frigate
- https://www.stm.com.tr/en/tcg-istanbul-f-515
- https://commons.wikimedia.org/wiki/File:TCG_Istanbul.jpg
- https://commons.wikimedia.org/wiki/File:TCG_%C4%B0stanbul.jpg
- https://commons.wikimedia.org/wiki/File:Scale_model_of_TCG_%C4%B0stanbul_(F-515).jpg

## Lisans

Kod MIT (`LICENSE`), modeller, görseller ve belgeler CC BY 4.0 (`LICENSE-MODELS`).
