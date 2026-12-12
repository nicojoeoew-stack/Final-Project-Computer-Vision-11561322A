#!/bin/zsh
set -euo pipefail
cd "$(dirname "$0")"

APP="CameraRecorder.app"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/refs"
cp Info.plist "$APP/Contents/Info.plist"
cp refs/*.png "$APP/Contents/Resources/refs/"

swiftc -O -swift-version 5 CameraRecorder.swift \
  -o "$APP/Contents/MacOS/CameraRecorder" \
  -framework AppKit -framework AVFoundation -framework QuartzCore

codesign --force --deep --sign - "$APP"
echo "Built $PWD/$APP"
