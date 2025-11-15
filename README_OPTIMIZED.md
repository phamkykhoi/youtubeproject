# Hướng dẫn sử dụng extend_video_optimized.py

Script tối ưu để kéo dài video ngắn bằng cách lặp lại video gốc. **Được tối ưu đặc biệt cho Mac M1** với hardware acceleration.

## ⚡ Tối ưu hóa

Script này được tối ưu với các tính năng sau:

1. **FFmpeg trực tiếp** - Nhanh hơn nhiều so với MoviePy (không cần load video vào Python memory)
2. **Hardware Acceleration** - Sử dụng VideoToolbox của Mac M1 để encode nhanh hơn 5-10 lần
3. **Concat Demuxer** - Ghép video không cần re-encode (copy stream trực tiếp)
4. **Tối ưu Memory** - Không load toàn bộ video vào RAM
5. **Multi-threading** - Tự động sử dụng tất cả CPU cores

## 📋 Yêu cầu

### 1. FFmpeg (bắt buộc)

```bash
brew install ffmpeg
```

### 2. Kiểm tra VideoToolbox (tự động)

Script sẽ tự động phát hiện và sử dụng VideoToolbox nếu có sẵn trên Mac M1.

## 🚀 Cách sử dụng

### Cú pháp cơ bản

```bash
python3 extend_video_optimized.py --input <đường_dẫn_video> --minutes <số_phút>
```

### Ví dụ

**Tạo video 30 phút từ input.mp4:**
```bash
python3 extend_video_optimized.py --input input.mp4 --minutes 30
```

**Tạo video 40 phút từ input.mp4:**
```bash
python3 extend_video_optimized.py --input input.mp4 --minutes 40
```

**Sử dụng đường dẫn tuyệt đối:**
```bash
python3 extend_video_optimized.py --input /path/to/your/video.mp4 --minutes 30
```

## 📊 So sánh với script gốc

| Tính năng | extend_video.py | extend_video_optimized.py |
|-----------|----------------|--------------------------|
| Thư viện | MoviePy | FFmpeg trực tiếp |
| Hardware Acceleration | ❌ | ✅ VideoToolbox (Mac M1) |
| Tốc độ ghép video | Chậm (re-encode) | Rất nhanh (copy stream) |
| Memory usage | Cao (load toàn bộ) | Thấp (streaming) |
| Tốc độ encode | Trung bình | Nhanh (5-10x với VideoToolbox) |
| Phù hợp cho | Mọi hệ thống | Mac M1 (tối ưu nhất) |

## 🎯 Kết quả

- File output sẽ được lưu với tên: `output.mp4`
- Video sẽ được lặp lại đều đặn từ video gốc
- Giữ nguyên độ phân giải và FPS của video gốc
- Codec: H.264 với VideoToolbox (Mac M1) hoặc libx264 (fallback)
- Chất lượng cao với bitrate 10Mbps

## ⏱️ Thời gian xử lý ước tính

Với Mac M1 và VideoToolbox:
- Video 30 phút từ video 1 phút: **~2-5 phút**
- Video 40 phút từ video 1 phút: **~3-7 phút**

*(Tùy thuộc vào độ phân giải và độ phức tạp của video)*

## 🔧 Xử lý lỗi

Script tự động:
- Phát hiện VideoToolbox và sử dụng nếu có
- Fallback sang software encoding nếu VideoToolbox không khả dụng
- Kiểm tra FFmpeg trước khi chạy
- Hiển thị thông báo lỗi rõ ràng

## 📝 Ghi chú

- Script sử dụng thư mục tạm để xử lý, tự động dọn dẹp sau khi hoàn thành
- Video output sẽ có thời lượng chính xác bằng số phút bạn chỉ định
- Script sẽ tự động tính số lần lặp cần thiết và cắt chính xác đến thời lượng mục tiêu

## 🆘 Xem thông tin script

```bash
python3 extend_video_optimized.py --help
```





