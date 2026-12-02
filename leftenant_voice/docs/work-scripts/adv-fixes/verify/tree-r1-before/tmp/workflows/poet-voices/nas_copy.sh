#!/bin/bash
# Archive the drama-3-int4 snapshot on the NAS: plain cp -L per file, verified by cp into sha256sum. Resumable: a file with a recorded match is skipped.
SNAP=$(ls -d $HOME/.cache/huggingface/hub/models--fishaudio--drama-3-int4/snapshots/*)
DEST=/mnt/nas-shared/models/fishaudio--drama-3-int4
OUT=/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/poet-voices/nas-files.tsv
touch $OUT; mkdir -p $DEST
cd $SNAP
find -L . -type f | sed 's|^\./||' | sort | while read -r f; do
  grep -q -P "^\Q$f\E\t.*\tmatch$" $OUT && continue
  size=$(stat -L -c %s "$f"); want=$(sha256sum "$f" | cut -d' ' -f1); res=mismatch
  for i in 1 2 3 4 5; do
    mkdir -p "$DEST/$(dirname "$f")"
    cp -L "$f" "$DEST/$f" && got=$(cp "$DEST/$f" /dev/stdout | sha256sum | cut -d' ' -f1)
    [ "$got" = "$want" ] && res=match && break
    echo "$(date +%T) retry $i $f"; sleep 10
  done
  printf '%s\t%s\t%s\n' "$f" "$size" "$res" >> $OUT
  echo "$(date +%T) $res $f $size"
done
echo "DONE $(date +%T)"
