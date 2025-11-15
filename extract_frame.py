#!/usr/bin/env python3
"""
Script để trích xuất một frame (ảnh) từ video YouTube.
Sử dụng yt-dlp để tải video và FFmpeg để trích xuất frame.
"""

import argparse
import os
import subprocess
import shutil
import tempfile
import re
import time
from pathlib import Path


def check_dependencies():
    """Kiểm tra các dependencies cần thiết."""
    missing = []
    
    if not shutil.which('ffmpeg'):
        missing.append('ffmpeg')
    
    try:
        import yt_dlp
    except ImportError:
        missing.append('yt-dlp')
    
    if missing:
        raise RuntimeError(
            f"Thiếu các dependencies sau: {', '.join(missing)}\n"
            f"Hãy cài đặt bằng:\n"
            f"  pip install yt-dlp\n"
            f"  brew install ffmpeg  # (macOS)"
        )


def download_video(youtube_url, temp_dir, quality='medium'):
    """
    Tải video từ YouTube về thư mục tạm.
    
    Args:
        youtube_url (str): URL của video YouTube
        temp_dir (str): Thư mục tạm để lưu video
        quality (str): Chất lượng video ('low', 'medium', 'high', 'best')
    
    Returns:
        str: Đường dẫn đến file video đã tải
    """
    import yt_dlp
    
    print(f"📥 Đang tải video từ YouTube...")
    print(f"   URL: {youtube_url}")
    
    # Chọn format dựa trên chất lượng
    if quality == 'low':
        format_str = 'worst[ext=mp4]/worst'  # Chất lượng thấp nhất để tải nhanh
        print(f"   Chất lượng: Thấp (để tải nhanh)")
    elif quality == 'medium':
        format_str = 'best[height<=720][ext=mp4]/best[height<=720]/best[ext=mp4]/best'  # 720p hoặc thấp hơn
        print(f"   Chất lượng: Trung bình (720p)")
    elif quality == 'high':
        format_str = 'best[height<=1080][ext=mp4]/best[height<=1080]/best[ext=mp4]/best'  # 1080p hoặc thấp hơn
        print(f"   Chất lượng: Cao (1080p)")
    else:  # best
        format_str = 'best[ext=mp4]/best'  # Chất lượng tốt nhất
        print(f"   Chất lượng: Tốt nhất")
    
    # Cấu hình yt-dlp
    ydl_opts = {
        'format': format_str,
        'outtmpl': os.path.join(temp_dir, 'video.%(ext)s'),
        'quiet': False,
        'no_warnings': False,
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # Lấy thông tin video trước
            info = ydl.extract_info(youtube_url, download=False)
            duration = info.get('duration', 0)
            title = info.get('title', 'Video')
            
            print(f"   Tiêu đề: {title}")
            print(f"   Thời lượng: {duration:.2f} giây ({duration/60:.2f} phút)")
            
            # Tải video
            ydl.download([youtube_url])
            
            # Tìm file đã tải
            video_files = list(Path(temp_dir).glob('video.*'))
            if not video_files:
                raise RuntimeError("Không tìm thấy file video đã tải")
            
            video_path = str(video_files[0])
            print(f"✓ Đã tải video: {video_path}")
            
            return video_path, duration, title
            
    except Exception as e:
        raise RuntimeError(f"Lỗi khi tải video: {e}")


def extract_frame(video_path, output_path, timestamp=0, resolution=None):
    """
    Trích xuất một frame từ video tại thời điểm cụ thể.
    
    Args:
        video_path (str): Đường dẫn đến video
        output_path (str): Đường dẫn để lưu ảnh
        timestamp (float): Thời điểm để lấy frame (giây), mặc định là 0 (frame đầu tiên)
        resolution (tuple, optional): Độ phân giải output (width, height). Nếu None, giữ nguyên độ phân giải gốc
    """
    print(f"\n📸 Đang trích xuất frame tại thời điểm {timestamp:.2f} giây...")
    
    # Lấy thông tin video để tính toán crop
    cmd_info = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        video_path
    ]
    
    result_info = subprocess.run(cmd_info, capture_output=True, text=True)
    if result_info.returncode == 0:
        lines = result_info.stdout.strip().split('\n')
        if len(lines) >= 2:
            video_width = int(lines[0])
            video_height = int(lines[1])
        else:
            video_width = video_height = None
    else:
        video_width = video_height = None
    
    # Xây dựng filter cho FFmpeg
    filters = []
    
    if resolution:
        target_width, target_height = resolution
        print(f"   Độ phân giải mục tiêu: {target_width}x{target_height} (16:9)")
        
        if video_width and video_height:
            # Tính tỷ lệ khung hình hiện tại và mục tiêu
            current_aspect = video_width / video_height
            target_aspect = target_width / target_height  # 16:9 = 1.777...
            
            # Crop để đạt tỷ lệ 16:9 trước khi scale
            if current_aspect > target_aspect:
                # Video rộng hơn 16:9, cần crop chiều rộng
                crop_height = video_height
                crop_width = int(video_height * target_aspect)
                x_offset = (video_width - crop_width) // 2
                y_offset = 0
            else:
                # Video cao hơn 16:9, cần crop chiều cao
                crop_width = video_width
                crop_height = int(video_width / target_aspect)
                x_offset = 0
                y_offset = (video_height - crop_height) // 2
            
            if crop_width != video_width or crop_height != video_height:
                filters.append(f"crop={crop_width}:{crop_height}:{x_offset}:{y_offset}")
                print(f"   Crop: {crop_width}x{crop_height} từ {video_width}x{video_height}")
            
            # Scale lên độ phân giải mục tiêu với Lanczos (chất lượng tốt nhất)
            filters.append(f"scale={target_width}:{target_height}:flags=lanczos")
            print(f"   Scale lên {target_width}x{target_height} với Lanczos filter")
    
    # Sử dụng FFmpeg để trích xuất frame
    cmd = [
        'ffmpeg',
        '-i', video_path,
        '-ss', str(timestamp),  # Thời điểm
        '-vframes', '1',  # Chỉ lấy 1 frame
    ]
    
    # Thêm filter nếu có
    if filters:
        cmd.extend(['-vf', ','.join(filters)])
    
    cmd.extend([
        '-q:v', '2',  # Chất lượng cao (2 là tốt nhất cho JPEG)
        '-y',  # Overwrite output file
        output_path
    ])
    
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise RuntimeError(f"Lỗi khi trích xuất frame:\n{result.stderr}")
    
    if not os.path.exists(output_path):
        raise RuntimeError("Không tạo được file ảnh")
    
    file_size = os.path.getsize(output_path) / 1024  # KB
    print(f"✓ Đã lưu ảnh: {output_path}")
    print(f"   Kích thước: {file_size:.2f} KB")


