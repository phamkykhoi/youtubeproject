1. `python extract_frame.py --url "https://www.youtube.com/watch?v=FXTTon6CSpg" --time 30`
2. `python extend_video.py --input video01.mp4 --minutes 40`
3. `ffmpeg -stream_loop 25 -i 17.mp3 -t 7800 -c copy output_130min.mp3`
