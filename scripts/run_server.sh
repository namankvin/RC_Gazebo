#!/bin/sh
set -eu
PROJECT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export GZ_SIM_RESOURCE_PATH="$PROJECT_DIR/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
export GZ_IP="${GZ_IP:-127.0.0.1}"
export GZ_PARTITION="${GZ_PARTITION:-smashkart}"
exec gz sim -v 4 -r -s "$PROJECT_DIR/worlds/track_world.sdf" "$@"
