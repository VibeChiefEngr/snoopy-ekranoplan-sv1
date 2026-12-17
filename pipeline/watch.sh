#!/bin/bash
# watch.sh start|stop|status|once   - background poller on the box (no cron/systemd here). Restart after a box replacement.
cd "$(dirname "$0")"; PY=./.venv/bin/python; PIDF=state/watch.pid; mkdir -p state
case "$1" in
  start) if [ -f $PIDF ] && kill -0 $(cat $PIDF) 2>/dev/null; then echo "already running pid $(cat $PIDF)"; else nohup $PY watch.py --loop ${2:-300} >> state/watch.log 2>&1 & echo $! > $PIDF; echo "started pid $(cat $PIDF), log state/watch.log"; fi ;;
  stop) [ -f $PIDF ] && kill $(cat $PIDF) 2>/dev/null; rm -f $PIDF; echo stopped ;;
  status) if [ -f $PIDF ] && kill -0 $(cat $PIDF) 2>/dev/null; then echo "running pid $(cat $PIDF)"; else echo "not running"; fi; $PY watch.py --status ;;
  once) $PY watch.py --once ;;
  *) echo "usage: $0 start [sec]|stop|status|once" ;;
esac
