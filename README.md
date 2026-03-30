# PDF 页面截取工具

一个用 Swift 编写的 macOS 原生小工具：选择 PDF，输入要截取的页面范围，自动生成新的 PDF 文件。

## 功能

- 支持单页输入：`3`
- 支持连续页输入：`5-10`
- 支持多个页面组合：`1,3,5-10`
- 输出文件自动命名，默认保存在原 PDF 同目录
- 若文件重名，会自动追加编号，避免覆盖
- 导出成功后自动在 Finder 中定位新文件

## 运行方式

首次编译并启动：

```bash
CLANG_MODULE_CACHE_PATH=.build/clang-module-cache \
SWIFT_MODULECACHE_PATH=.build/swift-module-cache \
swift run
```

如果只想编译：

```bash
CLANG_MODULE_CACHE_PATH=.build/clang-module-cache \
SWIFT_MODULECACHE_PATH=.build/swift-module-cache \
swift build
```

## 打包 DMG

仓库里已经带了打包脚本：

```bash
./scripts/build_dmg.sh
```

如果当前环境里 `hdiutil` 的 `srcfolder` 受沙箱限制，也可以直接使用已经验证通过的流程：

```bash
xcrun swiftc -parse-as-library -sdk /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk \
  -target arm64-apple-macos13.0 -module-cache-path build3/cache \
  -emit-executable Sources/main.swift -o build3/PDFCutSwift
```

然后把 `build3/PDFCutSwift` 放进 `.app` 的 `Contents/MacOS/`，再执行：

```bash
hdiutil create -volname PDFCutSwift -srcfolder dist/PDFCutSwift.app -ov -format UDZO dist/PDFCutSwift.dmg
```

## 技术栈

- `SwiftUI`：界面
- `PDFKit`：PDF 读取、页码提取和导出
- `AppKit`：文件选择框与 Finder 定位

## 项目文件

- `Package.swift`：Swift Package 配置
- `Sources/main.swift`：主界面与 PDF 截取逻辑
