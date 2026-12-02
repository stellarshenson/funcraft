cd /home/lab/workspace/private/funcraft/mech-design
for d in in resources wip src tmp/workflows references; do
  if [ -d $d ]; then find $d -path '*/.ipynb_checkpoints' -prune -o -type f -printf '%s\n' | awk -v d=$d '{n++;b+=$1}END{printf "%s\t%d\t%d\n",d,n,b}'; else printf "%s\t0\t0\n" $d; fi
done
