#!/usr/bin/env python3
"""
Script để xóa logo khỏi video.
Sử dụng FFmpeg để xóa logo bằng filter delogo hoặc removelogo.
"""

import argparse
import os
import subprocess
import shutil
from pathlib import Path


def check_dependencies():
    """Kiểm tra các dependencies cần thiết."""
    if not shutil.which('ffmpeg'):
        raise RuntimeError(
            "FFmpeg chưa được cài đặt.\n"
            "Hãy cài đặt bằng: brew install ffmpeg  # (macOS)"
        )


def get_video_info(video_path):
    """Lấy thông tin video."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        video_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        lines = result.stdout.strip().split('\n')
        width = int(lines[0])
        height = int(lines[1])
        duration = float(lines[2]) if len(lines) > 2 else 0
        
        return {
            'width': width,
            'height': height,
            'duration': duration
        }
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Không thể đọc thông tin video: {e}")
    except Exception as e:
        raise RuntimeError(f"Lỗi khi xử lý thông tin video: {e}")


def remove_logo(video_path, output_path, x=None, y=None, w=None, h=None, 
                 method='delogo', quality='high'):
    """
    Xóa logo khỏi video.
    
    Args:
        video_path (str): Đường dẫn đến video input
        output_path (str): Đường dẫn đến video output
        x (int): Vị trí X của logo (từ trái sang phải)
        y (int): Vị trí Y của logo (từ trên xuống dưới)
        w (int): Chiều rộng của logo
        h (int): Chiều cao của logo
        method (str): Phương pháp xóa logo ('delogo' hoặc 'removelogo')
        quality (str): Chất lượng output ('high', 'medium', 'lossless')
    """
    # Kiểm tra file tồn tại
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"Không tìm thấy file video: {video_path}")
    
    print(f"📹 Đang phân tích video: {video_path}")
    
    # Lấy thông tin video
    video_info = get_video_info(video_path)
    width = video_info['width']
    height = video_info['height']
    duration = video_info['duration']
    
    print(f"   Độ phân giải: {width}x{height}")
    print(f"   Thời lượng: {duration:.2f} giây ({duration/60:.2f} phút)")
    
    # Nếu không chỉ định vị trí logo, ước tính cho góc phải dưới
    if x is None or y is None or w is None or h is None:
        print("\n📍 Ước tính vị trí logo ở góc phải dưới...")
        # Ước tính logo chiếm khoảng 10-15% chiều rộng và cao
        estimated_w = int(width * 0.12)  # ~12% chiều rộng
        estimated_h = int(height * 0.10)  # ~10% chiều cao
        
        # Góc phải dưới: x = width - w, y = height - h
        x = width - estimated_w - 10  # Trừ thêm 10px để tránh sát mép
        y = height - estimated_h - 10
        w = estimated_w
        h = estimated_h
        
        print(f"   Vị trí ước tính: x={x}, y={y}, width={w}, height={h}")
        print(f"   ⚠️  Nếu logo không đúng vị trí, hãy chỉ định thủ công bằng --x, --y, --w, --h")
    
    # Kiểm tra vị trí hợp lệ
    if x < 0 or y < 0 or x + w > width or y + h > height:
        raise ValueError(
            f"Vị trí logo không hợp lệ:\n"
            f"  Video: {width}x{height}\n"
            f"  Logo: x={x}, y={y}, w={w}, h={h}\n"
            f"  Logo phải nằm trong phạm vi video!"
        )
    
    print(f"\n🎯 Xóa logo tại vị trí:")
    print(f"   X: {x}, Y: {y}")
    print(f"   Kích thước: {w}x{h}")
    print(f"   Phương pháp: {method}")
    
    # Xây dựng filter cho FFmpeg
    if method == 'delogo':
        # delogo filter: x, y, w, h, band (độ mờ), show (hiển thị vùng xóa)
        filter_str = f"delogo=x={x}:y={y}:w={w}:h={h}:band=10:show=0"
    elif method == 'removelogo':
        # removelogo filter: filename (file mask) - cần tạo mask trước
        # Hoặc sử dụng delogo với tham số khác
        filter_str = f"delogo=x={x}:y={y}:w={w}:h={h}:band=10:show=0"
    else:
        raise ValueError(f"Phương pháp không được hỗ trợ: {method}. Sử dụng 'delogo' hoặc 'removelogo'")
    
    # Xác định codec và chất lượng
    if quality == 'lossless':
        # Lossless encoding
        video_codec = 'libx264'
        video_params = ['-crf', '0', '-preset', 'slow']
        print(f"   Chất lượng: Lossless (file sẽ rất lớn)")
    elif quality == 'high':
        # Chất lượng cao
        video_codec = 'libx264'
        video_params = ['-crf', '18', '-preset', 'slow']
        print(f"   Chất lượng: Cao (CRF 18)")
    else:  # medium
        # Chất lượng trung bình
        video_codec = 'libx264'
        video_params = ['-crf', '23', '-preset', 'medium']
        print(f"   Chất lượng: Trung bình (CRF 23)")
    
    # Kiểm tra hỗ trợ VideoToolbox cho Mac M1
    check_vt = subprocess.run(
        ['ffmpeg', '-hide_banner', '-encoders'],
        capture_output=True,
        text=True
    )
    has_videotoolbox = 'h264_videotoolbox' in check_vt.stdout
    
    if has_videotoolbox and quality != 'lossless':
        print("🚀 Sử dụng hardware acceleration (VideoToolbox) cho Mac M1...")
        video_codec = 'h264_videotoolbox'
        if quality == 'high':
            video_params = ['-b:v', '10M', '-allow_sw', '1']
        else:
            video_params = ['-b:v', '5M', '-allow_sw', '1']
    
    # Xây dựng lệnh FFmpeg
    cmd = [
        'ffmpeg',
        '-i', video_path,
        '-vf', filter_str,
        '-c:v', video_codec,
    ]
    
    cmd.extend(video_params)
    
    # Copy audio stream
    cmd.extend([
        '-c:a', 'copy',  # Copy audio không re-encode
        '-movflags', '+faststart',  # Tối ưu cho streaming
        '-y',  # Overwrite output file
        output_path
    ])
    
    print(f"\n💾 Đang xử lý video: {output_path}")
    print("   Quá trình này có thể mất vài phút, vui lòng đợi...")
    
    # Chạy FFmpeg
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise RuntimeError(f"Lỗi khi xử lý video:\n{result.stderr}")
    
    if not os.path.exists(output_path):
        raise RuntimeError("Không tạo được file video output")
    
    # Thông tin file output
    file_size = os.path.getsize(output_path) / (1024 * 1024)  # MB
    input_size = os.path.getsize(video_path) / (1024 * 1024)  # MB
    
    print(f"\n✅ Hoàn thành! Video đã được lưu tại: {output_path}")
    print(f"   Kích thước input: {input_size:.2f} MB")
    print(f"   Kích thước output: {file_size:.2f} MB")
    print(f"   Logo đã được xóa tại vị trí ({x}, {y}) với kích thước {w}x{h}")


def main():
    """Hàm main để xử lý tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Xóa logo khỏi video",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  # Xóa logo tự động (ước tính vị trí góc phải dưới)
  python remove_logo.py --input sources/video01.mp4 --output output_no_logo.mp4
  
  # Xóa logo với vị trí chỉ định cụ thể
  python remove_logo.py --input sources/video01.mp4 --output output_no_logo.mp4 \\
    --x 1100 --y 600 --w 150 --h 80
  
  # Xóa logo với chất lượng lossless
  python remove_logo.py --input sources/video01.mp4 --output output_no_logo.mp4 --quality lossless
  
  # Xóa logo với phương pháp removelogo
  python remove_logo.py --input sources/video01.mp4 --output output_no_logo.mp4 --method removelogo

