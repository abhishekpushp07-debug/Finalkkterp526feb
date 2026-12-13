#!/bin/sh
# One throwaway MongoDB for tests that must write (never the preview or live database): 127.0.0.1:27018, data in /tmp/scratch_mongo.
# sh /app/scripts/scratch_mongo.sh        start (if not running) and print its address
# sh /app/scripts/scratch_mongo.sh stop   stop it (its data is throwaway)
PORT=27018
DIR=/tmp/scratch_mongo
if [ "$1" = "stop" ]; then
  pkill -f "mongod --dbpath $DIR" && echo "stopped"
  exit 0
fi
if ! pgrep -f "mongod --dbpath $DIR" > /dev/null; then
  mkdir -p "$DIR/db"
  ulimit -n 65536 2>/dev/null
  /usr/bin/mongod --dbpath "$DIR/db" --port $PORT --bind_ip 127.0.0.1 --wiredTigerCacheSizeGB 0.25 --fork --logpath "$DIR/mongod.log" > /dev/null || { tail -5 "$DIR/mongod.log"; exit 1; }
fi
echo "mongodb://127.0.0.1:$PORT"
