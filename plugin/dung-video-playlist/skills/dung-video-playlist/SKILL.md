---
name: "dung-video-playlist"
description: "Dựng video từ MP3 + ảnh nền ngay trên máy Windows (playlist có danh sách bài, playlist nền động, hoặc 1 bài mẫu ost_bac), hỗ trợ nhân vật chuyển động nhẹ từng bộ phận, lời bài hát ASS, logo kênh, nút Suscríbete, viết tiêu đề/mô tả YouTube và bộ nhận diện kênh."
---

# Dựng video playlist (MP3 + ảnh nền → MP4)

Mọi mẫu đều có: ảnh nền phủ suốt video, tiêu đề playlist ở một bên, danh sách bài đánh dấu bài đang phát, tên kênh ở góc dưới và thanh spectrum nhún theo nhạc.

Từ 30/11/2026, MỌI mẫu (4 mẫu danh sách và 2 playlist nền động) tự có thêm 3 thứ, xem mục "Lời bài hát, logo kênh, nút Suscríbete":
- Lời bài hát chạy trên màn hình nếu cạnh MP3 có file lời cùng tên.
- Logo kênh đang dùng cố định ở góc trên.
- Nút "SUSCRÍBETE" hiện định kỳ ngay dưới logo.

Kênh đang dùng: **Boleros con Canas** (@BolerosConCanas). Hồ sơ nằm ở `_cong_cu\kenh.json`; ảnh nằm trong `Dung video\Bo nhan dien kenh\Boleros con Canas\`.

**Render trực tiếp trên máy người dùng (Windows):** Agent chạy trực tiếp `python -I dung_video.py` tại `%USERPROFILE%\Videos\AI Music\Dung video\_cong_cu\` để phân tích, dựng khung hình và chạy render (hoặc để người dùng bấm đúp `Render video.bat`), không tốn token đẩy file qua cloud.

Muốn playlist **không có danh sách bài** (nền từng bài, tên bài hiện lúc đầu bài, thẻ mở đầu to): xem mục "Playlist nền động".

Từ 09/12/2026: **nhân vật chuyển động nhẹ** từ ảnh tĩnh (bồng bềnh, thở, tóc/áo lay như gió, bụi sáng bay lên) bật được cho MỌI mẫu bằng `"chuyen_dong": true`, và có **mẫu `ost_bac`** (học từ "Ascending - Liv: Empyrea OST") cho 1 bài hoặc playlist. Xem mục "Nhân vật chuyển động nhẹ và mẫu ost_bac".

Từ 20/12/2026 (**v1.4.0**): **hiệu ứng mở đầu 10s giới thiệu kênh & chủ đề (`intro_kenh`)** bật được cho MỌI mẫu (phong cách cổ điển lãng mạn Bolero/Balada: nền mờ → biểu trưng kênh giữa khung kèm 4 tia chéo vàng mảnh → lấy nét dần → thẻ bài nhung tối viền vàng). Xem mục "Hiệu ứng mở đầu giới thiệu kênh & chủ đề (`intro_kenh`)".

Từ 08/12/2026 skill KHÔNG còn hướng dẫn mẫu MV và video làm nền (người dùng đã bỏ). Người dùng chỉ đưa 1 bài: dùng mẫu `ost_bac` (`"mode": "bai_le"`) và nói rõ đã chọn mẫu đó. Người dùng đưa file video làm nền: hỏi lại họ muốn làm gì.

## Bảng chọn mẫu nhanh (học từ 13 video mẫu)

| Người dùng muốn | `mode` | `style` / `kieu` | Học từ |
|---|---|---|---|
| Playlist có danh sách bài | (playlist) | `tim_vang`, `album_co_dien`, `sang_lang_man`, `gospel_banner` | 6 video mẫu đợt đầu |
| Playlist dài, mỗi bài một cảnh, tên bài hiện lúc đầu bài, cánh hoa rơi | `playlist_dong` | `bolero_tieu_de` | 10 BOLEROS ROMÁNTICOS INOLVIDABLES |
| Playlist dài, thẻ mở đầu chữ vàng 3D, khẩu hiệu và nút đăng ký hiện lâu lâu | `playlist_dong` | `bolero_mo_dau` | BOLEROS ROMÁNTICOS 58 Minutos |
| 1 bài hoặc playlist: nhân vật chuyển động nhẹ, tông bạc-tím (nền tối: tông ấm), tên bài CHỮ HOA to + hoa văn trái tim, nốt nhạc bay, chữ khổng lồ mờ, vân sóng trôi | `bai_le` / `playlist_dong` | `ost_bac` | Ascending - Liv: Empyrea OST (Punishing: Gray Raven) |

Mọi mẫu trong bảng: thêm `"chuyen_dong": true` để nhân vật chuyển động nhẹ (`ost_bac` tự bật).

Ở `playlist_dong`, khoá chọn mẫu là `kieu`. Ở playlist có danh sách bài, khoá chọn mẫu là `style`.

## Các mẫu (`style` trong project.json)

| `style` | Học từ video | Dáng vẻ | Hợp khi |
|---|---|---|---|
| `tim_vang` (mặc định) | Canciones Para Dedicar | Dòng 1 serif vàng + dòng 2 viết tay trắng kèm tim. Danh sách "1." có đường kẻ, bài đang phát có biểu tượng nhịp tim hồng. Cột vàng có phản chiếu. | Tình ca, dưới 10 bài, nền tối |
| `album_co_dien` | Voces del Corazón, Baladas Mexicanas, Colección de Oro | Dòng nhỏ giãn chữ (`kicker`) + tiêu đề CHỮ HOA serif (dòng 1 kem, dòng 2 vàng) + dòng phụ giãn chữ giữa đường kẻ. Danh sách "01" gọn, bài đang phát có mũi tên và chữ vàng. Vạch trắng mảnh ở đáy, dưới chân nhân vật. | "Álbum completo", nhiều bài (≤15 một cột), nền tối |
| `sang_lang_man` | Tocan el Alma, Recuerdos de Amor | Nền sáng phủ lớp kem, chữ đỏ rượu. Dòng 1 serif thường + dòng 2 viết tay lớn. Tên bài VIẾT HOA kèm 1 dòng chú thích nghiêng. Đĩa than đánh dấu bài đang phát. Câu trích dẫn chữ viết tay ở góc dưới, có thể thêm nhãn LIVE. | **Ảnh nền sáng** ở phía chữ (hoàng hôn, ban ngày). Nền tối sẽ bị mờ đục. |
| `gospel_banner` | Empieza Tu Día Con Dios | Tiêu đề CHỮ HOA trắng + vàng, băng rôn viền vàng chứa `subtitle` (vd "20 CANCIONES GOSPEL"). Danh sách "01." chữ không chân, tự chia 2 cột khi trên 10 bài, bài đang phát có tim đỏ. Câu trích dẫn (viết tay + dòng HOA vàng), nút SUBSCRIBE, vạch trắng trải ngang đáy. | Gospel, tuyển tập dài (≤20 bài) |

Nếu người dùng không nói mẫu nào: chọn theo bảng (số bài, thể loại, độ sáng phía chữ của ảnh nền) và nói rõ đã chọn mẫu nào. Người dùng có thể gọi theo tên mẫu hoặc theo tên video gốc (vd "kiểu Voces del Corazón").

Cách chia việc (tiết kiệm token):
- **Agent:** phân tích audio, đặt tiêu đề, tạo rig chuyển động (nếu cần), chạy `build` tạo khung hình PNG và `render_plan.json` trực tiếp trong thư mục dự án trên máy.
- **Máy người dùng (FFmpeg cục bộ):** chạy `python -I dung_video.py render <project_dir>` hoặc người dùng bấm đúp `Render video.bat` để ghép video 1080p ngay trên máy.

## Vị trí trên máy người dùng

Thư mục làm việc chuẩn trên máy Windows hiện tại:
```
%USERPROFILE%\Videos\AI Music\Dung video\
  _cong_cu\             dung_video.py, chuyen_dong.py (v4), render_video.ps1, Render video.bat,
                        kenh.json, fonts\*.ttf, khung_xuong_mau\*.json, mo_hinh\isnet-general-use.onnx
  _dau_vao\             người dùng thả MP3 + ảnh nền (+ file lời cùng tên) vào đây (mặc định)
  Bo nhan dien kenh\    Boleros con Canas\ (anh_dai_dien.png, kenh.json, ...)
  _sao_luu\             bản sao lưu code & SKILL.md
  <slug_du_an>\         khung\NN.png, khung\khung.ffconcat, render_plan.json, render_plan / Render video.bat,
                        thumbnail.jpg, mo_ta_youtube.txt, nhac\, <video>.mp4
