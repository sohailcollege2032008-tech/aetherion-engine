#!/usr/bin/env bash
cd /home/ubuntu/.t3/scratch/2026-12-16-goal-3d-s-tier-5-b8da3eac
OUT=review/audio-round3/probes/blind
for a in awakening orbit rift eternity; do
  /home/ubuntu/workspace/sohail-hub/bin/transcribe review/audio-round3/renders/voicedry_${a}.wav -o $OUT/voicedry_${a}.transcript.md --context "Short standalone audio clip, no other context." > $OUT/voicedry_${a}.log 2>&1
  echo "$a exit=$?" >> $OUT/run.log
done
# one wet stem and one full mix (Act III Orbit) for comparison of audibility
/home/ubuntu/workspace/sohail-hub/bin/transcribe review/audio-round3/renders/voicewet_orbit.wav -o $OUT/voicewet_orbit.transcript.md --context "Short standalone audio clip, no other context." > $OUT/voicewet_orbit.log 2>&1
echo "voicewet_orbit exit=$?" >> $OUT/run.log
/home/ubuntu/workspace/sohail-hub/bin/transcribe review/audio-round3/renders/mix_orbit_14.wav -o $OUT/mix_orbit_14.transcript.md --context "Short standalone audio clip, no other context." > $OUT/mix_orbit_14.log 2>&1
echo "mix_orbit_14 exit=$?" >> $OUT/run.log
echo ALLDONE >> $OUT/run.log
