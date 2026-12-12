#!/bin/sh
log="$(dirname "$0")/pauses.log"
echo + >> "$log"
sleep 0.3
echo - >> "$log"
