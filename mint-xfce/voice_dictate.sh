#!/usr/bin/env bash
set -euo pipefail

# Local offline voice dictation toggle for Linux Mint Xfce (like notype).
# Uses pw-record/arecord -> local whisper-cli/whisper -> xdotool type.
STATE_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/mint-blood-suite"
PID_FILE="${STATE_DIR}/voice.pid"
WAV_FILE="${STATE_DIR}/voice.wav"
MODEL_PATH="${WHISPER_MODEL:-${HOME}/.local/share/whisper/ggml-base.en.bin}"
mkdir -p "$STATE_DIR"

notify() {
  if command -v notify-send >/dev/null 2>&1; then
    notify-send "Blood Voice" "$1" 2>/dev/null || true
  fi
  echo "$1"
}

stop_and_transcribe() {
  local pid
  pid="$(cat "$PID_FILE")"
  rm -f "$PID_FILE"
  kill "$pid" 2>/dev/null || true
  sleep 0.25

  if [ ! -s "$WAV_FILE" ]; then
    notify "No audio recorded."
    exit 0
  fi

  local text=""
  if command -v whisper-cli >/dev/null 2>&1 && [ -f "$MODEL_PATH" ]; then
    text="$(whisper-cli -m "$MODEL_PATH" -f "$WAV_FILE" -nt 2>/dev/null | tr '\n' ' ' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//')"
  elif command -v whisper >/dev/null 2>&1; then
    local out_dir="${STATE_DIR}/out"
    mkdir -p "$out_dir"
    whisper "$WAV_FILE" --model base --output_format txt --output_dir "$out_dir" >/dev/null 2>&1 || true
    text="$(cat "${out_dir}/voice.txt" 2>/dev/null | tr '\n' ' ' | sed 's/^[[:space:]]*//;s/[[:space:]]*$//' || true)"
  else
    notify "Install whisper-cli (with \$WHISPER_MODEL) or whisper to transcribe locally."
    exit 1
  fi

  if [ -n "$text" ] && command -v xdotool >/dev/null 2>&1; then
    xdotool type --clearmodifiers --delay 5 "$text"
    notify "Typed: ${text:0:60}"
  else
    notify "No speech detected (or xdotool missing)."
  fi
}

start_recording() {
  rm -f "$WAV_FILE"
  if command -v pw-record >/dev/null 2>&1; then
    pw-record --rate 16000 --channels 1 "$WAV_FILE" </dev/null >/dev/null 2>&1 &
  elif command -v arecord >/dev/null 2>&1; then
    arecord -f S16_LE -r 16000 -c 1 -t wav "$WAV_FILE" </dev/null >/dev/null 2>&1 &
  else
    notify "Install pipewire (pw-record) or alsa-utils (arecord)."
    exit 1
  fi
  echo "$!" > "$PID_FILE"
  notify "Listening... run blood-voice toggle again to transcribe."
}

cmd="${1:-toggle}"
case "$cmd" in
  toggle)
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      stop_and_transcribe
    else
      start_recording
    fi
    ;;
  status)
    if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
      echo "recording"
    else
      echo "idle"
    fi
    ;;
  *)
    echo "Usage: $(basename "$0") [toggle|status]" >&2
    exit 1
    ;;
esac