def extract_frame_from_youtube(youtube_url, output_path=None, timestamp=0, quality='medium', resolution=None):
    """
    Trích xuất một frame từ video YouTube.
    
    Args:
        youtube_url (str): URL của video YouTube
        output_path (str, optional): Đường dẫn để lưu ảnh. Nếu None, sẽ tự động tạo tên
        timestamp (float): Thời điểm để lấy frame (giây), mặc định là 0
        quality (str): Chất lượng video để tải ('low', 'medium', 'high', 'best'). Mặc định 'medium' để cân bằng tốc độ và chất lượng
        resolution (str, optional): Độ phân giải output. Các giá trị: '4K' (3840x2160), '1080p' (1920x1080), hoặc 'WIDTHxHEIGHT'
    
    Returns:
        str: Đường dẫn đến file ảnh đã tạo
    """
    # Kiểm tra dependencies
    check_dependencies()
    
    # Parse resolution
    resolution_tuple = None
    if resolution:
        resolution = resolution.upper().strip()
        if resolution == '4K' or resolution == '2160P':
            resolution_tuple = (3840, 2160)  # 16:9
            print(f"📐 Độ phân giải: 4K (3840x2160, tỷ lệ 16:9)")
        elif resolution == '1080P' or resolution == 'FHD':
            resolution_tuple = (1920, 1080)  # 16:9
            print(f"📐 Độ phân giải: 1080p (1920x1080, tỷ lệ 16:9)")
        elif 'x' in resolution:
            try:
                width, height = map(int, resolution.split('x'))
                resolution_tuple = (width, height)
                print(f"📐 Độ phân giải: {width}x{height}")
            except ValueError:
                raise ValueError(f"Định dạng độ phân giải không hợp lệ: {resolution}. Sử dụng '4K', '1080p', hoặc 'WIDTHxHEIGHT'")
        else:
            raise ValueError(f"Độ phân giải không được hỗ trợ: {resolution}. Sử dụng '4K', '1080p', hoặc 'WIDTHxHEIGHT'")
    
    # Tạo tên file output nếu chưa có
    if output_path is None:
        if resolution_tuple:
            res_str = f"{resolution_tuple[0]}x{resolution_tuple[1]}"
            output_path = f"frame_{int(timestamp)}s_{res_str}.jpg"
        else:
            output_path = f"frame_{int(timestamp)}s.jpg"
    
    # Đảm bảo extension là .jpg hoặc .png
    if not output_path.lower().endswith(('.jpg', '.jpeg', '.png')):
        output_path = output_path + '.jpg'
    
    # Tạo thư mục tạm
    temp_dir = tempfile.mkdtemp(prefix='extract_frame_')
    
    # Tạo thư mục lưu video
    downloads_dir = os.path.expanduser('~/Downloads/crawler')
    os.makedirs(downloads_dir, exist_ok=True)
    
    try:
        # Tải video - nếu cần 4K thì tải chất lượng cao hơn
        if resolution_tuple and resolution_tuple[0] >= 3840:
            if quality == 'low':
                print("⚠️  Cảnh báo: Để có chất lượng tốt cho 4K, khuyến nghị sử dụng --quality high hoặc best")
            if quality == 'medium':
                quality = 'high'  # Tự động nâng chất lượng cho 4K
        
        video_path, duration, title = download_video(youtube_url, temp_dir, quality)
        
        # Lưu video vào thư mục Downloads/crawler
        try:
            # Tạo tên file an toàn từ title
            safe_title = re.sub(r'[^\w\s-]', '', title).strip()
            safe_title = re.sub(r'[-\s]+', '-', safe_title)
            safe_title = safe_title[:100]  # Giới hạn độ dài
            
            # Lấy extension từ file video
            video_ext = os.path.splitext(video_path)[1]
            
            # Tạo tên file với timestamp để tránh trùng lặp
            timestamp_str = time.strftime('%Y%m%d_%H%M%S')
            saved_video_name = f"{safe_title}_{timestamp_str}{video_ext}"
            saved_video_path = os.path.join(downloads_dir, saved_video_name)
            
            # Copy video vào thư mục Downloads/crawler
            shutil.copy2(video_path, saved_video_path)
            print(f"💾 Đã lưu video vào: {saved_video_path}")
        except Exception as e:
            print(f"⚠️  Cảnh báo: Không thể lưu video vào Downloads/crawler: {e}")
        
        # Kiểm tra timestamp hợp lệ
        if timestamp < 0:
            timestamp = 0
        elif timestamp > duration:
            print(f"⚠️  Cảnh báo: Thời điểm {timestamp:.2f}s vượt quá thời lượng video ({duration:.2f}s)")
            print(f"   Sẽ lấy frame tại thời điểm cuối cùng của video")
            timestamp = duration
        
        # Trích xuất frame
        extract_frame(video_path, output_path, timestamp, resolution_tuple)
        
        return output_path
        
    finally:
        # Dọn dẹp thư mục tạm
        try:
            shutil.rmtree(temp_dir)
        except:
            pass


