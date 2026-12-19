# Dựng Video Playlist (`dung-video-playlist`) v1.4.1

Plugin đóng gói skill dựng video nhạc từ MP3 + ảnh nền → MP4 trực tiếp trên máy Windows (kèm danh sách bài, playlist nền động, mẫu `ost_bac` v5 (tắt vân sóng nền mặc định `ost_van: 0`) với quầng sáng tuỳ biến, chuyển động nhẹ `chuyen_dong.py` v5 đa lớp `anh_lop`, **lời bài hát ASS nâng cấp hiệu ứng chạy sáng từng từ `karaoke_tan` / `tan_mo` / `thuong`**, **hiệu ứng intro 10s giới thiệu kênh & chủ đề (`intro_kenh`, 3 tông cổ điển `co_dien` / `bac` / `sang`)**, logo kênh, nút Suscríbete, thumbnail và tiêu đề/mô tả YouTube).

## Thành phần
- **Skill:** `skills/dung-video-playlist/SKILL.md`

## Công cụ local trên máy
- Bộ script & font: `%USERPROFILE%\Videos\AI Music\Dung video\_cong_cu\` (`dung_video.py`, `chuyen_dong.py` v5, `fonts\`, `khung_xuong_mau\mic_chan_anh_phu.json`)
- Thư mục đầu vào mặc định: `%USERPROFILE%\Videos\AI Music\Dung video\_dau_vao\`
- Bộ nhận diện kênh: `%USERPROFILE%\Videos\AI Music\Dung video\Bo nhan dien kenh\Boleros con Canas\`
- Mô hình tách nền IS-Net: `%USERPROFILE%\Videos\AI Music\Dung video\_cong_cu\mo_hinh\isnet-general-use.onnx`
- Sao lưu: `%USERPROFILE%\Videos\AI Music\Dung video\_sao_luu\`
