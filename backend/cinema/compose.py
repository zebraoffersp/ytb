"""FFmpeg steps: ambience, narration track, H.264 video, muxing and the measurements the quality gate reads."""
import json
import math
import re
import subprocess
import wave
from array import array
from pathlib import Path

from story.proof import need

SPEECH_LUFS = -16.0
SILENT, AMBIENT = "preview_silent.mp4", "preview_ambience.mp4"  # the finished video is named by the episode, see cinema.produce
VIDEO = ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "30",
         "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-color_range", "tv"]  # fmt: skip
EXACT = ["-fflags", "+bitexact", "-flags:v", "+bitexact", "-flags:a", "+bitexact", "-map_metadata", "-1", "-movflags", "+faststart"]
# Generated from noise: surf that swells about every nine seconds, and a softer wind. No recording is used.
AMBIENCE = (
    "anoisesrc=color=brown:seed=2026:sample_rate=48000:duration={0},highpass=f=60,lowpass=f=900,volume='0.55+0.40*sin(2*PI*t/9)*sin(2*PI*t/23+1)':eval=frame[sea];"
    "anoisesrc=color=pink:seed=83:sample_rate=48000:duration={0},highpass=f=250,lowpass=f=1400,volume='0.10+0.06*sin(2*PI*t/13+2)':eval=frame[wind];"
    "[sea][wind]amix=inputs=2:normalize=0,loudnorm=I=-32:TP=-6:LRA=7,aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d=1.5,afade=t=out:st={1}:d=2[out]"
)


def ffmpeg(*args, capture: bool = False) -> str:
    level = "info" if capture else "error"
    run = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-v", level, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    need(run.returncode == 0, f"ffmpeg failed: {run.stderr[-800:]}")
    return run.stderr


def encode(segments: Path, out: Path) -> None:
    ffmpeg("-n", "-f", "concat", "-i", segments, "-vf", "scale=out_color_matrix=bt709:out_range=tv", *VIDEO, "-an", *EXACT, out / SILENT)


def ambience(seconds: float, out: Path) -> Path:
    path = out / "ambience.wav"
    ffmpeg("-n", "-filter_complex", AMBIENCE.format(f"{seconds:.6f}", f"{seconds - 2:.6f}"), "-map", "[out]", "-c:a", "pcm_s16le", "-fflags", "+bitexact", path)
    return path


def narration(cut: dict, voice: Path, out: Path) -> Path:
    """Put every recorded sentence at its place in the cut. One gain for all of it, so the voice does not swell or sink."""
    path, placed, inputs, chains = out / "narration.wav", out / "work_narration.wav", [], []
    for i, line in enumerate(cut["speech"]):
        inputs += ["-i", voice / f"{line['sentence_id']}.wav"]
        chains.append(f"[{i}]adelay={round(line['from'] * 1000)}:all=1[s{i}]")
    mix = "".join(f"[s{i}]" for i in range(len(chains))) + f"amix=inputs={len(chains)}:normalize=0,apad,atrim=duration={cut['seconds']:.6f}[out]"
    ffmpeg("-n", *inputs, "-filter_complex", ";".join([*chains, mix]), "-map", "[out]", "-c:a", "pcm_f32le", "-fflags", "+bitexact", placed)
    gain = SPEECH_LUFS - loudness(placed)["integrated_lufs"]
    ffmpeg("-n", "-i", placed, "-af", f"volume={gain:.3f}dB,alimiter=limit=0.75:level=0:latency=1", "-ar", "48000", "-c:a", "pcm_s16le", "-fflags", "+bitexact", path)
    placed.unlink()
    return path


def samples(path: Path) -> int:
    with wave.open(str(path), "rb") as file:
        return file.getnframes()


def duck(bed: Path, speech: Path, out: Path) -> Path:
    """Ambience that steps back while the narrator speaks; exactly as long as the bed.

    The compressor stops at the end of whichever input FFmpeg finishes first, which differed from run to run by up to 0.6 s.
    Both inputs are therefore continued with silence, and the result is cut at the last sample of the bed.
    """
    path, length = out / "ambience_ducked.wav", samples(bed)
    chain = f"[0]apad[b];[1]aformat=channel_layouts=stereo,apad[k];[b][k]sidechaincompress=threshold=0.015:ratio=4:attack=60:release=500,atrim=end_sample={length}[out]"
    ffmpeg("-n", "-i", bed, "-i", speech, "-filter_complex", chain, "-map", "[out]", "-c:a", "pcm_s16le", "-fflags", "+bitexact", path)
    need(samples(path) == length, f"the lowered ambience has {samples(path)} samples, the bed {length}")
    return path


def levels(path: Path) -> list[float]:
    """RMS level in dBFS of every hundredth of a second, as mono."""
    run = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True)
    samples = array("h", run.stdout)
    return [10 * math.log10(max(1e-9, sum(x * x for x in samples[i : i + 160]) / 160 / 32768**2)) for i in range(0, len(samples) - 159, 160)]


def mux(video: Path, sounds: list[Path], target: Path) -> None:
    inputs = [x for s in sounds for x in ("-i", s)]
    names = "".join(f"[{i + 1}:a]" for i in range(len(sounds)))
    mix = f"{names}amix=inputs={len(sounds)}:normalize=0,alimiter=limit=0.84:level=0[a]"  # -1.5 dBFS
    ffmpeg("-n", "-i", video, *inputs, "-filter_complex", mix, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", *EXACT, target)


def probe(path: Path) -> dict:
    run = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                          "stream=codec_type,codec_name,profile,width,height,pix_fmt,r_frame_rate,sample_aspect_ratio,nb_read_frames,duration,sample_rate,channels:format=duration,size,bit_rate:format_tags",
                          "-of", "json", str(path)], capture_output=True, text=True, check=True)  # fmt: skip
    return json.loads(run.stdout)


def picture_faults(path: Path) -> dict:
    """Black stretches and frozen pictures in the finished file."""
    text = ffmpeg("-i", path, "-vf", "blackdetect=d=0.03:pix_th=0.06:pic_th=0.98,freezedetect=n=0.00001:d=0.5", "-an", "-f", "null", "-", capture=True)
    black = [[float(a), float(b)] for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", text)]
    return {"black": black, "frozen_starts": [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", text)]}


def similarity(path: Path, segments: Path) -> float:
    """SSIM of the finished video against the lossless frames, over all frames."""
    text = ffmpeg("-i", path, "-f", "concat", "-i", segments, "-lavfi", "[1]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[r];[0][r]ssim", "-an", "-f", "null", "-", capture=True)
    return float(re.search(r"SSIM.*All:([\d.]+)", text)[1])


def loudness(path: Path) -> dict:
    text = ffmpeg("-i", path, "-vn", "-af", "ebur128=peak=true,astats=measure_perchannel=none,silencedetect=n=-70dB:d=0.3", "-f", "null", "-", capture=True)
    return {
        "integrated_lufs": float(re.findall(r"I:\s+(-?[\d.]+) LUFS", text)[-1]),
        "true_peak_dbfs": float(re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", text)[-1]),
        "sample_peak_db": float(re.search(r"Peak level dB: (-?[\d.]+)", text)[1]),
        "silent_starts": [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", text)],
    }