def main():
    """Hàm main để xử lý tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Trích xuất một frame (ảnh) từ video YouTube",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  # Lấy frame đầu tiên (mặc định)
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID"
  
  # Lấy frame tại thời điểm 30 giây
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30
  
  # Lấy frame tại thời điểm 1 phút 30 giây và đặt tên file
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 90 --output my_frame.jpg
  
  # Lấy frame tại thời điểm 2 phút 15 giây
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 135
  
  # Lấy frame với chất lượng thấp để tải nhanh
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30 --quality low
  
  # Lấy frame 4K (3840x2160, tỷ lệ 16:9)
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30 --resolution 4K
  
  # Lấy frame 1080p (1920x1080, tỷ lệ 16:9)
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30 --resolution 1080p
  
  # Lấy frame với độ phân giải tùy chỉnh
  python extract_frame.py --url "https://www.youtube.com/watch?v=VIDEO_ID" --time 30 --resolution 3840x2160
        """
    )
    
    parser.add_argument(
        "--url",
        type=str,
        required=True,
        help="URL của video YouTube (ví dụ: https://www.youtube.com/watch?v=VIDEO_ID)"
    )
    
    parser.add_argument(
        "--time",
        type=float,
        default=0,
        help="Thời điểm để lấy frame (giây). Mặc định là 0 (frame đầu tiên)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Tên file ảnh output (ví dụ: frame.jpg). Mặc định sẽ tự động tạo tên"
    )
    
    parser.add_argument(
        "--quality",
        type=str,
        default='medium',
        choices=['low', 'medium', 'high', 'best'],
        help="Chất lượng video để tải: 'low' (nhanh nhất), 'medium' (720p, mặc định), 'high' (1080p), 'best' (chất lượng tốt nhất)"
    )
    
    parser.add_argument(
        "--resolution",
        type=str,
        default=None,
        help="Độ phân giải ảnh output: '4K' (3840x2160, 16:9), '1080p' (1920x1080, 16:9), hoặc 'WIDTHxHEIGHT' (ví dụ: '3840x2160')"
    )
    
    args = parser.parse_args()
    
    try:
        output_path = extract_frame_from_youtube(
            args.url,
            args.output,
            args.time,
            args.quality,
            args.resolution
        )
        print(f"\n✅ Hoàn thành! Ảnh đã được lưu tại: {output_path}")
        
    except RuntimeError as e:
        print(f"❌ Lỗi: {e}")
        return 1
    except KeyboardInterrupt:
        print("\n\n⚠️  Đã hủy bởi người dùng")
        return 1
    except Exception as e:
        print(f"❌ Lỗi không mong đợi: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