```

## Quy trình (chạy trực tiếp trên máy Windows)

1. **Xác định đầu vào & Chuẩn bị hình ảnh / lớp vật thể cho Live2D (quy trình thống nhất):**
   - **Nhạc:** file `.mp3` trong `%USERPROFILE%\Videos\AI Music\Dung video\_dau_vao\` (hoặc thư mục người dùng chỉ định). Thứ tự theo lời người dùng, số đầu tên file, hoặc tên file. File lời nằm cạnh MP3 cùng tên (`.khop.srt` → `.lrc` → `.srt` → `.vtt`) hoặc ghi trong `lyrics`.
   - **Bước 1 — Xác định đầu vào hình ảnh:**
     - Ưu tiên sử dụng **ảnh gốc** người dùng cung cấp.
     - Nếu người dùng cung cấp **prompt** thay cho ảnh, dùng prompt đó làm yêu cầu tạo hình.
     - Nếu **chưa có ảnh gốc hoặc prompt**, hỏi người dùng trước khi tạo.
   - **Bước 2 — Tạo hình ảnh và các lớp vật thể (qua Nano Banana — `image-generator`):**
     - Gọi trực tiếp **Nano Banana (`image-generator`)** để tạo hoặc chỉnh sửa hình ảnh dựa trên đầu vào đã xác định.
     - Tạo ảnh nền gốc và số ảnh phụ khi cần thiết cho giao diện hoặc chuyển động (`nen_sach`: nền đã xoá nhân vật; `khong_lop`: đã xoá vật tách lớp như tay/mic để lộ phần thật phía sau; `mat_nham`: nhắm nhẹ hai mắt).
     - Tách riêng các vật thể cần chuyển động thành từng **layer**: mỗi layer có nền trong suốt (PNG alpha) nếu phù hợp, giữ đúng vị trí và tỷ lệ so với ảnh gốc, không bị cắt mất phần cần dùng.
   - **Bước 3 — Chuẩn bị cho bước dựng Live2D:**
     - Sắp xếp và đặt tên các layer rõ ràng theo từng vật thể (ví dụ `00_nen_sach.png`, `01_goc.png`, `02_khong_lop.png`, `03_mat_nham.png`, `layer_tay_mic.png`, `layer_chan_mic.png`).
     - Bảo đảm bộ ảnh đầu ra dùng trực tiếp được làm đầu vào cho bước dựng Live2D (`chuyen_dong.py` với `anh_phu` + `bo_phan`).
     - **Không tự ý thay đổi thiết kế, phong cách hoặc bố cục ngoài phạm vi yêu cầu.** Nếu có điểm chưa rõ ảnh hưởng đến kết quả, hỏi người dùng trước khi tạo.
   - **Chọn mẫu giao diện & chuyển động:** chọn mẫu (`tim_vang`, `album_co_dien`, `sang_lang_man`, `gospel_banner`, `playlist_dong`, hoặc `ost_bac` cho 1 bài lẻ) và cấu hình `chuyen_dong` / `khung_xuong.json` đồng bộ ngay với bộ ảnh vừa chuẩn bị.
   - **Tên kênh:** KHÔNG ghi `handle` trong `project.json` nếu dùng kênh mặc định (`_cong_cu\kenh.json`). Chỉ ghi khi người dùng muốn tên khác cho riêng video đó.

2. **Kiểm tra công cụ cục bộ & Phân tích nhạc.**
   - Chạy mọi lệnh tại `%USERPROFILE%\Videos\AI Music\Dung video\_cong_cu\` bằng `python -I dung_video.py ...` (trên Windows dùng `python`, không dùng `python3`).
   - Thư mục kênh tương đối trong `kenh.json` là `../Bo nhan dien kenh/Boleros con Canas`; mô hình IS-Net ở `_cong_cu\mo_hinh\isnet-general-use.onnx`.
   - Phân tích nhạc:
     ```powershell
     python -I dung_video.py analyze "..\_dau_vao" -o "..\analysis.json"
     ```
     Kết quả gồm thời lượng, tag, `suggested_title`, tempo (BPM — lưu ý ballad hay bị đo gấp đôi), giọng (`major`/`minor`), năng lượng (dB). Báo người dùng bài thiếu lời dựa vào `bai_co_loi` khi `build`.

5. **Đặt tên.**
   - **Tên bài hiển thị:** ngắn gọn, giữ dấu. Bỏ emoji, "(Cover)", "versión cover", phần sau dấu "|" hoặc "–", hashtag, năm, tên tác giả và tên kênh. Nếu tên viết HOA toàn bộ thì đổi sang Title Case. Kiểm tra lại `suggested_title`.
   - **Tiêu đề playlist:** viết cùng ngôn ngữ với bài hát (nhạc Tây Ban Nha thì tiêu đề tiếng Tây Ban Nha).
     - `title_line1`: 1–2 từ, nêu thể loại hoặc chủ đề, ví dụ "Canciones", "Bachata", "Boleros", "Baladas".
     - `title_line2`: cụm 2–4 từ viết tay, gợi cảm xúc, ví dụ "Para Dedicar", "Para Enamorarte", "Del Corazón".
     - Dựa vào phân tích. Tempo khoảng 120–135 BPM với nhịp dày thường là bachata hoặc nhạc vui. Tempo 60–100 BPM thường là balada hoặc bolero. Nhiều bài giọng minor thì chọn hướng hoài niệm hoặc buồn, nhiều bài major thì chọn hướng ấm áp, hạnh phúc. Kết hợp thêm chủ đề rút từ tên các bài.
     - Đặt tên mới, không chép nguyên tiêu đề có sẵn của kênh khác.
   - Viết luôn `youtube_title`, `youtube_description` (1–3 câu móc cảm xúc), `hashtags` (3–5 thẻ), và nếu có thì `cau_chuyen`, `cau_hoi`, `credits`. Làm theo mục "Viết tiêu đề và mô tả video".
   - **Chữ riêng theo mẫu** (cùng ngôn ngữ với bài hát):
     - `album_co_dien`: `kicker` 2–5 từ (vd "Una serenata para ti"). `title_line1` 1–2 từ và `title_line2` 1–4 từ, sẽ tự viết HOA. `subtitle` 2–5 từ (vd "Baladas del corazón").
     - `sang_lang_man`: `title_line1` là cụm ngắn (vd "Las canciones que"), `title_line2` 1–3 từ viết tay (vd "Tocan el Alma"). `subtitle` (vd "Rancheras & baladas"). Mỗi bài có `subtitle` riêng: 1 câu gợi cảm xúc ≤6 từ, kết thúc bằng "…" (chỉ hiện khi có ≤8 bài). `quote.script` 1–2 dòng, ngăn cách bằng `\n`.
     - `gospel_banner`: `subtitle` hiện trong băng rôn (vd "20 canciones gospel"). `quote` gồm `script` (1 câu viết tay) và `caps` (cụm HOA vàng, vd "de fe, paz y esperanza").
     - Khi danh sách chia 2 cột, giữ tên bài ≤26 ký tự. Tên dài hơn sẽ bị cắt "…".

6. **Viết `project.json` tại `%USERPROFILE%\Videos\AI Music\Dung video\<slug>\project.json` (hoặc tạm trong thư mục dự án).**
   - `project_dir` = `%USERPROFILE%\Videos\AI Music\Dung video\<slug>`. Lấy tên thư mục bằng `python -I dung_video.py slug "<tiêu đề>"`, kết quả là ASCII, không dấu.
   ```json
   {
     "project_dir": "%USERPROFILE%\\Videos\\AI Music\\Dung video\\<slug>",
     "style": "tim_vang",
     "background": "<đường dẫn ảnh nền trên máy>",
     "title_line1": "Bachata", "title_line2": "Para Enamorarte", "title_heart": true,
     "side": "right",
     "accent": "#E9C46A",
     "spectrum": "bars",
     "spectrum_pos": "bottom-center",
     "output_name": "Bachata Para Enamorarte",
     "youtube_title": "...", "youtube_description": "...", "hashtags": "#... #...",
     "tracks": [
       {"audio": "<đường dẫn mp3 trên máy>", "title": "El Amor No Tiene Edad",
        "src_device": "%USERPROFILE%\\Videos\\AI Music\\Dung video\\_dau_vao\\01 ....mp3"}
     ]
   }
   ```
   - Tuỳ chọn khác (có giá trị mặc định):
     - `side`: `"right"` hoặc `"left"`. Chữ đặt ở phía còn trống, không che nhân vật.
     - `panel_darkness`: mặc định 0.62. Tăng lên 0.75 nếu nền sáng hoặc rối.
     - `bg_brightness`: mặc định 0.92.
     - `bg_zoom`: mặc định 1.0. Phóng to ảnh nền thêm trước khi cắt.
     - `bg_anchor_x`, `bg_anchor_y`: mặc định 0.5. Điểm neo khi cắt (0 = trái/trên, 1 = phải/dưới).
       - Với `bg_zoom` 1.2: `bg_anchor_x` 0 đẩy nhân vật sang phải khoảng 5–12% chiều ngang, 1 đẩy sang trái.
       - `bg_anchor_y` 0 giữ phần đầu hoặc mũ, chỉ cắt bớt phần dưới.
     - `panel_veil` (mẫu sáng): mặc định 0.5. Tăng lên 0.65–0.75 khi phía chữ có chi tiết tối rối (lan can, cành cây).
     - `spectrum`: `"bars"` hoặc `"wave"`. `spectrum_pos`: `"bottom-center"`, `"bottom-left"` hoặc `"under-list"`.
     - `spectrum_width`: mặc định 880. `spectrum_height`: mặc định 70. `spectrum_bars`: mặc định 48. `spectrum_color`: mặc định = `accent`.
     - `fps`: mặc định 30. `crf`: mặc định 20. `preset`: mặc định `"veryfast"`.
     - Mỗi mẫu đã có sẵn giá trị mặc định riêng (bảng `PRESETS` trong `dung_video.py`). Khóa nào ghi trong project.json sẽ đè lên mặc định. Với các mẫu mới, chỉ nên đặt `style`, `side` và phần chữ.
     - Khóa chỉ dùng cho 3 mẫu mới:
       - `kicker`, `subtitle`.
       - `quote`: `{"script": "...", "caps": "..."}`.
       - `badge`: `"live"`, `"subscribe"` hoặc `null`.
       - `subtitle` trong từng bài của `tracks`.
       - `panel_ratio`: chiều rộng vùng chữ, mặc định 0.50.
       - `marker`: `"arrow"`, `"vinyl"`, `"heart"` hoặc `"none"`.
       - `num_format`: `"{:02d}"`, `"{:02d}."` hoặc `"{}."`.
       - `list_upper`, `max_single`, `row_max`, `panel_veil` (độ phủ kem của mẫu sáng).
     - `spectrum` có thêm kiểu `"thin"`: vạch trắng mảnh mọc từ mép dưới, dùng `spectrum_step` (mặc định 7px).
     - `spectrum_pos` có thêm `"bottom-subject"` (phía nhân vật), `"bottom-full"` (trải ngang, chừa chỗ tên kênh) và `"bottom-right"`.
     - `spectrum_y`: đặt vị trí dọc của thanh spectrum. Ví dụ: nếu thanh mặc định đè lên tay hoặc micro của nhân vật, dùng `"spectrum_pos": "under-list"` kèm `"spectrum_y": 815`.
   - `src_device` để `null` khi nhạc được đính kèm trong chat. Khi đó phải commit MP3 vào `nhac\NN.mp3` (bước 9).
   - `tracks[].trim_start`: số giây bỏ ở đầu bài, lấy từ `intro.trim_start`.
     - Khi render, đoạn này bị bỏ bằng `atrim` và có fade-in 0.4 s. File MP3 gốc không bị sửa.
     - Thời lượng, mốc thời gian trong `mo_ta_youtube.txt` và bản xem trước đều tự tính lại.
   - Danh sách hiển thị 1 cột cho tới `max_single` bài, nhiều hơn thì chia 2 cột. Mốc `max_single`: `tim_vang` 10, `album_co_dien` 15, `sang_lang_man` 12, `gospel_banner` 10. Trên khoảng 24 bài thì gợi ý chia thành nhiều video.

7. **Tạo khung hình và kiểm tra.** Chạy:
   ```
   python -I dung_video.py build "<project_dir>\\project.json"
   ```
   - Lệnh này tạo `khung/NN.png` (1920×1080, mỗi bài một khung, bài đó được đánh dấu, logo kênh đã in sẵn), `khung/khung.ffconcat`, `render_plan.json`, `thumbnail.jpg` và `mo_ta_youtube.txt` (có mốc thời gian chapter).
   - Tuỳ dự án còn có thêm:
     - `khung/loi.ass`, `khung/fonts.conf`, `khung/fonts/*.ttf` (lời bài hát).
     - `khung/lop/*.png` + `lop.ffconcat` (nút đăng ký, chỉ khoảng 9 ảnh vì ảnh giống nhau dùng chung).
   - Dòng JSON cuối báo: `kenh`, `logo` (góc), `nut_dang_ky` (số lần), `loi_bo_cuc`, `bai_co_loi` (vd "3/4"), `spectrum` (giữ nguyên / dời xuống dưới danh sách / tắt).
   - Xem **một** khung ở bản thu nhỏ để tiết kiệm token, ví dụ resize `khung/01.png` về 960×540 JPEG rồi Read.
   - Kiểm tra: chữ có đọc rõ không, có che mặt nhân vật không, tiêu đề có bị thu quá nhỏ không. Nếu cần, chỉnh `side`, `panel_darkness` hoặc rút ngắn tiêu đề rồi build lại.
   - **Nhân vật lấn vào vùng chữ** (vd người ở giữa ảnh, đàn guitar chìa sang phía chữ). Không để chữ đè lên người; chỉnh theo thứ tự sau:
     1. Thu hẹp vùng chữ: `panel_ratio` 0.36–0.42.
     2. Đẩy nhân vật ra xa phía chữ: `bg_zoom` 1.15–1.25 + `bg_anchor_x` (0 nếu chữ bên trái, 1 nếu chữ bên phải) + `bg_anchor_y` 0 để không cắt đầu.
     3. Nếu thanh sóng đè lên tay, micro hoặc đàn: đổi `spectrum_pos`, hoặc dùng `spectrum_y`.
     - Đã dùng cho dự án "Canciones para Una Gran Mujer": `sang_lang_man`, side left, panel_ratio 0.36, bg_zoom 1.2, anchor (0, 0), panel_veil 0.7.
   - Khi xem trước, kiểm tra cả khung của **bài có tên dài nhất đang được phát**: bài đang phát dùng chữ đậm nhất và có thêm biểu tượng, nên là chỗ dễ bị cắt "…" nhất.

8. **Bản xem trước (tuỳ chọn).** Làm khi người dùng mới dùng lần đầu, đổi phong cách, hoặc yêu cầu. Chạy:
   ```
   python -I dung_video.py preview "<project_dir>\\project.json" --sec 5
   ```
   Lệnh này tạo `xem_truoc.mp4`, mỗi bài 5 giây.

9. **Render trực tiếp trên máy người dùng (hoặc để người dùng bấm `Render video.bat`).**
   - Kiểm tra nhanh 6 giây trước: `python -I dung_video.py render "<project_dir>" --t 6` để bắt lỗi filter ngay.
   - Nếu người dùng muốn ra luôn file `.mp4`: chạy `python -I dung_video.py render "<project_dir>" --crf 22` ngay trên máy Windows (không tốn token/cloud). Hoặc báo người dùng bấm đúp `Render video.bat` trong `<project_dir>` để FFmpeg tự chạy.

10. **Báo người dùng (ngắn gọn):**
    - Tiêu đề đã đặt và lý do trong 1 câu (dựa trên phân tích).
    - Thư mục dự án trên máy (`%USERPROFILE%\Videos\AI Music\Dung video\<slug>\`).
    - Trạng thái render (đã render xong `.mp4` hoặc hướng dẫn bấm đúp `Render video.bat`).
    - Có `thumbnail.jpg` và `mo_ta_youtube.txt` để đăng YouTube.
    - Chưa dọn `_dau_vao` trước khi render xong, vì script lấy nhạc từ đó.

## Lời bài hát, logo kênh, nút Suscríbete (mọi mẫu)

**Lời bài hát.** Lời được vẽ bằng phụ đề ASS: `build` ghi `khung/loi.ass` và filter `ass=khung/loi.ass:fontsdir=khung/fonts`. Cách này không sinh hàng trăm ảnh PNG; mượt ở 30 hình/giây.

Từ **v1.3.0**, phụ đề ASS mặc định dùng hiệu ứng **`karaoke_tan`** (trừ mẫu hộp `hop` giữ kiểu `thuong`):
- `loi_hieu_ung`:
  - `"karaoke_tan"` (mặc định): quét sáng từng từ theo độ dài (`\kf`) từ màu chờ dịu sang màu chữ chính, kết hợp trôi nhẹ lên trên (`\move`) và tan nhòe mờ dần cuối câu (`\t(\blur...)` + `\fad`).
  - `"tan_mo"`: chỉ trôi nhẹ lên trên và tan nhòe mờ dần cuối câu (không quét sáng từng từ).
  - `"thuong"`: kiểu v1.2.0 mờ vào/ra đơn giản (`\pos` + `\blur3\fad(220,260)`).
- Tuỳ chỉnh hiệu ứng mới: `loi_mau_cho` (màu chữ chờ trước khi quét, mặc định `#DCDCDC`), `loi_mo_cho` (độ trong suốt chữ chờ `0..255`, mặc định `0x6A`), `loi_troi` (số px trôi lên trong một câu, mặc định `18`, `0` để đứng yên), `loi_nhoe_cuoi` (độ nhòe cuối câu, mặc định `7`).
- Khi dùng `ost_bac` kèm `ost_thanh: [x0, x1]`, `loi_y_ost` tự đặt ở `856` và `loi_rong` tự thu gọn theo `x1` để lời nằm gọn trên thanh tiến trình mà không đè nhân vật/chân mic.

Nguồn lời là file cùng tên cạnh MP3 (thứ tự `.khop.srt` → `.lrc` → `.srt` → `.vtt`), hoặc khoá `lyrics` trong từng bài. Tool tự trừ `trim_start`. Muốn ép độ lệch thì ghi `lyrics_offset`.

Lấy lời và giới hạn:
- Phụ đề tự động dạng cuộn được lọc: lấy dòng mới, gộp dòng lặp, bỏ `[Música]`.
- Không có file lời có mốc giờ thì KHÔNG tự canh lời. Hỏi người dùng cung cấp file lời hoặc bỏ phần lời.
- Không tự chép lời bài hát có bản quyền từ web: chỉ dùng file lời của người dùng.

Bố cục (khoá `loi`, ghi `false` để tắt):

| `loi` | Học từ | Vị trí | Mặc định cho |
|---|---|---|---|
| `duoi_nhan_vat` | Golden Heart Ballads (danh sách + lời) | Giữa nửa khung phía nhân vật, sát đáy, 2 dòng, serif trắng có quầng tối mờ | 4 mẫu danh sách |
| `duoi` | Renato Valdés, Golden Heart, Botuna | Giữa, sát đáy, 2 dòng, có lớp tối nhẹ ở đáy | `bolero_tieu_de`, `bolero_mo_dau` |
| `canh` | Naile | Giữa chiều cao, cạnh trái (`loi_phia`: "phai" để sang phải), serif nghiêng lớn, 3 dòng | (chọn tay) |
| `hop` | Bésame Mucho | CHỮ HOA Oswald trong hộp tối bo góc (vẽ bằng `\p1`) | (chọn tay) |

Tinh chỉnh lời: `loi_co` (cỡ chữ ASS), `loi_le_duoi`, `loi_mau`, `loi_y`, `loi_rong`, `loi_nen_toi` (0 để bỏ lớp tối), `loi_hieu_ung`, `loi_mau_cho`, `loi_mo_cho`, `loi_troi`, `loi_nhoe_cuoi`. Khoá cũ `lyrics_style` vẫn nhận: `thuong` = `duoi`.

Lời tự tránh các phần khác:
- Bỏ câu lời trùng thẻ mở đầu / thẻ tiêu đề.
- Bỏ khẩu hiệu nào trùng câu lời.
- Đẩy tên bài (`callout_day` 265) lên cao hơn lời.
- Ẩn `quote` của mẫu danh sách vì nằm đúng chỗ lời (muốn giữ thì ghi `quote_khi_co_loi: true`).

**Thanh âm thanh khi có lời** (`spectrum_khi_co_loi`):
- `tu_dong` (mặc định): nếu lời đè lên thanh âm thanh, mẫu danh sách dời thanh xuống khoảng trống dưới danh sách, trên handle; thấp quá thì thu bớt chiều cao. Mẫu nền sáng thì đổi màu thanh sang màu chữ. Không đủ chỗ (vd 14 bài 2 cột) thì tắt.
- `giu`: giữ nguyên. `bo`: luôn tắt.

Font lời là font tĩnh tạo từ font biến thiên, đã đổi tên họ font theo OFL: "Loi Serif", "Loi Serif Italic", "Loi Cond", "Loi Sans". libass tính cỡ chữ theo usWinAscent+usWinDescent, nên em = cỡ ASS × tỉ lệ trong `LOI_FONT`. Đã đo: độ rộng chữ libass khớp PIL từng pixel, nhờ đó `_loi_wrap` chia dòng chính xác (2 dòng thì chia cân bằng).

`khung/fonts.conf` + `$env:FONTCONFIG_FILE` trong `render_video.ps1` khiến FFmpeg chỉ đọc font của dự án, nên không in dòng "Fontconfig error" vô hại. Đừng đặt file khác ngoài .ttf trong `khung/fonts` vì libass cố nạp mọi file trong đó. libass có sẵn trong cả bản FFmpeg essentials lẫn full của gyan.dev.

**Logo kênh** (`logo_kenh`, mặc định bật khi kênh đang dùng có ảnh):
- Ảnh lấy theo thứ tự: `logo_video` trong kenh.json → `logo.png` → `anh_dai_dien.png` → `logo_watermark_150.png` trong thư mục kênh. Người dùng muốn logo riêng thì đặt `logo.png` vào thư mục kênh.
- Hình: đĩa tròn 108 px có bóng, cạnh đó là tên kênh serif. Có thêm dòng handle vàng nếu mẫu chưa in handle (mẫu danh sách đã có handle ở góc dưới nên chỉ ghi tên).
- Góc (`logo_goc`: tren_trai/tren_phai/duoi_trai/duoi_phai):
  - Mẫu danh sách: mặc định góc trên phía nhân vật. Lúc đó nhãn `badge` (LIVE/SUBSCRIBE) bị bỏ nếu không do người dùng ghi, hoặc nếu trùng góc trên trái.
  - Playlist nền động: mặc định trên phải.
- Mẫu danh sách in logo thẳng vào khung PNG; playlist nền động in vào `overlay.png`. Logo có cả trong thumbnail.
- Chỉnh thêm: `logo_co`, `logo_le`, `logo_mo`, `logo_chu: false` (bỏ chữ).

**Nút SUSCRÍBETE** (`nut_dang_ky`, mặc định bật khi có hồ sơ kênh):
- Nút đỏ có chuông, sát dưới logo, cùng mép.
- Lần đầu hiện ở ~12% video (20–45 giây). Sau đó cứ mỗi `dang_ky_moi` giây hiện lại: mặc định 300 giây. Mỗi lần hiện `dang_ky_giay` = 6 giây, có mờ dần.
- Khi bật, nút này thay cho `subscribe_every` cũ của playlist nền động.

**Kênh đang dùng.**
- `python -I dung_video.py chon-kenh "<thư mục kênh>"` ghi `_cong_cu\kenh.json`, gồm hồ sơ và `thu_muc` tương đối. Đổi kênh chỉ cần chạy lại lệnh này.
- `kenh_dir` tìm theo thứ tự: `thu_muc` → `Dung video\Bo nhan dien kenh\<ten>` → `_cong_cu\kenh`.
- Project.json có thể ghi `"kenh": {...}` để dùng hồ sơ khác cho riêng video đó, hoặc `"kenh": {}` để tắt mọi thứ của kênh. Không có kênh và không có lời thì `render_plan.json` giữ dạng cũ (`frames_concat`).

**Xem nhanh 1 khung có lời** (không cần render cả đoạn; render cả đoạn trên cloud 2 nhân mất ~1 phút cho mỗi 50 giây video):
1. Ghép khung PNG của bài + ảnh `lop` đang hiện ở giây T.
2. Chạy `ffmpeg -loop 1 -i base.png -vf setpts=PTS+T/TB,ass=khung/loi.ass:fontsdir=khung/fonts -frames:v 1 out.png` (chạy trong thư mục dự án).
3. Kiểm tra lời không đè mặt nhân vật hay danh sách. Kiểm tra thêm bằng render thật 3–4 giây (`-t 4`), vì lỗi filter hiện ra ngay.

## Nhân vật chuyển động nhẹ và mẫu ost_bac

Học ngày 09/12/2026 từ video "Punishing: Gray Raven | Ascending - Liv: Empyrea OST" (youtu.be/JC6Qi6ofShE).

### Chuyển động nhẹ (`"chuyen_dong"`, mọi mẫu, không tốn credit)

Thêm `"chuyen_dong": true` vào project.json. Dùng được cho 4 mẫu danh sách, `bai_le` và `playlist_dong`.

Build tạo `khung/canh_01.mp4`: clip 12 giây lặp liền mạch làm từ ảnh nền (đã cắt khung). Sau đó clip này được dùng như nền video (`nen_video` với `"loop": "seamless"`, lặp thẳng bằng `-stream_loop`, không ghép).

**Những gì chuyển động trong clip:**
- Nhân vật bồng bềnh và thở. Chuyển động neo ở chân; phần chạm mép khung đứng yên để không hở mép.
- Nhân vật lắc ngang nhẹ, mạnh nhất ở đỉnh đầu.
- Viền tóc, áo, cánh lay như có gió.
- Nền trôi ngược vài pixel (parallax). Có quầng sáng nhẹ sau lưng.
- Bụi sáng bay lên. Máy quay "thở": phóng 0–1%.

**Cách làm (`chuyen_dong.py`):**
- Tách nhân vật bằng IS-Net chạy trên onnxruntime: `isnet-general-use` cho ảnh thật hoặc ảnh AI tả thực, `isnet-anime` cho ảnh vẽ.
- Cắt "đặc" theo vùng alpha ≥ 0,12: đã đóng khe, lấp lỗ hổng, bỏ mảnh vụn, viền mềm 2 px. Nhờ vậy, lúc đứng yên khung hình trùng 100% ảnh gốc, và tay/ngón không bị trong suốt.
- Vá nền ngay sau nhân vật bằng inpaint ở độ phân giải 1/4.
- Mỗi khung: tổng hợp các trường dịch chuyển dựng sẵn, rồi `cv2.remap`.
- Mọi nhịp là bội số của chu kỳ, nên clip lặp không giật (đã đo chênh lệch ở mốc lặp bằng chênh lệch giữa 2 khung thường).

**Tuỳ chọn:** `{"muc": 1.0, "giay": 12, "loai": "anh_that", "hat": 1.0, "quang": 0.07}`.
- `muc`: 0,5 rất nhẹ … 1,5 mạnh.
- `loai`: `"anh_that"` (mặc định) hoặc `"ve"` cho ảnh vẽ anime.
- `hat`: mật độ bụi sáng, 0 để tắt.
- `false` để tắt hẳn chuyển động.

**Mô hình và cài đặt:**
- Mô hình ~170 MB, tự tải lần đầu từ GitHub (rembg releases) vào `vidtool/mo_hinh/` hoặc `~/.u2net`. Trên cloud tải khoảng 10 giây.
- Có cache: build lại sẽ không tạo lại clip nếu ảnh và tuỳ chọn không đổi (`khung/canh_NN.json`, `mat_na.key`).
- Trên máy người dùng: "1 - Cai dat" đã cài thêm `onnxruntime` và `opencv-python-headless`.

**Thời gian:** tạo clip 12 giây mất khoảng 40–50 giây trên cloud 2 nhân.

**Kiểm tra:**
- Xem `khung/mat_na.png` (trắng = nhân vật) và một khung của clip.
- Mô hình hay hụt đầu ngón tay. Phần bị hụt chỉ đứng yên cùng nền, hình không vỡ.

**Thử nhanh 1 ảnh:** `python -I dung_video.py chuyen-dong <ảnh> --giay 6 [--muc 1] [--loai ve]`. Lệnh tạo `<ảnh>_chuyen_dong.mp4`, `.jpg` và `_mat_na.png`. `-o` trỏ vào thư mục chưa có thì lệnh tự tạo thư mục.

### Khung xương từng bộ phận (`bo_phan`, kiểu Live2D)

Học ngày 09/12/2026 từ "Lucia: Crimson Weave Gacha Lobby OST" (youtu.be/v9uxIeTrffc). Mỗi bộ phận chuyển động theo kiểu riêng:
- Áo, vạt, dải vải: sóng chạy từ chỗ GHIM (vai, eo, cổ áo) ra mép tự do. Mép tự do lắc nhiều nhất.
- Tóc: cùng kiểu sóng, ghim ở chân tóc, ngọn lắc nhiều nhất, trễ pha sau áo.
- Tay + vật cầm (mic, kiếm): xoay cứng rất nhỏ theo nhịp thở. KHÔNG thêm vệt sáng lướt trên mic, đàn hay vật cầm (người dùng bỏ ngày 09/12/2026).
- Đầu: nghiêng nhẹ. Ngực: phồng xẹp.
- Cảnh xung quanh: đèn nhấp nháy, tia đèn quét, khói trôi, hạt bay (có hạt ở trước, có hạt ở sau nhân vật), người chơi nhạc phía sau đung đưa.
- Máy quay zoom 1–1,5%. Toàn bộ lặp 8 giây.

Chớp mắt: có (loại `mat`, từ 09/12/2026, người dùng yêu cầu). Không làm mấp máy miệng: trên ảnh người thật trông giả.

**Cách dùng trong dự án:** ghi `"chuyen_dong": "khung_xuong.json"` (đường dẫn tính từ thư mục chứa project.json), hoặc `{"rig": "khung_xuong.json", ...tuỳ chọn đè}`. Không ghi `giay` thì mặc định 8 giây; không ghi `muc` thì mặc định 0,45.

**Quy trình Claude dựng khung xương cho 1 ảnh:**
1. Lấy ảnh nền ĐÚNG KHUNG 1920×1080 sẽ dùng:
   - Ảnh 16:9 dùng thẳng.
   - Mẫu có cắt hoặc ghép ảnh (`bg_zoom`/`bg_anchor`, `ost_bac` đặt ảnh sang phải) thì build 1 lần trước rồi dùng `khung/nen.jpg`.
2. `python -I dung_video.py chuyen-dong <ảnh> --luoi -o %TEMP%\x.mp4` tạo `%TEMP%\x_luoi.jpg` có lưới toạ độ (ô 80 px, nhãn mỗi 160 px, ảnh xem 1440×810 nên toạ độ thật = toạ độ xem × 4/3). Read ảnh đó.
3. Viết `khung_xuong.json` (toạ độ khung 1920×1080). Xem ví dụ trong `vidtool/khung_xuong_mau/`:
   - `san_khau_xanh_cam_mic.json`: sân khấu xanh, cầm mic.
   - `mariachi_mic_co_dien.json`: mariachi phía sau, mic cổ điển trên chân.
   - `dan_guitar_mic_chan.json`: ngồi đàn guitar, mic trên chân đứng trước mặt. Mẫu này có gảy đàn, tay bấm hợp âm, chân mic đứng yên, chớp mắt, nhạc công và khán giả đung đưa, hoa giấy và lá lay.
   - `vest_nhung_mic_co_dien.json` (09/12, playlist "Amor Sin Edad"): cận mặt, vest nhung đỏ rượu, tay cầm mic cổ điển có cần; chữ bên trái (`album_co_dien`, `bg_zoom` 1.25, neo (0, 0.1), `panel_ratio` 0.38). Người phía sau và máy quay đứng yên (`zoom` 0, `troi` 0, `nen_troi` 0), chớp mắt kiểu `keo`. Thanh âm thanh `thin` đặt dưới danh sách bằng `spectrum_y` 888, `spectrum_height` 50 để không đè tay / chân mic và tên kênh.
4. Bộ phận tách lớp (tay, mic, chân mic) và mắt PHẢI khoanh trên ảnh phóng to.
   - Dùng `... chuyen-dong <ảnh> --soi x0,y0,x1,y1 -o %TEMP%\x.mp4`. Lệnh tạo `%TEMP%\x_soi_<x0>_<y0>.jpg` có thước đo theo toạ độ thật.
   - Độ phóng = 900 / chiều rộng vùng. Vùng rộng từ 450 px trở lên sẽ không được phóng, nên chọn vùng rộng 200–450 px.
   - Đọc viền thật của bàn tay (mép mu bàn tay, đầu ngón cái, mép dưới lòng bàn tay, cổ tay, vòng tay) và đầu micro.
   - Lỗi 09/12: đa giác tay cắt ngang mu bàn tay. Phần mu tay nằm ngoài đa giác đứng yên, phần trong lớp tách thì nhích, nên thành một mảng ảnh bị tách rời.
   - Quy tắc: đa giác tách lớp phải ôm TRỌN vật, chỉ được cắt ngang người ở chỗ có ghim (khuỷu tay, mép dưới khung). Không ôm thêm tóc hay râu bên cạnh.
5. `... chuyen-dong <ảnh> --rig khung_xuong.json --xem-vung` tạo `_vung.jpg` (vùng tô màu, ghim đỏ, tâm xoay đỏ, mắt = cung mi trên xanh lá + mi dưới tím).
   - Read cả ảnh và bản crop phóng to vùng tay / mắt.
   - Vùng của người nền không được ăn vào vật đứng yên (trống, đèn) hay đầu người khác.
   - `xoay` (đầu, tay) cùng màu hồng, phân biệt theo nhãn `ten`.
   - Xem thêm mặt nạ `khung/mat_na.png` hoặc `_mat_na.png`. Mô hình hay bỏ sót thân đàn, quần tối ở mép dưới: sửa bằng `nhan_vat_them` / `nhan_vat_bot`.
6. Tạo thử: `... chuyen-dong <ảnh> --rig khung_xuong.json` (8 giây, khoảng 60 giây trên cloud với 15–20 bộ phận). Trước khi gửi, kiểm tra:
   - Crop vùng tay ở 2 thời điểm lệch nhau nửa chu kỳ, xem có mảng bị tách hay phần đứng yên không.
   - Crop mắt trong lúc chớp (giây chớp + 0,03 … + 0,17).
   - Xem một khung toàn cảnh.

**Các loại bộ phận** (mỗi bộ phận: `ten`, `loai`, `vung` = đa giác [[x,y],...], `chu_ky` giây tự làm tròn cho chia hết vòng, `pha` radian, `mem` px làm mềm viền):
- `toc` / `vai`: `ghim` = đường gấp khúc nơi gắn vào người (chân tóc sát mặt, đường vai, chân cổ áo), `bien_do` px ở mép xa nhất, `huong` [dx,dy].
  - Ảnh thật: tóc 8–10 px, chu kỳ 4 giây, bên phải lệch pha 0,8 so với bên trái.
  - Cổ áo 4 px, chu kỳ 2,667 giây. Gile / vest / tay áo 4–5 px, chu kỳ 4 giây.
  - Ảnh anime: có thể lên 20–50 px (áo choàng).
- `xoay`: `tam` (tâm xoay), `bien_do` độ, `nhun` px nhún dọc. Nếu có `ghim` thì phần gần ghim đứng yên.
  - Đầu: 0,5–0,6°, chu kỳ 8 giây, `mem` 45–50, tâm ở cổ.
  - Mặt dây chuyền: 2°, tâm ở móc treo. Dây dài: 0,8°, tâm ở đầu dây.
- Tay + mic: `xoay` với `"tach_lop": true`.
  - Tách thành lớp riêng nằm trên, chỗ trống phía sau tự vá, nên khi nhích không kéo méo râu / mặt phía sau.
  - Từ `chuyen_dong.py` bản 4 (10/12/2026) lớp tách đi TRỌN KHỐI: trường dịch chuyển phủ ra ngoài đa giác ít nhất bằng biên độ. Lỗi trước đó (người dùng báo 10/12): trường bị nhân với mặt nạ đa giác tại vị trí đích nên vật không ra khỏi viền cũ; mỗi lần lắc, mép mic phía đi tới bị xén thẳng, phía kia lộ phần mic cũ. Clip cũ tự tạo lại (`PHIEN_BAN` 4).
  - **Mic cầm tay (không có chân):** khoanh SÁT tay + mic + cẳng tay tới mép dưới, `mem` 2. Tâm xoay ở khuỷu tay DƯỚI khung (y khoảng 1200–1300), `ghim` = cạnh dưới khung, 0,8–0,9°, `nhun` 2–3, chu kỳ 4 giây.
  - **Mic gắn chân (từ 10/12; người dùng thấy bản cũ "lạ"):** bàn tay + mic là 1 khối CỨNG xoay quanh KHỚP nối mic với chân (đo bằng `--soi`), không đặt tâm dưới khung. Đa giác dừng ở khớp, không ôm chân mic. `ghim` = mép cổ tay áo, thêm `"ghim_xa": 60–80`: chỉ phần cách ghim dưới chừng đó px được uốn (như cổ tay), xa hơn cứng như vật thật. `nhun` 0 (nhún làm mic rời khỏi chân). 1,2°, chu kỳ 4 giây: đầu mic ±6–7 px, ngón tay ±1–2 px. Chân mic dưới khớp là lớp `dung_yen` riêng.
  - Đo mép NGOÀI cùng của vật (gờ lưới mic, đầu ngón tay) và chừa 3–4 px. Đa giác bản 09/12 hụt mép phải đầu mic 3–5 px và đầu ngón tay 5–8 px.
  - Kiểm tra: đo dịch chuyển của đầu mic, ngón tay, chân mic, cổ tay bằng `cv2.matchTemplate` ở 2 cực (lúc lệch lớn nhất và sau đó nửa chu kỳ), rồi crop phóng to mép mic ở 2 cực. Không được có mép thẳng bị xén hay hai lớp lưới mic chồng nhau.
- `tho`: `tam` giữa ngực, `bien_do` 0,008 (0,8%), `mem` 60.
- `mat` (chớp mắt): mỗi mắt 1 mục, không cần `vung`.
  - `tam`: điểm giữa đoạn nối 2 khoé mắt. `goc`: độ nghiêng của đoạn đó, âm nếu đi lên về bên phải.
  - `nua_rong`: nửa khoảng cách 2 khoé mắt.
  - `mi_tren` / `mi_duoi`: khoảng từ đoạn nối khoé lên viền lông mi trên / xuống mi dưới, đo ở giữa mắt.
  - `chop`: các giây bắt đầu chớp trong vòng (mặc định `[1.7, 5.9]`). `thoi_gian`: mặc định 0,22 giây. Hai mắt dùng cùng `chop`.
  - Cách vẽ: mi trên trượt xuống phủ khe mắt bằng "da mi" tự tạo (vá từ da quanh mắt, mượn vân da dưới mắt), viền lông mi chạy theo mép mi. Vẽ trên ảnh nguồn nên mắt đi theo đầu.
  - `"kieu": "keo"` (từ 09/12, NÊN dùng cho ảnh thật cận mặt): dải lông mi THẬT dày `day_mi` px (mặc định 4) ở mép mi trên trượt xuống theo mép mi. Phần da mi mới lộ ra lấy màu nếp mi ngay phía trên dải lông mi, pha 30% màu da dưới mi dưới, cộng vân da soi gương. Nhắm hẳn trông như mi thật, không còn mảng da nhạt có viền và nét lông mi vẽ sắc như kiểu mặc định. Không có `kieu` thì vẫn vẽ như cũ.
  - Lông mày sát mắt (mắt nheo): dùng `keo`, không kéo giãn cả vùng trên mi, vì kéo giãn sẽ kéo lông mày xuống thành vệt sọc.
  - Kiểm tra chớp: crop mỗi mắt, phóng khoảng 1,5–2 lần, giữ đúng tỉ lệ (đừng resize khác tỉ lệ ngang/dọc, ảnh méo trông như mi bị lỗi).
  - Đo bằng `--soi` quanh từng mắt (vùng rộng 130–240 px). Kiểm bằng `--xem-vung`: cung xanh phải nằm đúng viền lông mi trên.
  - Ảnh mắt đang nhắm thì không thêm `mat`.
- **Ảnh phụ (`anh_phu`) & bộ nhiều layer Live2D (`anh_lop`, `chuyen_dong.py` v5):**
  - Không giới hạn số lượng layer: có thể tách riêng nhiều asset PNG nền trong suốt (vd `layer_mic_gia_do.png`, `layer_tay_phai.png`, `layer_tay_trai.png`, `layer_toc_phai.png`…) và gắn trực tiếp vào từng bộ phận trong `bo_phan` qua `"anh_lop": "ten_file.png"`, `"thu_tu": 10` (thứ tự chồng lớp z-order), và `"ngoai_nhan_vat": true` (cho đạo cụ như micro/chân mic không bị cắt bởi mặt nạ người IS-Net).
  - Với chân micro đứng thẳng suốt khung hình có tay cầm: đặt chung `tam` ở dưới sàn (ngoài khung dưới, vd `[x, 1850]`), KHÔNG đặt `ghim` trên thân trụ cứng và KHÔNG chia nửa trên/nửa dưới; gán cùng `tam`, `bien_do`, `chu_ky`, `pha` cho cả `mic_va_gia_do` (`thu_tu: 10`) và `tay_phai` (`thu_tu: 20`) để cả cây micro và bàn tay lắc đồng bộ thành một khối liền mạch.
  - Ghi `"anh_phu": {"nen_sach": "...", "khong_lop": "...", "mat_nham": "..."}` trong file khung xương (đường dẫn tính từ thư mục file khung xương). Công cụ tự căn khớp (SIFT + homography) và chỉnh màu khớp ảnh gốc; kết quả `build` in số điểm khớp từng ảnh (`0` = không căn được).
  - Nếu dùng layer PNG mà không ghi `vung`, `chuyen_dong.py` v5 tự lấy khung bao từ kênh alpha. Thiếu ảnh phụ nào vẫn dựng được với phần đang có và báo người dùng ảnh còn thiếu.
  - Kiểm tra trước khi dùng: bản đồ khác biệt (ảnh phụ − ảnh gốc) chỉ sáng ở đúng vùng cần đổi; kiểm tra tay/mép vật ở 2 cực (không còn bóng mờ nền phía sau) và mắt lúc chớp trước khi dựng video.
- Vật đứng yên trước người (chân micro, giá nhạc): `"loai": "xoay", "tach_lop": true, "dung_yen": true, "bien_do": 0, "mem": 1`.
  - Lớp này cắt theo đa giác (kể cả phần nằm trên nền), nằm trên cùng và không nhúc nhích theo người.
  - Chỗ nó che (trên người và trên nền) tự vá, nên không có bóng ma.
  - Khoanh sát cả đầu mic, kẹp, cần và ốc chân.
- Gảy đàn: tay phải = `xoay` `tach_lop`, `tam` ở khuỷu tay, `ghim` = đoạn ngang khuỷu, 1,6°, chu kỳ 0,667 giây.
  - Tay bấm hợp âm: `xoay` `tach_lop` 0,6°, chu kỳ 2 giây, `nhun` 1,5, tâm ở khuỷu (ngoài khung), `ghim` ở mép tay áo.
  - Người dùng muốn bản không gảy đàn: bỏ 2 bộ phận tay đàn (tay chỉ nhích theo người thở). Ví dụ: `dan_guitar_khong_gay_nen_dung_yen.json`.
- Cây, hoa, lá ở nền: `"loai": "vai", "lop": "nen"`, `ghim` ở mép nơi cành bám (mép trên khung), 5–6 px, chu kỳ 4 giây, `mem` 30.
- Sửa mặt nạ nhân vật (khóa chung trong file khung xương):
  - `"nhan_vat_them": [[[x,y],...], ...]`: các đa giác chắc chắn là nhân vật.
  - `"nhan_vat_bot"`: các đa giác chắc chắn là nền.
- `nguoi_nen`: người hoặc vật ở NỀN (được biến dạng trên lớp nền). Mặc định 0,7°, chu kỳ 2 giây, `tam` ở dưới chân (ngoài khung). Dùng cho nhạc công đung đưa theo nhạc.
- `tia_sang`: chùm tia đèn ở nền xoay quanh nguồn sáng (`tam`). 1,5°, chu kỳ 8 giây, `sang` 0,12 (độ sáng nhấp nhô).

**Khóa chung trong file khung xương:**
- `"den": {"tu_dong": true, "bien_do": 0.22}`: tự tìm đèn / đốm sáng ngoài nhân vật và cho nhấp nháy.
- `"khoi": {"manh": 0.08–0.10, "mau": [r,g,b], "toc_do": [vx,vy], "truoc": 0.2}`: sương trôi, màu theo tông ảnh (xanh `[150,175,255]`, vàng `[255,190,110]`).
- `"hat": {"so": 40, "mau": [r,g,b], "co": [1,3.6], "toc_do": [12,30], "sau": 0.45, "lon": 7}`: hạt bay. `sau` = tỉ lệ hạt nằm sau nhân vật.
- `zoom` 0,012; `troi` 2 px; `quang` 0,05–0,06.
- Người dùng muốn người / cảnh phía sau ĐỨNG YÊN:
  - Bỏ mọi `nguoi_nen` và `tia_sang`.
  - Đặt `"nen_troi": 0` (nền không trôi parallax), `"zoom": 0` và `"troi": 0` (máy quay đứng yên).
  - Hoa, lá, đèn nhấp nháy, khói, hạt vẫn giữ được.
  - Kiểm tra: đo chênh lệch vùng người nền giữa vài khung; chỉ còn ~1–3 do khói / hạt là đạt.

**Lưu ý:**
- Bộ phận không tách lớp chỉ nên khoanh chỗ không đè lên mặt: viền mềm sẽ kéo nhẹ vùng xung quanh.
- Phần nhân vật chạm mép khung trên / trái / phải tự đứng yên.
- Clip lặp mã hoá crf 14 (5–7 MB / 8 giây). Đã đo trực tiếp: không có bước nhảy ở chỗ nối vòng.

**Playlist nền động có ảnh riêng từng bài:** mỗi ảnh có clip lặp riêng `canh_NN.mp4`.

### Mẫu `ost_bac` (`"kieu": "ost_bac"`)

Dùng với `"mode": "bai_le"` (1 bài) hoặc `"mode": "playlist_dong"`. Chuyển động nhẹ luôn bật. Ghi `"chuyen_dong": false` thì nhân vật đứng yên, nhưng trang trí vẫn chạy.

**Nền ảnh:**
- Nhân vật ở nửa phải.
- Ảnh hẹp hơn khoảng 16:10 (4:5, 1:1, 5:4) tự đặt sát bên phải theo chiều cao. Bên trái là chính ảnh đó phóng to rồi làm mờ, nối mềm vào ảnh.
- `ost_vi_tri`: `tu_dong` (mặc định), `phai` hoặc `phu_kin`. `phu_kin` dùng `bg_zoom` và `bg_anchor_*`.
- Tông bạc-tím: giảm bão hoà, nghiêng xanh, nâng vùng tối, thêm màn sương lavender phía chữ. `ost_mau`: 0..1, mặc định 1.
- **Màu theo nền (từ 09/12, `ost_bang_mau`):** đo độ sáng phía chữ (55% bên trái, trung vị < 0,24 là nền tối).
  - Nền sáng / trung bình: vân sóng, dấu "+", nốt nhạc, đường kẻ đáy màu TRẮNG; tông bạc-tím như trên.
  - Nền tối: đổi sang VÀNG / CAM / ĐỎ theo màu ấm nổi bật của ảnh (đèn nến, đèn sân khấu). Spectrum cùng màu. Tông giữ màu ấm của ảnh, màn tối ấm nhẹ phía chữ (không phủ lavender).
  - Ép màu: `ost_mau_vien`: `trang`, `vang`, `cam`, `do` hoặc `#RRGGBB`. Chỉnh ngưỡng: `ost_nguong_toi`.

**Chữ (lớp tĩnh, hiện dần từ giây 0,8 đến 2,2):**
- Tên bài CHỮ HOA, Fira Sans Bold 96–140 px, ở bên trái. Tên dài thì tự tách 2 dòng.
- Phía trên tên bài: hoa văn gạch mảnh – trái tim đỏ hồng – gạch mảnh (kiểu thumbnail balada / bolero). Gạch theo màu viền.
- KHÔNG dùng sao 4 cánh, tam giác play hay chi tiết kiểu game / công nghệ. Người dùng thấy không hợp tình ca Tây Ban Nha và đã bỏ ngày 09/12.
- Dòng phụ Fira Sans Light 48 px.
- Độ rộng khối chữ tự tính theo mặt nạ nhân vật để không đè lên người. `ost_chu_rong` để ép độ rộng.
- 1 bài: tên = `title`; dòng phụ = `subtitle` (không có thì `kicker`, rồi `artist`); nhãn đáy = `kicker`.
- Playlist: tên = `ost_tieu_de`, không có thì `title_line1` + `title_line2`. Dòng phụ đổi theo bài, dạng "01 · Tên bài". Nhãn đáy = tên kênh.
- `ost_nhan`: đặt nhãn đáy riêng.

**Trang trí động (nằm sẵn trong clip lặp, phía SAU nhân vật):**
- Chữ khổng lồ mờ:
  - `ost_chu_nen`: dưới trái, xanh đậm (nền tối: màu viền tối). Mặc định "THEME"; nên đặt theo thể loại, vd "BALADA", "BOLERO".
  - `ost_chu_nen_2`: trên phải, trắng mờ (nền tối: màu viền mờ), vd "AMOR".
- Vân sóng cong: vòng tròn đồng tâm, tâm ở dưới-phải ngoài khung, cách nhau 16 px, trôi chậm 1 vân mỗi chu kỳ. `ost_van`: độ đậm, mặc định `0` từ v1.4.1 (`0.16` để bật lại).
- Lưới dấu "+" ở góc trên trái và dưới phải (theo màu viền). Người dùng chốt GIỮ (10/12/2026).
- Nốt nhạc (nốt đơn và hai nốt nối gạch, vẽ bằng code, không cần font) bay lên chậm 250 px mỗi vòng lặp, lắc nhẹ, hiện rồi mờ dần.
  - Chỉ đặt ở chỗ trống: không sau nhân vật, không đè khối tên bài.
  - Tối đa `ost_so_not` nốt (mặc định 5), màu viền.
- 2 quầng sáng ấm trôi nhẹ (`OST_PHIEN_BAN = 5`), nằm PHÍA TRƯỚC nhân vật (nền sáng: vàng hồng; nền tối: màu viền). Khoá `ost_vet_sang` tuỳ biến theo ảnh nền:
  - `false`: tắt hẳn quầng sáng.
  - `true` hoặc `"am"` (mặc định): giữ quầng sáng ấm.
  - `"tu_dong"`: tự hoà theo màu viền / tông ảnh nền.
  - `"vang"`, `"hong"`, `"lanh"`: đổi tông màu quầng sáng.
  - `"bokeh"`: 4 đốm bokeh tròn trôi nhẹ.
  - Object `{"mau": ..., "manh": 1.0, "kieu": "dai"|"bokeh"|"nhe", "so": 4, "vi_tri": [...]}`: chỉnh màu (`#RRGGBB` / `[r,g,b]` / tên preset), độ mạnh, kiểu và vị trí tuỳ biến.

**Đáy:**
- Đường kẻ mảnh x 465–1455, y 955 là thanh tiến trình: phần đã phát sáng hơn, có trái tim đỏ hồng chạy (file vẫn tên `khung/sao.png`).
- Spectrum vạch mảnh nằm ngay trên đường kẻ, màu trắng (nền tối: màu viền).
- Nhãn chữ giãn rộng ở giữa đáy.
- `ost_thanh: [x0, x1]` (từ 10/12/2026): dời cả cụm đáy (đường kẻ + tim chạy + spectrum + nhãn) vào khoảng ngang đó; spectrum tự bớt vạch cho vừa. Không ghi thì giữ 465–1455. Dùng khi nhân vật, chân mic hay tay đứng giữa đáy: đo mép trái nhân vật trên `khung/mat_na.png` ở y 955 và 1032, đặt x1 cách mép đó ít nhất 20 px. Ca sĩ quán bar: `[110, 720]`.
- Logo kênh và nút Suscríbete giống mọi mẫu.

**Lời bài hát:** bố cục `ost` (căn trái, dưới dòng phụ, chữ không chân), tự bật khi có file lời.

**Kiểm tra sau build:**
- Xem thumbnail: chữ không đè nhân vật, chữ nền mờ nằm đúng chỗ.
- Cụm đáy (đường kẻ, spectrum, nhãn) không được cắt chân mic, tay hay người; cắt thì dùng `ost_thanh`.
- `render --t 20`: xem chữ hiện dần, trái tim chạy và nốt nhạc bay.
- Kết quả build có bảng màu đã chọn; nền tối thì màu vân phải là vàng / cam / đỏ, không phải trắng.
- Ảnh có logo nhãn hàng (áo đấu…) thì nhắc người dùng.

### Hiệu ứng mở đầu giới thiệu kênh & chủ đề (`intro_kenh`)

Bổ sung ngày 20/12/2026 (**v1.4.0**, `INTRO_KENH_PHIEN_BAN = 1`). Mở đầu 10 giây theo bố cục **nền mờ + biểu trưng giữa khung kèm 4 tia chéo → lấy nét mượt (rack-focus) → thẻ bài góc dưới trái**, thiết kế theo thẩm mỹ cổ điển lãng mạn (Bolero / Balada): vàng champagne, trắng ngà, *Great Vibes*, *Cormorant Garamond*, *Playfair Display Bold*, nhung tối viền vàng — **không** dùng neon, glitch hay kiểu EDM.

**Cách bật (dùng được cho MỌI mẫu):**
- Nhanh (tự lấy chữ từ `project.json` và `_cong_cu\kenh.json`): `"intro_kenh": true`
- Tùy chỉnh chi tiết:
  ```json
  "intro_kenh": {
    "dong_tren": "Boleros",
    "chu_de": "NOCHES DE ROMANCE",
    "ten_kenh": "BOLEROS CON CANAS",
    "vong_cung": "CANCIONES PARA TODA LA VIDA",
    "bieu_tuong": "tu_dong",
    "tong": "co_dien",
    "giay": 5.5,
    "the_bai": true,
    "the_bai_chinh": "Contigo en la Distancia",
    "the_bai_phu": "BOLEROS CON CANAS"
  }
  ```

**Các khóa tùy chọn:**
- `dong_tren`: dòng trên cùng chữ viết tay *Great Vibes* (hoặc *Playfair Italic* ở tông `bac`). Mặc định lấy `title_line1` hoặc `"Baladas"`.
- `chu_de`: dòng chủ đề CHỮ HOA giãn rộng (*Cormorant Garamond* thanh mảnh). Mặc định lấy `title_line2` / `subtitle` / `phu_de` kênh.
- `ten_kenh`: tên kênh tâm điểm (*Playfair Display Bold* chuyển sắc vàng kim / bạc / đỏ rượu). Mặc định lấy `kenh.ten` hoặc tách khoảng trắng từ `handle`.
- `vong_cung`: dòng chữ uốn vòng cung phía dưới biểu trưng. Mặc định lấy `kenh.phu_de` hoặc `"MÚSICA CON ALMA"`.
- `bieu_tuong`: `"tu_dong"` (dùng đĩa tròn logo kênh viền vàng đôi nếu có ảnh kênh, không có thì `"tim_not"`), hoặc chọn tay `"logo"`, `"tim_not"`, `"dia_than"`, `"micro"`, `"khong"`.
- `tong`: tự chọn theo mẫu (`"co_dien"` cho `ost_bac` tông ấm / `ost_vet_sang: "am"`, `"bac"` cho `ost_bac` nền sáng, `"sang"` cho `sang_lang_man`).
- `giay`: thời lượng Pha A (mặc định `5.5` giây). Pha B (`the_bai`) kéo dài thêm `4.5` giây (tổng ~`10` giây).
- `the_bai`: hiện thẻ bài lãng mạn ở góc dưới trái sau khi nền lấy nét. Mặc định `true` cho `bai_le`/`playlist_dong` thường, `false` cho `ost_bac` và 4 mẫu danh sách.
- `the_bai_chinh`, `the_bai_phu`: chữ chính / phụ trên thẻ bài (mặc định tên bài đầu tiên & tên kênh).

**Dòng thời gian & tránh chồng chéo:**
- Pha A (`0` → `giay`): nền làm mờ 1/4 độ phân giải → 4 tia chéo vàng mảnh có hạt thoi nhỏ vươn êm → biểu trưng & chữ mờ dần vào kèm bụi sáng ấm → thu tia & tan mượt đúng lúc nền lấy nét.
- Sau khi biểu trưng tan hẳn (`giay - 0.20`), tiêu đề chính, thanh sóng và tim chạy mới hiện dần vào (không đè lên nhau). Lời bài hát tự ẩn trong suốt `intro_kenh`.
- Khi cần chép file dự án: kèm `khung\intro_kenh.mov` (và `khung\nen_intro.jpg` nếu có). Filter FFmpeg đảm bảo không có dấu cách / ngoặc kép (an toàn PowerShell 5.1).

**Xem thử nhanh trên 1 ảnh (không cần MP3):**
```powershell
python -I dung_video.py intro-kenh <ảnh> [-o out.mp4] [--tong co_dien|bac|sang] [--dong-tren ...] [--chu-de ...] [--ten-kenh ...] [--vong-cung ...] [--the-bai --the-bai-chinh ... --the-bai-phu ...]
```

## Playlist nền động (`"mode": "playlist_dong"`)

Nhiều bài, KHÔNG có danh sách bài trên hình. Mỗi bài có thể có nền riêng (ảnh). Giữa hai nền khác nhau có chuyển cảnh `xfade` 1,5 giây đúng ranh giới bài. Nhiều bài liền nhau cùng nền thì gộp lại, không chuyển cảnh.

```json
{
  "mode": "playlist_dong", "kieu": "bolero_tieu_de",
  "project_dir": "%USERPROFILE%\\Videos\\AI Music\\Dung video\\<slug>",
  "background": "<ảnh nền chung / dự phòng>",
  "title": "Boleros Para Recordar", "handle": "@TenKenh",
  "tracks": [
    {"audio": "<mp3>", "src_device": "C:\\...\\01.mp3", "title": "Tu Madrugada", "background": "<ảnh riêng, tuỳ chọn>"},
    {"audio": "<mp3>", "src_device": "...", "title": "..."}
  ],
  "output_name": "...", "youtube_title": "...", "youtube_description": "...", "hashtags": "..."
}
```

- **`bolero_tieu_de`** (học từ "10 Boleros"):
  - Tên mỗi bài hiện từ giây 1,8 đến giây 10,8 của bài. Bài lẻ ở bên trái, bài chẵn ở bên phải. Có thể ép một bên bằng `callout_side`.
  - Ba kiểu chữ xoay vòng (`callout_variants`):
    - `xanh`: vệt cọ xanh chuối, CHỮ HOA Oswald.
    - `trang`: vệt cọ trắng, chữ viết tay Kaushan.
    - `vang`: CHỮ HOA vàng có lấp lánh.
  - Thêm cánh hoa hồng rơi và sao lấp lánh. Nút đăng ký hiện mỗi 7 phút.
  - Khoá tuỳ chọn: `callout_seconds` (mặc định 9).
- **`bolero_mo_dau`** (học từ "Boleros Románticos 58 min"):
  - Giây 0,8 đến `intro_seconds` (mặc định 14) có thẻ mở đầu ở phía `side`:
    - tên kênh (hoặc `brand`) vàng có gạch hai bên;
    - `title_line1` viết tay vàng (vd "Grandes");
    - `title_line2` CHỮ RẤT TO vàng nổi khối 3D (vd "Boleros");
    - `title_line3` CHỮ HOA (vd "de México"). `line3_colors` = 3 màu chuyển ngang, vd cờ Mê-hi-cô `[[0,150,70],[245,245,245],[210,30,40]]`;
    - `tagline` có tim hai đầu (vd "Amor • Pasión • Sentimiento").
  - Sau đó hiện lâu lâu:
    - khẩu hiệu `slogans` (danh sách) chữ nhiều màu ở giữa dưới, mỗi 170 giây (`slogans_every`);
    - nút đăng ký mỗi 330 giây (`subscribe_every`).
  - Thêm sao lấp lánh và đốm sáng bay lên.
- Khoá chung:
  - `particles`: danh sách trong `canh_hoa`, `lap_lanh`, `dom_sang`, hoặc `[]` để tắt.
  - `spectrum` / `progress`: true để bật.
  - `song_transition`: giây chuyển cảnh giữa hai bài.
  - `lang`: `es`, `en`, `vi`, `pt` hoặc `it`, để đổi chữ nút đăng ký. Muốn chữ riêng thì ghi `sub_text`.
- `mo_ta_youtube.txt` tự có mốc thời gian từng bài.

### Kỹ thuật của playlist nền động và lớp theo thời gian

- Lớp theo thời gian (tên bài, thẻ mở đầu, nút đăng ký, khẩu hiệu; lời bài hát là phụ đề ASS, xem mục riêng). Ảnh giống nhau, ví dụ nút đăng ký lặp lại, dùng chung một file PNG:
  - Mỗi sự kiện là một ảnh RGBA 1920×1080 có mờ dần vào/ra theo bước 0,1 giây. Các sự kiện chồng nhau được ghép chung một ảnh.
  - Tất cả ghi thành `khung/lop/*.png` + `lop.ffconcat` (mỗi dòng tối đa 5 giây), đọc bằng concat demuxer rồi chồng lên dưới dạng `yuva420p`.
- Hạt bay:
  - `khung/hat.mov` là clip PNG có kênh alpha, 960×540, 25 fps, 10 giây. Mọi chuyển động tuần hoàn đúng 10 giây nên lặp liền mạch. File nặng khoảng 4–8 MB.
  - Khi render: `format=yuva420p` trước rồi mới `scale` lên 1080p.
- Tốc độ:
  - Ảnh tĩnh vào với `-framerate 1`, và `fps=30` đặt CUỐI chuỗi chuẩn hoá, nên mỗi giây chỉ giải mã và scale ảnh một lần.
  - Playlist nền động 3 ảnh + cánh hoa + lớp chữ: từ 145 giây xuống 52 giây cho 2 phút video trên cloud.
- Font thêm (OFL): `Oswald[wght].ttf` (chữ hẹp đậm) và `KaushanScript-Regular.ttf` (viết tay kiểu cọ, thiếu một số dấu tiếng Việt nên tự đổi sang Playfair nghiêng khi thiếu chữ). Trong `font()` gọi là `cond` và `brush`.

## Viết tiêu đề và mô tả video (học từ 14 kênh cùng thể loại, 11/2026)

Các kênh đã xem, ghi theo dạng sub · tổng view · video cao nhất. Đa số là kênh mới 2025–2026 làm nhạc AI.
- Renato Valdés | Baladas & Boleros: 34,8K · 14,8M · 4,0M
- Botuna (giọng "Michael Bennet"): 31,5K · 11,2M · 6,0M
- Naile Baladas con Alma: 17K · 8,3M · 2,4M
- Valentino Montiel & Isabel Monteluz: 43,8K · 8,5M · 1,1M
- Golden Heart Ballads: 34,5K · 4,4M · 1,3M (album 57 phút)
- Nam Nova (VN): 55,5K · 14,7M, +176% sub trong 30 ngày, cover Alfredo L. Romaguera có ghi tác giả
- Veloura: 19,6K · 5,9M
- Boleros Eternos: 36,1K · 6,0M (tuyển tập 1,5 giờ)
- Alma Latina: 10,1K, +117%/30 ngày
- Các kênh khác: Corazón de Oro Viejitas, Blues Latino, Eduardo De León, Sabor a Manzana (video lời bài hát của ca sĩ thật — mô hình khác)
- nodal solis: 7,4M, nhưng dựa vào tên Christian Nodal → KHÔNG bắt chước.

Tỉ lệ like/view thường 1–3,6%. Cao nhất là bài "để tặng người yêu" và chủ đề tuổi già, gia đình (khán giả 45+).

**Tiêu đề bài lẻ**
- Dài 60–100 ký tự, viết cùng ngôn ngữ bài hát.
- 1–2 emoji đặt sau tên bài: ❤️ (yêu), 💔 (buồn), 🙏 (đức tin), 🌹 (điểm xuyết).
- Dùng "…" để gây tò mò, "|" để tách cụm. Tên bài có thể VIẾT HOA để nổi bật.

6 công thức (chọn theo bài):
1. Ca sĩ - TÊN BÀI ❤️ câu móc | thể loại. Vd "Renato Valdés - QUÉDATE CONMIGO ❤️ Una Canción de Amor Para Toda la Vida | Balada Romántica".
2. Câu móc tò mò đứng trước, tên kênh để cuối (nhóm video nhiều view nhất). Vd "La Canción que Emocionó a Todos | Nadie Esperaba Ese Momento ❤️ Balada Romántica | Renato Valdés".
3. Tâm sự ngôi thứ nhất. Vd "💔 Lo Di Todo… y Me Quedé Sin Nada | Te Di Mi Vida y Me Perdí | Balada de Naile".
4. Để tặng. Vd "Eres a Quien Esperaba – Mi Sueño Favorito Hecho Canción" hoặc "La canción más hermosa para dedicar | Llegaste a mi vida".
5. Đời người, tuổi già. Vd "La Vejez | Una Canción Que Te Hará Valorar La Vida" hoặc "Que Se Note Que Has Vivido ❤️ | Todavía Hay Mucho Por Vivir".
6. Bài kinh điển (cover): câu móc | tên bài gốc - ca sĩ. Vd "No Era Solo una Canción… Era Toda una Vida | A Mi Manera - …".

Cụm hay dùng: Emocionó a Todos, Hizo Llorar a…, Toca / Llega al Alma, Para Toda la Vida, Que Nunca Se Olvidan, Para Dedicar, Nadie Esperaba…, Si Aún Extrañas a Alguien… Escucha Esto.

**Tiêu đề playlist / album (25–90 phút)**
- Ca sĩ – tên album 💔 | El Álbum Que Hizo Llorar a Todos.
- Lấy bài hit của kênh làm tên tuyển tập, kèm số bài. Vd "❤️ El Amor No Tiene Edad | 5 Canciones Que Llegan al Corazón".
- Thể loại VIẾT HOA + số phút. Vd "BOLEROS ROMÁNTICOS ❤️ 58 Minutos de Amor y Nostalgia | …".
- Nhạc xưa thì ghi thêm thập niên: "… de los Años 50 y 60".

**Mô tả**
`write_youtube_desc` tự dựng mô tả khi có hồ sơ kênh (`cfg["kenh"]` hoặc `_cong_cu\kenh.json`). Chưa có hồ sơ thì giữ dạng ngắn cũ. Thứ tự các phần:
1. Lặp lại tiêu đề (SEO).
2. `youtube_description`: 1–3 câu móc cảm xúc.
3. "❤️ Bienvenido a <kênh> — <khẩu hiệu>".
4. ━━━ "🎧 Canción de hoy" (bài lẻ), hoặc "🎵 LISTA DE CANCIONES" có mốc giờ. Chapter: bắt đầu 00:00, ≥3 mốc, mỗi mốc ≥10 s.
5. `cau_chuyen`: 2–4 câu kể chuyện bài hát.
6. ━━━ Câu hỏi bình luận (`cau_hoi`, hoặc câu mặc định), rồi 👍 like, 🔔 đăng ký, 💌 chia sẻ.
7. `credits` (bắt buộc với bài cover: tên bài, tác giả gốc, link nếu có).
8. Dòng ghi chú AI.
9. Chữ ký "<kênh> — <khẩu hiệu>".
10. Hashtag: tối đa 15. Cái đầu là hashtag tên kênh, 2 cái sau là thể loại. YouTube hiện 3 cái đầu phía trên tiêu đề; quá 60 thì bị bỏ hết. Không nhồi từ khoá.

**Từ khoá ưu tiên & đang tăng trưởng (Boleros con Canas, cập nhật 20/12/2026)**
- **Ưu tiên lồng tự nhiên vào tiêu đề, 2 câu đầu `youtube_description` và 3 hashtag đầu:**
  - *Nhóm volume lớn / đang tăng trưởng:* `boleros de oro` (đang tăng mạnh), `boleros del recuerdo` (lượng tìm cao, cạnh tranh thấp), `boleros`, `boleros románticos`, `boleros mix` (dùng cho video playlist).
  - *Nhóm mở rộng đúng tệp 45+:* `baladas románticas en español`, `música romántica del ayer`, `viejitas pero bonitas`, `canciones para recordar`, `música para el alma`, `canciones para dedicar al amor`, `boleros clásicos inolvidables`, `boleros para escuchar de noche`.
- **Tránh dùng (lệch nội dung hoặc sai ngữ pháp):** `boleros instrumentales` (kênh có giọng hát & lời), `boleros con banda`, `boleros mexicanas`, `las mejores boleros`.

**Không làm** (rủi ro chính sách và bản quyền):
- Không dùng tên ca sĩ thật để câu view ("Christian Nodal", "ft. Carlos Santana" giả).
- Không dùng nhân vật / giọng ca của kênh khác (Michael Bennett, Renato Valdés, Yu Menglong…).
- Bài cover phải ghi tác giả gốc trong `credits`.
- Giọng hoặc hình AI trông như thật: khi đăng, bật mục "Nội dung bị thay đổi hoặc là nội dung tổng hợp" trong YouTube Studio, và giữ dòng ghi chú AI (`"ai": true`, mặc định).

## Kênh YouTube: tên, ảnh đại diện, ảnh bìa, giới thiệu (lệnh `kenh`)

**Mẫu ảnh đại diện chung của các kênh trên:**
- Huy hiệu TRÒN nền đen ấm, viền vàng 2 lớp.
- Chữ vàng chuyển sắc, serif VIẾT HOA giãn chữ, vạch ngăn có tim ở giữa.
- Có 4 kiểu (xem `Dung video\mau_bo_nhan_dien_kenh.jpg`).

1. **Đặt tên kênh** (Claude đề xuất 6–10 tên, người dùng chọn). Công thức:
   - Nhân vật ca sĩ: Tên + Họ Tây Ban Nha tự đặt, có thể thêm "| Baladas & Boleros" (kiểu Renato Valdés, Naile Baladas con Alma).
   - Thể loại + cảm xúc: [Boleros / Baladas / Canciones / Melodías / Voces / Ecos / Rincón / Serenata] + [del / de / con] + [Alma / Corazón / Recuerdo / Oro / Amor / Luna] (kiểu Boleros Eternos, Rincón del Recuerdo, Luna y Bolero).
   - Từ thương hiệu ngắn 2–3 âm tiết (kiểu Veloura, Nam Nova).
   - Tiêu chí: ≤25 ký tự, dễ đọc với người nói tiếng Tây Ban Nha, có dấu đúng. Handle 3–30 ký tự, không dấu.
   - Kiểm tra trùng: dùng `search_web` kiểm tra tên kênh và handle dự kiến; tên đã có kênh hoạt động thì loại.
   - Không dùng tên ca sĩ thật hay tên giống kênh khác.
2. **Viết `kenh.json`:**
   ```json
   {"project_dir": "%USERPROFILE%\\Videos\\AI Music\\Dung video\\Kenh_<slug>", "ten": "Serenata Eterna", "handle": "@SerenataEterna",
    "slogan": "Donde cada canción cuenta una historia de amor", "phu_de": "Boleros y Baladas",
    "the_loai": ["baladas románticas", "boleros", "canciones de amor en español"], "lich_dang": "Nuevas canciones cada semana",
    "nhan_vat": "", "gioi_thieu_nhan_vat": "", "email": "", "lang": "es", "ai": true,
    "hashtag_kenh": ["#BolerosRomanticos", "#MusicaRomantica"], "tu_khoa": ["boleros románticos", "baladas en español"],
    "avatar": {"kieu": "chan_dung|monogram|bieu_tuong|chu_ky", "anh": "<ảnh ca sĩ>", "zoom": 1.0, "anchor_x": 0.5, "anchor_y": 0.25,
               "chu_cai": "SE", "bieu_tuong": "tim_not|micro|dia_than", "dong_cuoi": "con Sentimiento", "mot_dong": false},
    "banner": {"bo_cuc": "logo_trai|giua|nhan_vat", "anh": "<ảnh nền>", "toi": 0.45, "anchor_y": 0.5,
               "anh_nhan_vat": "<ảnh ca sĩ>", "phia_chu": "trai|phai", "nv_anchor_x": 0.5, "ten_viet_tay": false}}
   ```
   Các kiểu ảnh đại diện (`avatar.kieu`):
   - `chan_dung`: ảnh ca sĩ trong vòng tròn, tên 2 dòng phía dưới. Chỉnh `anchor_x/anchor_y` để mặt nằm ở nửa trên.
   - `monogram`: 2 chữ cái lồng nhau, tên, `phu_de`, `dong_cuoi` viết tay.
   - `bieu_tuong`: biểu tượng vàng, tên chạy vòng cung phía dưới.
   - `chu_ky`: tên viết tay vàng trên nền bokeh (hoặc trên `anh`).
   Các bố cục ảnh bìa (`banner.bo_cuc`):
   - `logo_trai` (mặc định): ảnh đại diện tròn bên trái, chữ bên phải.
   - `giua`: chữ ở giữa.
   - `nhan_vat`: ảnh ca sĩ ở một bên, chữ ở bên kia.
3. **Chạy** `python -I dung_video.py kenh <kenh.json>`. Lệnh tạo ra:
   - `anh_dai_dien.png` 800×800 và `anh_dai_dien_tron_xem_thu.png`.
   - `logo_watermark_150.png` (Studio > Tuỳ chỉnh > Thương hiệu > Hình mờ).
   - `anh_bia_2560x1440.jpg`: chữ và logo nằm trong vùng an toàn 1546×423 ở giữa; dưới 6 MB.
   - `anh_bia_xem_thu.jpg`: có khung cho thấy vùng hiện trên TV / máy tính / điện thoại.
   - `gioi_thieu_kenh.txt`: phần Giới thiệu ≤1000 ký tự, kèm tên, handle, độ dài và từ khoá kênh.
   - `kenh.json`: hồ sơ kênh.
4. **Kiểm tra:** xem bản tròn và ảnh bìa xem thử ở cỡ nhỏ. Mặt không bị che, chữ đọc được khi ảnh tròn chỉ còn ~100 px.
5. **Commit** vào `AI Music\Dung video\Bo nhan dien kenh\<Tên kênh>\`.
   - Khi người dùng chọn kênh này để dùng: chạy `chon-kenh` trên bản cloud (có cùng cấu trúc thư mục), rồi commit `_cong_cu\kenh.json`. Từ đó mọi lần `build` tự có handle, logo góc, nút đăng ký và mô tả theo giọng kênh.
   - 30/11/2026 người dùng đã chọn **Boleros con Canas**. 3 bộ La Rocola del Corazón, Gael Montenegro, Velas y Boleros vẫn giữ trong cùng thư mục.
6. **Mẫu giới thiệu kênh** (tool tự viết, Claude có thể chỉnh):
   - Chào mừng + khẩu hiệu.
   - "Aquí encontrarás <thể loại> para escuchar, recordar y sentir".
   - Câu về nhân vật ca sĩ (nếu có).
   - "Si alguna vez amaste… este canal es para ti".
   - Lịch đăng, lời mời đăng ký, chia sẻ.
   - Ghi chú AI, email.
   - Chữ ký và 3–6 hashtag.

## Ghi chú kỹ thuật

- Cách render:
  - Hình: concat demuxer đọc khung PNG, **mỗi khung được lặp theo từng đoạn 1 giây** trong `khung.ffconcat`. Đừng sửa thành mỗi khung một dòng kéo dài cả bài: luồng hình sẽ "nhảy cóc" hàng trăm giây, FFmpeg dồn hàng nghìn khung 1080p và tràn RAM (đã gặp lỗi ở giây ~628).
  - Âm thanh: concat filter ghép các MP3 (resample về 48kHz stereo).
  - Spectrum: `showfreqs` với `rate=fps` và `overlap = 1 − (48000/fps)/4096`, để mỗi khung spectrum khớp đúng thời gian.
  - Ghép overlay, xuất libx264 + AAC 192k, `-t` bằng tổng thời lượng.
- **Không** đặt filter `fps` ngay sau `showfreqs`. Timestamp EOF của nó làm `fps` sinh ra hàng giờ frame thừa.
- Đã thử: 5 bài, tổng 17 phút, render mất 7,5 phút trên máy 2 nhân, bộ nhớ đỉnh khoảng 460MB, video ra khoảng 62MB.
- Font Playfair Display / Great Vibes / Cormorant Garamond / Montserrat đều dùng giấy phép OFL và hỗ trợ đầy đủ dấu tiếng Việt và tiếng Tây Ban Nha. Chữ số dùng `lnum` (số thẳng hàng). Cỡ chữ danh sách tự thu nhỏ để tên bài dài nhất (in đậm) vẫn vừa.
- Nếu người dùng báo lỗi khi render: xin ảnh chụp màn hình. Lỗi hay gặp là thiếu file nhạc nguồn (đã bị dời hoặc xoá khỏi `_dau_vao`).
- `dung_video.py render <thư mục dự án>` là bản Python của `render_video.ps1`, dùng cho chế độ gửi trong chat.
  - Làm: chép nhạc, đặt `FONTCONFIG_FILE`, chạy FFmpeg theo `render_plan.json`, ghi `_dang_render.mp4` rồi đổi tên.
  - Tuỳ chọn: `--crf`, `--preset`, `--t` (chỉ render N giây đầu), `--out`, `--720p`, `--progress <file>`.
  - In 1 dòng JSON: đường dẫn video, số MB, số giây render.
  - Đã thử 12/2026 trên các kiểu plan: danh sách + lời + lớp, kiểu cũ `frames_concat`, playlist nền động.
- Nhánh `inputs` của `render_plan.json` (playlist nền động, và mọi dự án có lời hoặc nút đăng ký) liệt kê đầu vào theo đúng thứ tự của filter. Trong filter, mọi đầu vào đưa vào `xfade` phải qua `fps=` để cùng timebase, nếu không `xfade` sẽ báo lỗi.
- Filter không được có dấu cách hay ngoặc kép, vì PowerShell 5.1 truyền nguyên chuỗi (code có assert).