#!/bin/sh
# Shrinks the PNGs, copies them to the shared folder, commits and pushes. save.sh "message"
cd "$(dirname "$0")/../.." || exit 1
python3 tools/concept/shrink.py docs/konzept-art
git pull -q --no-rebase --no-edit origin claude/project-thread-psg7dp
mkdir -p /mnt/project-files/konzept-art && for f in docs/konzept-art/*.png; do cmp -s "$f" "/mnt/project-files/konzept-art/$(basename "$f")" || cp "$f" /mnt/project-files/konzept-art/; done
git add tools/concept docs/konzept-art && git commit -qm "$1

Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_01BCEFDsxjA81vCC8vUrHjpF" && git push -q origin claude/project-thread-psg7dp && git log --oneline -1
