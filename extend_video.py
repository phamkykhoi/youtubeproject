#!/usr/bin/env python3
"""
Script để kéo dài video bằng cách lặp lại video gốc.
Sử dụng MoviePy để tạo video dài từ video ngắn.
"""

import argparse
import os
from moviepy.editor import VideoFileClip, concatenate_videoclips


def extend_video(input_path, target_minutes):
    """
    Kéo dài video bằng cách lặp lại video gốc đến thời lượng mục tiêu.
    
    Args:
        input_path (str): Đường dẫn đến video gốc
        target_minutes (int): Thời lượng mục tiêu tính bằng phút
    
    Returns:
        str: Đường dẫn đến file output
    """
    # Kiểm tra file tồn tại
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"Không tìm thấy file: {input_path}")
    
    print(f"Đang load video: {input_path}")
    # Load video gốc
    original_clip = VideoFileClip(input_path)
    
    # Lấy thông tin video
    original_duration = original_clip.duration
    target_duration = target_minutes * 60  # Chuyển phút sang giây
    
    print(f"Thời lượng video gốc: {original_duration:.2f} giây ({original_duration/60:.2f} phút)")
    print(f"Thời lượng mục tiêu: {target_duration:.2f} giây ({target_minutes} phút)")
    
    # Tính số lần lặp cần thiết
    num_loops = int(target_duration / original_duration) + 1
    print(f"Số lần lặp cần thiết: {num_loops}")
    
    # Tạo danh sách các clip để ghép
    print("Đang tạo các bản sao của video...")
    clips_to_concat = [original_clip] * num_loops
    
    # Ghép các clip lại với nhau
    print("Đang ghép các clip lại với nhau...")
    extended_clip = concatenate_videoclips(clips_to_concat, method="compose")
    
    # Cắt chính xác đến thời lượng mục tiêu
    print(f"Đang cắt video đến đúng {target_minutes} phút...")
    final_clip = extended_clip.subclip(0, target_duration)
    
    # Tạo tên file output
    output_path = "output.mp4"
    
    # Xuất video với các thông số yêu cầu
    print(f"Đang xuất video: {output_path}")
    print("Quá trình này có thể mất vài phút, vui lòng đợi...")
    
    final_clip.write_videofile(
        output_path,
        codec="libx264",
        fps=original_clip.fps,
        preset="medium",  # Cân bằng giữa tốc độ và chất lượng
        audio_codec="aac",
        threads=4,  # Sử dụng đa luồng để tăng tốc
        verbose=False,
        logger=None
    )
    
    # Giải phóng bộ nhớ
    print("Đang dọn dẹp bộ nhớ...")
    original_clip.close()
    extended_clip.close()
    final_clip.close()
    
    print(f"\n✓ Hoàn thành! Video đã được lưu tại: {output_path}")
    print(f"  Thời lượng video output: {target_minutes} phút")
    
    return output_path


def main():
    """Hàm main để xử lý tham số dòng lệnh."""
    parser = argparse.ArgumentParser(
        description="Kéo dài video bằng cách lặp lại video gốc",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Ví dụ sử dụng:
  python extend_video.py --input input.mp4 --minutes 30
  python extend_video.py --input input.mp4 --minutes 40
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
    
    args = parser.parse_args()
    
    try:
        extend_video(args.input, args.minutes)
    except FileNotFoundError as e:
        print(f"Lỗi: {e}")
        return 1
    except Exception as e:
        print(f"Lỗi không mong đợi: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())

