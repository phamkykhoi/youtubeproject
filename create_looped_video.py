#!/usr/bin/env python3
"""
Script để tạo video dài từ video ngắn và audio ngắn bằng cách lặp lại mượt mà.
Video và audio sẽ được lặp lại đến thời lượng mục tiêu và kết hợp với nhau.
"""

import argparse
import os
import subprocess
import shutil
import tempfile


def get_duration(file_path, is_audio=False):
    """Lấy thời lượng của file video hoặc audio bằng ffprobe."""
    stream_type = 'a:0' if is_audio else 'v:0'
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', stream_type,
        '-show_entries', 'stream=duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        file_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        duration = float(result.stdout.strip())
        return duration
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Không thể đọc thời lượng của file {file_path}: {e}")
    except ValueError as e:
        raise RuntimeError(f"Không thể parse thời lượng từ file {file_path}: {e}")


def create_looped_video(video_path, audio_path, target_hours, target_minutes, output_path):
    """
    Tạo video dài bằng cách lặp lại video và audio đến thời lượng mục tiêu.
    
    Args:
        video_path (str): Đường dẫn đến file video mp4 (7 giây)
        audio_path (str): Đường dẫn đến file audio mp3 (5:42)
        target_hours (int): Số giờ mục tiêu
        target_minutes (int): Số phút mục tiêu
        output_path (str): Đường dẫn file output
    
    Returns:
        str: Đường dẫn đến file output
    """
    # Kiểm tra file tồn tại
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Không tìm thấy file video: {video_path}")
    
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Không tìm thấy file audio: {audio_path}")
    
    # Kiểm tra FFmpeg
    if not shutil.which('ffmpeg'):
        raise RuntimeError("FFmpeg chưa được cài đặt. Hãy cài đặt bằng: brew install ffmpeg")
    
    print(f"📹 Đang phân tích video: {video_path}")
    print(f"🎵 Đang phân tích audio: {audio_path}")
    
    # Lấy thời lượng của video và audio
    video_duration = get_duration(video_path, is_audio=False)
    audio_duration = get_duration(audio_path, is_audio=True)
    
    # Tính thời lượng mục tiêu (giây)
    target_duration = (target_hours * 3600) + (target_minutes * 60)
    
    print(f"\n📊 Thông tin:")
    print(f"   Video gốc: {video_duration:.2f} giây ({video_duration/60:.2f} phút)")
    print(f"   Audio gốc: {audio_duration:.2f} giây ({int(audio_duration//60)}:{int(audio_duration%60):02d})")
    print(f"   Thời lượng mục tiêu: {target_duration:.2f} giây ({target_hours}h {target_minutes}m)")
    
    # Tính số lần lặp cần thiết
    video_loops = int(target_duration / video_duration) + 1
    audio_loops = int(target_duration / audio_duration) + 1
    
    print(f"\n🔄 Số lần lặp:")
    print(f"   Video: {video_loops} lần")
    print(f"   Audio: {audio_loops} lần")
    
    # Tạo thư mục tạm
    temp_dir = tempfile.mkdtemp(prefix='looped_video_')
    
    try:
        # Bước 1: Tạo video đã lặp lại
        print(f"\n🎬 Bước 1/3: Đang tạo video lặp lại...")
        temp_video = os.path.join(temp_dir, 'looped_video.mp4')
        
        # Sử dụng stream_loop để lặp video mượt mà
        cmd_video = [
            'ffmpeg',
            '-stream_loop', str(video_loops),
            '-i', video_path,
            '-t', str(target_duration),  # Cắt đến đúng thời lượng mục tiêu
            '-c:v', 'libx264',
            '-preset', 'fast',
            '-pix_fmt', 'yuv420p',
            '-an',  # Không có audio trong video tạm
            '-y',
            temp_video
        ]
        
        subprocess.run(cmd_video, check=True, capture_output=True)
        print(f"   ✓ Video đã được lặp lại")
        
        # Bước 2: Tạo audio đã lặp lại
        print(f"\n🎵 Bước 2/3: Đang tạo audio lặp lại...")
        temp_audio = os.path.join(temp_dir, 'looped_audio.mp3')
        
        # Sử dụng stream_loop để lặp audio mượt mà
        cmd_audio = [
            'ffmpeg',
            '-stream_loop', str(audio_loops),
            '-i', audio_path,
            '-t', str(target_duration),  # Cắt đến đúng thời lượng mục tiêu
            '-c:a', 'aac',
            '-b:a', '192k',
            '-y',
            temp_audio
        ]
        
        subprocess.run(cmd_audio, check=True, capture_output=True)
        print(f"   ✓ Audio đã được lặp lại")
        
        # Bước 3: Kết hợp video và audio
        print(f"\n🎞️  Bước 3/3: Đang kết hợp video và audio...")
        
        cmd_combine = [
            'ffmpeg',
            '-i', temp_video,
            '-i', temp_audio,
            '-c:v', 'libx264',  # Re-encode để đảm bảo đồng bộ chính xác
            '-preset', 'fast',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-t', str(target_duration),  # Đảm bảo đúng thời lượng mục tiêu
            '-movflags', '+faststart',  # Tối ưu cho streaming
            '-y',
            output_path
        ]
        
        print(f"   Đang xuất video: {output_path}")
        print(f"   Quá trình này có thể mất vài phút, vui lòng đợi...")
        
        result = subprocess.run(
            cmd_combine,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"Lỗi khi kết hợp video và audio:\n{result.stderr}")
        
        print(f"\n✓ Hoàn thành! Video đã được lưu tại: {output_path}")
        print(f"  Thời lượng video output: {target_hours}h {target_minutes}m")
        
        # Kiểm tra file output
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
            print(f"  Kích thước file: {file_size:.2f} MB")
        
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
        description="Tạo video dài từ video ngắn và audio ngắn bằng cách lặp lại mượt mà",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  # Tạo video 2 giờ 30 phút
  python create_looped_video.py --video video.mp4 --audio audio.mp3 --hours 2 --minutes 30
  
  # Tạo video 1 giờ 15 phút
  python create_looped_video.py --video video.mp4 --audio audio.mp3 --hours 1 --minutes 15
  
  # Chỉ định file output
  python create_looped_video.py --video video.mp4 --audio audio.mp3 --hours 2 --minutes 30 --output final_video.mp4

Lưu ý:
  - Video và audio sẽ được lặp lại mượt mà đến thời lượng mục tiêu
  - Nhịp độ và tempo của audio gốc sẽ được giữ nguyên
  - Video sẽ được lặp lại đồng bộ với audio
        """
    )
    
    parser.add_argument(
        "--video",
        type=str,
        required=True,
        help="Đường dẫn đến file video mp4 (ví dụ: video.mp4)"
    )
    
    parser.add_argument(
        "--audio",
        type=str,
        required=True,
        help="Đường dẫn đến file audio mp3 (ví dụ: audio.mp3)"
    )
    
    parser.add_argument(
        "--hours",
        type=int,
        required=True,
        help="Số giờ mục tiêu (ví dụ: 2)"
    )
    
    parser.add_argument(
        "--minutes",
        type=int,
        required=True,
        help="Số phút mục tiêu (ví dụ: 30)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        default="output_looped.mp4",
        help="Đường dẫn file output (mặc định: output_looped.mp4)"
    )
    
    args = parser.parse_args()
    
    try:
        create_looped_video(
            args.video,
            args.audio,
            args.hours,
            args.minutes,
            args.output
        )
    except FileNotFoundError as e:
        print(f"❌ Lỗi: {e}")
        return 1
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

