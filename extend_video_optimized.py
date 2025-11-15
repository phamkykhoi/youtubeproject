#!/usr/bin/env python3
"""
Script tối ưu để kéo dài video bằng cách lặp lại video gốc.
Được tối ưu cho Mac M1 với hardware acceleration và FFmpeg trực tiếp.
"""

import argparse
import os
import subprocess
import tempfile
import shutil
from pathlib import Path


def get_video_info(input_path):
    """Lấy thông tin video bằng ffprobe."""
    cmd = [
        'ffprobe', '-v', 'error',
        '-select_streams', 'v:0',
        '-show_entries', 'stream=width,height,r_frame_rate,duration',
        '-of', 'default=noprint_wrappers=1:nokey=1',
        input_path
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        lines = result.stdout.strip().split('\n')
        width = int(lines[0])
        height = int(lines[1])
        fps_str = lines[2]
        duration = float(lines[3])
        
        # Parse FPS (có thể là "30/1" hoặc "29.97")
        if '/' in fps_str:
            num, den = map(int, fps_str.split('/'))
            fps = num / den
        else:
            fps = float(fps_str)
        
        return {
            'width': width,
            'height': height,
            'fps': fps,
            'duration': duration
        }
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"Không thể đọc thông tin video: {e}")
    except Exception as e:
        raise RuntimeError(f"Lỗi khi xử lý thông tin video: {e}")


def create_concat_file(input_path, num_loops, temp_dir):
    """Tạo file concat list cho FFmpeg."""
    concat_file = os.path.join(temp_dir, 'concat_list.txt')
    abs_input_path = os.path.abspath(input_path)
    
    with open(concat_file, 'w') as f:
        for _ in range(num_loops):
            f.write(f"file '{abs_input_path}'\n")
    
    return concat_file


