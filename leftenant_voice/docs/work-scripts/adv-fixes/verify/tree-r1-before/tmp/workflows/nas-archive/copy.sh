#!/bin/bash
# usage: copy.sh <org--name> <snapshot dir>; copies files flat under real names, with retries
N=$1; S=$2; D=/mnt/nas-shared/models/$N
mkdir -p "$D"
cd "$S" || exit 1
fail=0
# resume: append the bytes beyond the existing partial size (rsync is not installed)
cp_resume() {
  local have=0 want; want=$(stat -L -c %s "$1")
  [ -f "$2" ] && have=$(stat -c %s "$2")
  if [ "$have" -gt "$want" ]; then trash-put "$2"; have=0; fi
  [ "$have" -eq "$want" ] || tail -c +$((have+1)) "$1" | dd of="$2" bs=64M oflag=append conv=notrunc,fsync iflag=fullblock status=none
}
# on a mismatch, truncate the NAS file just before the first differing byte so the next pass rewrites from there
verify() {
  local out; out=$(cmp "$1" "$2" 2>&1) && return 0
  echo "$out"
  local b; b=$(sed -n 's/.*differ: byte \([0-9]*\),.*/\1/p' <<<"$out")
  [ -n "$b" ] && truncate -s $(( (b-1) / 67108864 * 67108864 )) "$2"
  return 1
}
while IFS= read -r f; do
  ok=0
  for i in 1 2 3 4 5; do
    mkdir -p "$(dirname "$D/$f")" && cp_resume "$f" "$D/$f" && verify "$f" "$D/$f" && { ok=1; break; }
    echo "retry $i $f"; sleep 5
  done
  [ $ok = 1 ] || { echo "FAILED $N $f"; fail=1; }
done < <(find . -type f -o -type l | sed 's|^\./||' | sort)
echo "DONE $N fail=$fail"
