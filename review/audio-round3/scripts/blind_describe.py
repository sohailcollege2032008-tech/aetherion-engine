#!/usr/bin/env python3
"""Independent blind-listening description pass using the sanctioned agylib (Gemini multi-modal listening).
The clip is converted to mp3 mono and presented with NO caption/expected words."""
import fcntl, os, shutil, subprocess, sys, tempfile, time
sys.path.insert(0, "/home/ubuntu/workspace/sohail-hub/bin")
import agylib

ROOT = "/home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac"
OUT = os.path.join(ROOT, "review/audio-round3/probes/blind_desc")
PROMPT = (
    "Open the audio file {name} with your view_file tool and LISTEN to it with your own multimodal ability. "
    "Do NOT run any command, script, or speech-to-text program. "
    "Report only what you actually hear, in at most 4 short sentences:\n"
    "(1) Is there a human-like voice speaking clearly understandable words? If yes, write the exact words you hear; "
    "if not, say 'no intelligible speech' and give any vowel/consonant-like fragments or syllables you notice, if any.\n"
    "(2) Describe the voice/synth timbre plainly (e.g., deep vocal hum, vocoder, robotic buzz, whisper, harsh static, pure noise).\n"
    "(3) Describe the other sounds/music you hear (instruments, registers, brightness, any harshness or muddiness).\n"
    "Output ONLY the report text, no preface."
)


def listen(path):
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                               capture_output=True, text=True, check=True).stdout.strip())
    work = tempfile.mkdtemp(prefix="blind-", dir="/var/tmp")
    try:
        chunk = os.path.join(work, "clip.mp3")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-t", "30", "-i", path, "-vn", "-ac", "1", "-b:a", "64k", chunk], check=True)
        prompt = PROMPT.format(name="./clip.mp3")
        for attempt in range(2):
            text, events, r = agylib.run(prompt, work, "gemini-4-hydrogen-high", by=os.environ.get("AGENT_NAME") or "opencode",
                                         source="audio-review-blind", timeout=300, failover_on_stall=True)
            if text and "CANNOT_HEAR" not in text:
                return text
            time.sleep(4)
        return "FAILED: " + ((r.stderr if r else "")[-300:])
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    lock = open("/tmp/.transcribe.lock", "w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    for rel in sys.argv[1:]:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            print("missing", rel); continue
        name = os.path.basename(rel).replace(".wav", "")
        t0 = time.time()
        text = listen(path)
        with open(os.path.join(OUT, name + ".desc.txt"), "w") as f:
            f.write(text + "\n")
        print(f"{name} ({int(time.time()-t0)}s): {text[:300]}", flush=True)
