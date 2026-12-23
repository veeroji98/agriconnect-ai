#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash ecr-v217/run.sh test
for svc in api inventory orders gateway relay analytics consumer payment; do
  image="agriconnect/$svc:candidate"
  docker buildx build --pull --load --provenance=false --platform linux/amd64 --target "$svc" -t "$image" ecr-v217/context
  test "$(docker image inspect "$image" --format '{{.Config.User}} {{.Architecture}}')" = '10001:10001 amd64'
  case "$svc" in
    gateway) probe='test -s Gateway.class' ;;
    relay) probe='test -s OrderRelay.class' ;;
    api) probe='test -s classes/com/agriconnect/AgriConnect.class' ;;
    orders|inventory) probe='test -s classes/com/agriconnect/PaymentLane.class && test -s classes/com/agriconnect/CommandNode.class' ;;
    consumer) probe='python -c "import confluent_kafka,sqlite3; compile(open(\"kafka-v4/analytics.py\").read(),\"consumer\",\"exec\")"' ;;
    analytics) probe='cd ai-engine && python -c "from worker import estimate; print(estimate([]))"' ;;
    payment) probe='python -c "import sqlite3; compile(open(\"payment.py\").read(),\"payment\",\"exec\")"' ;;
  esac
  case "$svc" in
    api|inventory|orders|relay|gateway) probe="java -XX:-UsePerfData -version && $probe" ;;
  esac
  docker run --rm --network none --read-only --entrypoint sh "$image" -ec "$probe"
  echo "PASS $svc image content, architecture and non-root user"
done
