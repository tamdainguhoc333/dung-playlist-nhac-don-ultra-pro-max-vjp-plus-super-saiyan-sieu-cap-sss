# Dựng Playlist/Nhạc đơn ultra pro max vjp plus super saiyan siêu cấp SSS

Bộ **Antigravity Plugin + Công cụ Windows + Bộ nhận diện kênh** hoàn chỉnh để dựng video nhạc từ MP3 + ảnh nền → MP4 1080p trực tiếp trên máy Windows (không tốn token render cloud).

## Tính năng nổi bật (`v1.4.1`)
- **4 mẫu Playlist có danh sách bài:** `tim_vang`, `album_co_dien`, `sang_lang_man`, `gospel_banner`.
- **Playlist nền động (`playlist_dong`):** `bolero_tieu_de`, `bolero_mo_dau`.
- **Mẫu `ost_bac` (v5, bỏ vân sóng nền mặc định `ost_van: 0`) cho 1 bài hoặc playlist:** nhân vật chuyển động nhẹ, tự động chỉnh bảng màu theo độ sáng nền, giữ lưới `+` hai góc, hỗ trợ `ost_thanh` tránh đè chân mic, và **quầng sáng `ost_vet_sang` tuỳ biến đa dạng** (`"am"`, `"tu_dong"`, `"vang"`, `"hong"`, `"lanh"`, `"bokeh"`, hoặc object tuỳ chỉnh `{mau, manh, kieu, so, vi_tri}`).
- **Chuyển động nhẹ từng bộ phận (`chuyen_dong.py` v5):** tách nhân vật bằng IS-Net, rig `toc`, `vai`, `xoay` (`tach_lop`, `ghim_xa`), `dung_yen`, `tho`, `mat` (`keo`/`anh`), hỗ trợ đa layer RGBA (`anh_lop`, `thu_tu`, `ngoai_nhan_vat`), tự khớp màu layer và `anh_phu` (tạo/chỉnh trực tiếp bằng **Nano Banana** trên Antigravity).
- **Hiệu ứng mở đầu giới thiệu kênh & chủ đề (`intro_kenh`, `v1.4.1`):** mở đầu 10 giây phong cách cổ điển lãng mạn (nền mờ → biểu trưng kênh giữa khung kèm 4 tia chéo vàng mảnh & bụi sáng ấm → lấy nét mượt → thẻ bài nhung tối viền vàng / vào thẳng giao diện chính), tự khớp 3 tông (`co_dien`, `bac`, `sang`), tự lấy tên & logo kênh từ `kenh.json`, kèm lệnh xem thử nhanh `python -I dung_video.py intro-kenh <ảnh>`.
- **Lời bài hát ASS nâng cấp (`v1.3.0`):** tự dựng phụ đề `.srt`/`.vtt`/`.lrc` với hiệu ứng mặc định `karaoke_tan` (chạy sáng từng từ `\kf` + trôi nhẹ lên trên + tan nhòe mờ dần cuối câu), tuỳ chọn `tan_mo` / `thuong` qua `loi_hieu_ung` (`loi_mau_cho`, `loi_mo_cho`, `loi_troi`, `loi_nhoe_cuoi`), và tự căn gọn vùng chữ theo `ost_thanh`.
- **Bộ nhận diện kênh:** logo góc, nút `SUSCRÍBETE` định kỳ, `thumbnail.jpg` và `mo_ta_youtube.txt`.
- **Render trực tiếp trên Windows:** chạy `python -I dung_video.py render` hoặc `Render video.bat` ngay trên máy.

## Cấu trúc thư mục
- `plugin/dung-video-playlist/` — Antigravity plugin (`plugin.json`, `README.md`, `skills/dung-video-playlist/SKILL.md`).
- `vidtool/` — Bộ công cụ Python (`dung_video.py`, `chuyen_dong.py`, `fonts/`, `khung_xuong_mau/`, `kenh.json`, script `.bat`/`.ps1`).
- `Bo nhan dien kenh/` — Bộ nhận diện kênh mặc định **Boleros con Canas**.
- `requirements.txt` — Các thư viện Python cần thiết.
- `setup.ps1` — Script cài đặt tự động toàn bộ plugin, công cụ, thư viện và tải model IS-Net (`isnet-general-use.onnx`).

## Cài đặt nhanh trên Windows (PowerShell)
1. Tải hoặc clone repo này về máy, mở PowerShell trong thư mục repo và chạy:
```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```
Script sẽ tự động kiểm tra (và tự cài qua `winget` nếu máy chưa có **Python 3.12** hoặc **FFmpeg**), kiểm tra hỗ trợ `libass`, cài thư viện Python, cài plugin vào `%USERPROFILE%\.gemini\config\plugins\dung-video-playlist`, chép bộ công cụ vào `%USERPROFILE%\Videos\AI Music\Dung video\_cong_cu\`, tải model `isnet-general-use.onnx` (~170 MB) và kiểm tra `python -I dung_video.py render -h`.
