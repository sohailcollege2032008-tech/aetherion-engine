# ÆTHERION — agent notes

## Scoped skills

Read the repo-scoped skill before touching the topic it covers:

| Topic | Skill | Read when |
|---|---|---|
| Procedural music, SFX, synthetic voice, mix/verification, commissioning audio from a subagent | [score-procedural-music-from-scratch](.agents/skills/score-procedural-music-from-scratch/SKILL.md) | Any task about composing or changing `js/audio.js`, judging the score, or writing another from-scratch score (موسيقى من الصفر / إزاي السب إيجنت يعمل موسيقى حلوة). |

- `AGENTS.md` (this file) and `CLAUDE.md` both index every scoped skill.
- Claude/OpenCode read `.claude/skills/score-procedural-music-from-scratch` (symlink to `.agents/skills/...`).
- Verify repo-skill wiring with: `repo-skills check . --prefix score`.

## Project in one line

Pure HTML/CSS/JS real-time 3D demo (`index.html`, `css/style.css`, `js/*.js`) — no libraries, no Three.js, no
external assets; deploy is `/var/www/aetherion` served by Caddy at https://aetherion.sohail-remote.top/.
