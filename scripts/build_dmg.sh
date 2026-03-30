#!/bin/zsh

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
BUILD_DIR="$ROOT_DIR/build-release"
APP_NAME="PDF页面截取工具"
EXECUTABLE_NAME="PDFCutSwift"
APP_DIR="$BUILD_DIR/$APP_NAME.app"
CONTENTS_DIR="$APP_DIR/Contents"
MACOS_DIR="$CONTENTS_DIR/MacOS"
RESOURCES_DIR="$CONTENTS_DIR/Resources"
DIST_DIR="$ROOT_DIR/dist"
SDK_PATH="/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk"
STAMP="$(date +%Y%m%d-%H%M%S)"
STAGE_DIR="$BUILD_DIR/dmg-stage-$STAMP"
DMG_PATH="$DIST_DIR/$APP_NAME-$STAMP.dmg"

mkdir -p "$BUILD_DIR/cache" "$MACOS_DIR" "$CONTENTS_DIR" "$RESOURCES_DIR" "$DIST_DIR"

python3 "$ROOT_DIR/scripts/generate_icon.py" >/dev/null
iconutil -c icns "$ROOT_DIR/packaging/AppIcon.iconset" -o "$RESOURCES_DIR/AppIcon.icns"

xcrun swiftc \
  -parse-as-library \
  -sdk "$SDK_PATH" \
  -target arm64-apple-macos13.0 \
  -module-cache-path "$BUILD_DIR/cache" \
  -emit-executable \
  "$ROOT_DIR/Sources/main.swift" \
  -o "$MACOS_DIR/$EXECUTABLE_NAME"

cp "$ROOT_DIR/packaging/Info.plist" "$CONTENTS_DIR/Info.plist"
chmod +x "$MACOS_DIR/$EXECUTABLE_NAME"

mkdir -p "$STAGE_DIR"
cp -R "$APP_DIR" "$STAGE_DIR/"
hdiutil create \
  -volname "$APP_NAME" \
  -srcfolder "$STAGE_DIR" \
  -ov \
  -format UDZO \
  "$DMG_PATH"

echo "$DMG_PATH"
