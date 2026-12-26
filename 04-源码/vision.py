"""Serialize access to the original CPU networks. Each clip starts a fresh tracker."""
from config import ROOT, DATA, WEIGHTS, SICK
from threading import Lock
import subprocess, time
import cv2
from services.detector import detector, imwrite_unicode
from services.two_stage import two_stage

lock = Lock()
VIDEOS = {'.mov','.avi','.mp4','.mkv','.webm'}
EXT = VIDEOS | {'.png','.jpeg','.jpg','.bmp','.webp'}

def encode(path, output, frames=None):
    subprocess.run([str(ROOT/'resources/ffmpeg.exe'),'-loglevel','error','-nostdin','-y',
        '-i',str(path),'-an',*(['-frames:v',str(frames)] if frames else []),'-vf','pad=ceil(iw/2)*2:ceil(ih/2)*2','-pix_fmt','yuv420p',
        '-c:v','libx264','-preset','veryfast','-movflags','+faststart',str(output)],
        capture_output=True,check=True,timeout=360,creationflags=subprocess.CREATE_NO_WINDOW)

# Browser playback is separate from model inputs and original-file downloads.
preview_lock=Lock()

def preview_path(src):
    return src.with_suffix('.preview.mp4')

def playback(src,frames):
    dest=preview_path(src)
    with preview_lock:
        if dest.is_file(): return dest
        if src.suffix.lower()=='.mp4':
            cap=cv2.VideoCapture(str(src))
            try:
                codec=int(cap.get(cv2.CAP_PROP_FOURCC))
                if codec in (cv2.VideoWriter_fourcc(*'avc1'),cv2.VideoWriter_fourcc(*'h264')):
                    return src
            finally: cap.release()
        temp=dest.with_suffix('.tmp.mp4')
        try:
            encode(src,temp,frames=frames)
            if not src.is_file(): raise FileNotFoundError(src)
            temp.replace(dest)
        finally:
            temp.unlink(missing_ok=True)
    return dest

def analyze(src, dest, mode='two', conf=.25, limit=300, threshold=SICK):
    video = src.suffix.lower() in VIDEOS
    start = time.perf_counter()
    with lock:
        opt = dict(conf=conf)
        if mode == 'two':
            engine = two_stage
            engine.load(str(WEIGHTS/'detector_best.pt'),str(WEIGHTS/'classifier_best.pt'))
            opt['sick_thr'] = threshold
        else:
            engine = detector
            engine.load(str(WEIGHTS/'twostage_best.pt'))
        frames = peak = 0
        if not video:
            image, objects, ms = engine.detect_image(str(src), **opt)
            imwrite_unicode(str(dest),image)
        else:
            tmp = dest.with_suffix('.raw.mp4')
            preview = dest.with_suffix('.jpg')
            cap = cv2.VideoCapture(str(src))
            ok, frame = cap.read()
            cap.release()
            if not ok:
                raise ValueError('视频无法解码')
            imwrite_unicode(str(preview),frame)
            try:
                if mode == 'two':
                    engine._det.predictor = None
                    opt['tracker'] = str(WEIGHTS/'bytetrack_chicken.yaml')
                stats, elapsed = engine.detect_video(str(src),str(tmp),frame_step=2,max_frames=limit,**opt)
                frames, peak = min(limit,stats['frames']),stats['peak_total']
                objects = stats.get('_objects',[])
                if mode == 'single':
                    # Single-stage clips have no track IDs. Keep one actual representative frame.
                    objects = stats['representative']
                encode(tmp,dest)
                ms = round(elapsed*1000)
            finally:
                tmp.unlink(missing_ok=True)
                if mode == 'two':
                    engine._det.predictor = None
    if not dest.is_file() or dest.stat().st_size < 80:
        raise ValueError('结果写入失败')
    extra = {'threshold':threshold} if mode=='two' else {}
    if video and mode=='two': extra['motion']=stats['motion']
    return dict(**extra,objects=objects,ms=ms,frames=frames,peak=peak,mode=mode,conf=conf)