Lưu ý:
  - Nếu không chỉ định --x, --y, --w, --h, script sẽ tự động ước tính logo ở góc phải dưới
  - Để xác định vị trí logo chính xác, bạn có thể:
    1. Mở video và xem tọa độ logo
    2. Hoặc sử dụng tool như VLC để xem tọa độ khi pause
  - Chất lượng 'lossless' sẽ tạo file rất lớn nhưng giữ nguyên chất lượng gốc
        """
    )
    
    parser.add_argument(
        "--input",
        type=str,
        required=True,
        help="Đường dẫn đến video input (ví dụ: sources/video01.mp4)"
    )
    
    parser.add_argument(
        "--output",
        type=str,
        required=True,
        help="Đường dẫn đến video output (ví dụ: output_no_logo.mp4)"
    )
    
    parser.add_argument(
        "--x",
        type=int,
        default=None,
        help="Vị trí X của logo (từ trái sang phải). Nếu không chỉ định, sẽ tự động ước tính"
    )
    
    parser.add_argument(
        "--y",
        type=int,
        default=None,
        help="Vị trí Y của logo (từ trên xuống dưới). Nếu không chỉ định, sẽ tự động ước tính"
    )
    
    parser.add_argument(
        "--w",
        type=int,
        default=None,
        help="Chiều rộng của logo. Nếu không chỉ định, sẽ tự động ước tính"
    )
    
    parser.add_argument(
        "--h",
        type=int,
        default=None,
        help="Chiều cao của logo. Nếu không chỉ định, sẽ tự động ước tính"
    )
    
    parser.add_argument(
        "--method",
        type=str,
        default='delogo',
        choices=['delogo', 'removelogo'],
        help="Phương pháp xóa logo: 'delogo' (mặc định) hoặc 'removelogo'"
    )
    
    parser.add_argument(
        "--quality",
        type=str,
        default='high',
        choices=['high', 'medium', 'lossless'],
        help="Chất lượng output: 'high' (mặc định, CRF 18), 'medium' (CRF 23), 'lossless' (CRF 0, file rất lớn)"
    )
    
    args = parser.parse_args()
    
    try:
        check_dependencies()
        remove_logo(
            args.input,
            args.output,
            args.x,
            args.y,
            args.w,
            args.h,
            args.method,
            args.quality
        )
        
    except FileNotFoundError as e:
        print(f"❌ Lỗi: {e}")
        return 1
    except RuntimeError as e:
        print(f"❌ Lỗi: {e}")
        return 1
    except ValueError as e:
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