def extend_video(input_path, target_minutes, target_resolution=None):
    """
    Kéo dài video bằng cách lặp lại video gốc đến thời lượng mục tiêu.
    Sử dụng FFmpeg với hardware acceleration cho Mac M1.
    
    Args:
        input_path (str): Đường dẫn đến video gốc
        target_minutes (int): Thời lượng mục tiêu tính bằng phút
        target_resolution (str, optional): Độ phân giải mục tiêu (ví dụ: '4K', '8K', '3840x2160')
    
    Returns:
        str: Đường dẫn đến file output
    """
    # Kiểm tra file tồn tại
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file: {input_path}")
    
    # Kiểm tra FFmpeg
    if not shutil.which('ffmpeg'):
        raise RuntimeError("FFmpeg chưa được cài đặt. Hãy cài đặt bằng: brew install ffmpeg")
    
    print(f"📹 Đang phân tích video: {input_path}")
    
    # Lấy thông tin video
    video_info = get_video_info(input_path)
    original_duration = video_info['duration']
    target_duration = target_minutes * 60  # Chuyển phút sang giây
    
    # Xử lý độ phân giải target
    original_width = video_info['width']
    original_height = video_info['height']
    output_width = original_width
    output_height = original_height
    
    if target_resolution:
        # Parse độ phân giải target
        target_resolution = target_resolution.upper().strip()
        
        if target_resolution == '4K' or target_resolution == '2160P':
            output_width, output_height = 3840, 2160
        elif target_resolution == '8K' or target_resolution == '4320P':
            output_width, output_height = 7680, 4320
        elif 'x' in target_resolution:
            # Format: "3840x2160"
            try:
                output_width, output_height = map(int, target_resolution.split('x'))
            except ValueError:
                raise ValueError(f"Định dạng độ phân giải không hợp lệ: {target_resolution}. Sử dụng '4K', '8K', hoặc 'WIDTHxHEIGHT'")
        else:
            raise ValueError(f"Độ phân giải không được hỗ trợ: {target_resolution}. Sử dụng '4K', '8K', hoặc 'WIDTHxHEIGHT'")
        
        if output_width < original_width or output_height < original_height:
            print(f"⚠️  Cảnh báo: Độ phân giải output ({output_width}x{output_height}) nhỏ hơn input ({original_width}x{original_height})")
    
    print(f"   Thời lượng video gốc: {original_duration:.2f} giây ({original_duration/60:.2f} phút)")
    print(f"   Độ phân giải input: {original_width}x{original_height}")
    if output_width != original_width or output_height != original_height:
        print(f"   Độ phân giải output: {output_width}x{output_height} (Upscale)")
    print(f"   FPS: {video_info['fps']:.2f}")
    print(f"   Thời lượng mục tiêu: {target_duration:.2f} giây ({target_minutes} phút)")
    
    # Tính số lần lặp cần thiết
    num_loops = int(target_duration / original_duration) + 1
    print(f"   Số lần lặp cần thiết: {num_loops}")
    
    # Tạo thư mục tạm
    temp_dir = tempfile.mkdtemp(prefix='extend_video_')
    
    try:
        # Tạo file concat list
        print("\n🔄 Đang tạo danh sách video để ghép...")
        concat_file = create_concat_file(input_path, num_loops, temp_dir)
        
        # Tạo file output tạm
        temp_output = os.path.join(temp_dir, 'temp_output.mp4')
        
        # Ghép video bằng FFmpeg concat demuxer (rất nhanh, không re-encode)
        print("⚡ Đang ghép video (sử dụng concat demuxer - không re-encode)...")
        cmd_concat = [
            'ffmpeg', '-f', 'concat', '-safe', '0',
            '-i', concat_file,
            '-c', 'copy',  # Copy stream, không re-encode
            '-y',  # Overwrite output file
            temp_output
        ]
        
        subprocess.run(cmd_concat, check=True, capture_output=True)
        
        # Cắt video đến đúng thời lượng mục tiêu
        print(f"✂️  Đang cắt video đến đúng {target_minutes} phút...")
        output_path = "output_m1.mp4"
        
        # Kiểm tra xem có hỗ trợ VideoToolbox không (Mac M1)
        check_vt = subprocess.run(
            ['ffmpeg', '-hide_banner', '-encoders'],
            capture_output=True,
            text=True
        )
        has_videotoolbox = 'h264_videotoolbox' in check_vt.stdout
        
        # Tính bitrate dựa trên độ phân giải output để đảm bảo chất lượng
        # Xác định bitrate phù hợp với độ phân giải output
        if output_width >= 7680 or output_height >= 4320:  # 8K
            bitrate = '50M'
            resolution_note = "8K"
        elif output_width >= 3840 or output_height >= 2160:  # 4K
            bitrate = '25M'
            resolution_note = "4K"
        elif output_width >= 2560 or output_height >= 1440:  # 1440p
            bitrate = '15M'
            resolution_note = "1440p"
        elif output_width >= 1920 or output_height >= 1080:  # 1080p
            bitrate = '10M'
            resolution_note = "1080p"
        else:
            bitrate = '5M'
            resolution_note = f"{output_width}x{output_height}"
        
        print(f"   Độ phân giải output: {output_width}x{output_height} ({resolution_note})")
        print(f"   Bitrate video: {bitrate}")
        
        # Tạo filter để upscale nếu cần
        scale_filter = ""
        if output_width != original_width or output_height != original_height:
            # Sử dụng lanczos filter cho chất lượng tốt nhất khi upscale
            scale_filter = f"scale={output_width}:{output_height}:flags=lanczos"
            print(f"   🔼 Upscaling từ {original_width}x{original_height} lên {output_width}x{output_height}")
        
        if has_videotoolbox:
            print("🚀 Sử dụng hardware acceleration (VideoToolbox) cho Mac M1...")
            # Sử dụng VideoToolbox cho Mac M1 - nhanh hơn nhiều
            cmd_cut = [
                'ffmpeg', '-i', temp_output,
                '-t', str(target_duration),
            ]
            
            # Thêm scale filter nếu cần upscale
            if scale_filter:
                cmd_cut.extend(['-vf', scale_filter])
            else:
                cmd_cut.extend(['-s', f'{output_width}x{output_height}'])
            
            cmd_cut.extend([
                '-c:v', 'h264_videotoolbox',  # Hardware acceleration cho Mac M1
                '-b:v', bitrate,  # Bitrate tự động theo độ phân giải
                '-allow_sw', '1',  # Cho phép fallback sang software nếu cần
                '-c:a', 'aac',
                '-b:a', '192k',
                '-movflags', '+faststart',  # Tối ưu cho streaming
                '-y',
                output_path
            ])
        else:
            print("⚠️  VideoToolbox không khả dụng, sử dụng software encoding...")
            # Fallback sang software encoding với tối ưu cho Mac M1
            cmd_cut = [
                'ffmpeg', '-i', temp_output,
                '-t', str(target_duration),
            ]
            
            # Thêm scale filter nếu cần upscale
            if scale_filter:
                cmd_cut.extend(['-vf', scale_filter])
            else:
                cmd_cut.extend(['-s', f'{output_width}x{output_height}'])
            
            cmd_cut.extend([
                '-c:v', 'libx264',
                '-preset', 'fast',  # Nhanh hơn 'medium'
                '-b:v', bitrate,  # Bitrate tự động theo độ phân giải
                '-pix_fmt', 'yuv420p',
                '-c:a', 'aac',
                '-b:a', '192k',
                '-movflags', '+faststart',
                '-threads', '0',  # Tự động sử dụng tất cả cores
                '-y',
                output_path
            ])
        
        print(f"\n💾 Đang xuất video: {output_path}")
        print("   Quá trình này có thể mất vài phút, vui lòng đợi...")
        
        # Chạy encoding
        result = subprocess.run(
            cmd_cut,
            capture_output=True,
            text=True
        )
        
        if result.returncode != 0:
            error_output = result.stderr
            # Hiển thị lỗi có ích
            if 'videotoolbox' in error_output.lower() and 'not found' in error_output.lower():
                print("\n⚠️  VideoToolbox không khả dụng, đang thử lại với software encoding...")
                # Thử lại với software encoding
                cmd_cut_sw = [
                    'ffmpeg', '-i', temp_output,
                    '-t', str(target_duration),
                ]
                
                # Thêm scale filter nếu cần upscale
                if scale_filter:
                    cmd_cut_sw.extend(['-vf', scale_filter])
                else:
                    cmd_cut_sw.extend(['-s', f'{output_width}x{output_height}'])
                
                cmd_cut_sw.extend([
                    '-c:v', 'libx264',
                    '-preset', 'fast',
                    '-b:v', bitrate,  # Sử dụng bitrate đã tính toán
                    '-pix_fmt', 'yuv420p',
                    '-c:a', 'aac',
                    '-b:a', '192k',
                    '-movflags', '+faststart',
                    '-threads', '0',
                    '-y',
                    output_path
                ])
                result = subprocess.run(cmd_cut_sw, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise RuntimeError(f"Lỗi khi encode video:\n{result.stderr}")
        
        print(f"\n\n✓ Hoàn thành! Video đã được lưu tại: {output_path}")
        print(f"  Thời lượng video output: {target_minutes} phút")
        print(f"  Độ phân giải: {output_width}x{output_height} ({resolution_note})")
        if output_width != original_width or output_height != original_height:
            print(f"  🔼 Đã upscale từ {original_width}x{original_height} lên {output_width}x{output_height}")
        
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
        description="Kéo dài video bằng cách lặp lại video gốc (Tối ưu cho Mac M1)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  python extend_video_optimized.py --input input.mp4 --minutes 30
  python extend_video_optimized.py --input input.mp4 --minutes 40
  python extend_video_optimized.py --input input.mp4 --minutes 30 --upscale 4K
  python extend_video_optimized.py --input input.mp4 --minutes 30 --upscale 8K
  python extend_video_optimized.py --input input.mp4 --minutes 30 --upscale 3840x2160

Tối ưu hóa:
  - Sử dụng FFmpeg trực tiếp (nhanh hơn MoviePy)
  - Hardware acceleration với VideoToolbox cho Mac M1
  - Concat demuxer để ghép video không cần re-encode
  - Tối ưu memory và CPU usage
  - Hỗ trợ upscale lên 4K/8K với Lanczos filter
        """
    )
    
    parser.add_argument(
        "--input",
        type=str,
        required=True,
        help="Đường dẫn đến video gốc (ví dụ: input.mp4)"
    )
    
    parser.add_argument(
        "--minutes",
        type=int,
        required=True,
        help="Thời lượng mục tiêu tính bằng phút (ví dụ: 30 hoặc 40)"
    )
    
    parser.add_argument(
        "--upscale",
        type=str,
        default=None,
        help="Upscale video lên độ phân giải cao hơn. Các giá trị: '4K' (3840x2160), '8K' (7680x4320), hoặc 'WIDTHxHEIGHT' (ví dụ: '3840x2160')"
    )
    
    args = parser.parse_args()
    
    try:
        extend_video(args.input, args.minutes, args.upscale)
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

