# YouTube Project - Các công cụ xử lý video

Dự án này bao gồm các script để xử lý video YouTube:
- `extend_video.py`: Kéo dài video ngắn bằng cách lặp lại
- `extract_frame.py`: Trích xuất một frame (ảnh) từ video YouTube

---

## 1. extract_frame.py - Trích xuất ảnh từ video YouTube

Script này giúp bạn lấy một frame (ảnh) từ video YouTube tại thời điểm bất kỳ.

### Cài đặt

```bash
pip install yt-dlp
brew install ffmpeg  # macOS
```

### Cách sử dụng

**Lấy frame đầu tiên (mặc định):**
```bash
python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID"
```

**Lấy frame tại thời điểm cụ thể (giây):**
```bash
python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30
```

**Lấy frame và đặt tên file:**
```bash
python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 90 --output my_frame.jpg
```

**Ví dụ lấy frame tại 2 phút 15 giây:**
```bash
python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 135
```

### Kết quả

- File ảnh sẽ được lưu với tên: `frame_<thời_điểm>s.jpg` (hoặc tên bạn chỉ định)
- Định dạng: JPEG chất lượng cao
- Script sẽ tự động tải video, trích xuất frame và xóa file video tạm

---

## 2. extend_video.py - Kéo dài video

Script này giúp kéo dài video ngắn bằng cách lặp lại video gốc đến thời lượng mong muốn.

## Cài đặt

### 1. Cài đặt MoviePy

```bash
pip install moviepy
```

**Lưu ý:** MoviePy có thể yêu cầu thêm các dependencies khác. Nếu gặp lỗi, bạn có thể cần cài thêm:

```bash
pip install moviepy imageio imageio-ffmpeg
```

### 2. Kiểm tra FFmpeg

MoviePy sử dụng FFmpeg để xử lý video. Nếu chưa có FFmpeg, bạn cần cài đặt:

**macOS:**
```bash
brew install ffmpeg
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt-get install ffmpeg
```

**Windows:**
Tải từ https://ffmpeg.org/download.html và thêm vào PATH

## Cách sử dụng

### Cú pháp cơ bản

```bash
python extend_video.py --input <đường_dẫn_video> --minutes <số_phút>
```

### Ví dụ

**Tạo video 30 phút từ input.mp4:**
```bash
python extend_video.py --input input.mp4 --minutes 30
```

**Tạo video 40 phút từ input.mp4:**
```bash
python extend_video.py --input input.mp4 --minutes 40
```

**Sử dụng đường dẫn tuyệt đối:**
```bash
python extend_video.py --input /path/to/your/video.mp4 --minutes 30
```

## Kết quả

- File output sẽ được lưu với tên: `output.mp4`
- Video sẽ được lặp lại đều đặn từ video gốc
- Giữ nguyên độ phân giải, FPS và chất lượng video gốc
- Codec: libx264 (H.264)

## Lưu ý

- Quá trình xử lý có thể mất vài phút tùy thuộc vào độ dài video và cấu hình máy
- Video output sẽ có thời lượng chính xác bằng số phút bạn chỉ định
- Script sẽ tự động tính số lần lặp cần thiết và cắt chính xác đến thời lượng mục tiêu

## Xem thông tin script

```bash
python extend_video.py --help
```


