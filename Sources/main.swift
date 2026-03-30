import AppKit
import Foundation
import PDFKit
import SwiftUI
import UniformTypeIdentifiers

struct PDFExtractor {
    static func parsePageSelection(_ selection: String, pageCount: Int) throws -> [Int] {
        let trimmed = selection.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else {
            throw PDFCutError.invalidSelection("请输入要截取的页面，例如 3 或 5-10。")
        }

        let allowedCharacters = CharacterSet(charactersIn: "0123456789,- ").union(.whitespacesAndNewlines)
        if trimmed.rangeOfCharacter(from: allowedCharacters.inverted) != nil {
            throw PDFCutError.invalidSelection("页码格式无效，只支持数字、逗号和连字符。")
        }

        let compact = trimmed.replacingOccurrences(of: " ", with: "")
        let tokens = compact.split(separator: ",", omittingEmptySubsequences: false)
        if tokens.isEmpty || tokens.contains(where: { $0.isEmpty }) {
            throw PDFCutError.invalidSelection("页码格式无效，请使用类似 3、5-10 或 1,3,5-10 的写法。")
        }

        var result: [Int] = []
        var seen = Set<Int>()

        for token in tokens {
            if token.contains("-") {
                let parts = token.split(separator: "-", omittingEmptySubsequences: false)
                guard parts.count == 2, let start = Int(parts[0]), let end = Int(parts[1]) else {
                    throw PDFCutError.invalidSelection("区间 \(token) 无效，请检查输入格式。")
                }
                guard start <= end else {
                    throw PDFCutError.invalidSelection("区间 \(token) 无效，起始页不能大于结束页。")
                }
                for page in start...end where seen.insert(page).inserted {
                    result.append(page)
                }
            } else {
                guard let page = Int(token) else {
                    throw PDFCutError.invalidSelection("页码 \(token) 无效，请检查输入格式。")
                }
                if seen.insert(page).inserted {
                    result.append(page)
                }
            }
        }

        let invalidPages = result.filter { $0 < 1 || $0 > pageCount }
        if !invalidPages.isEmpty {
            let text = invalidPages.map(String.init).joined(separator: ", ")
            throw PDFCutError.invalidSelection("页码超出范围：\(text)。PDF 共 \(pageCount) 页。")
        }

        return result
    }

    static func pageLabel(from selection: String) -> String {
        selection
            .replacingOccurrences(of: " ", with: "")
            .split(separator: ",", omittingEmptySubsequences: true)
            .joined(separator: "_")
    }

    static func outputURL(for sourceURL: URL, selection: String) -> URL {
        let directory = sourceURL.deletingLastPathComponent()
        let stem = sourceURL.deletingPathExtension().lastPathComponent
        let ext = sourceURL.pathExtension.isEmpty ? "pdf" : sourceURL.pathExtension
        let label = pageLabel(from: selection)

        var candidate = directory.appendingPathComponent("\(stem)_截取_\(label).\(ext)")
        var index = 1
        while FileManager.default.fileExists(atPath: candidate.path) {
            candidate = directory.appendingPathComponent("\(stem)_截取_\(label)_\(index).\(ext)")
            index += 1
        }
        return candidate
    }

    static func extractPages(from sourceURL: URL, selection: String) throws -> URL {
        guard let document = PDFDocument(url: sourceURL) else {
            throw PDFCutError.documentOpenFailed("无法读取该 PDF 文件。")
        }

        let pages = try parsePageSelection(selection, pageCount: document.pageCount)
        let outputURL = outputURL(for: sourceURL, selection: selection)
        let outputDocument = PDFDocument()

        for (targetIndex, pageNumber) in pages.enumerated() {
            guard let page = document.page(at: pageNumber - 1) else {
                throw PDFCutError.documentWriteFailed("第 \(pageNumber) 页读取失败。")
            }
            outputDocument.insert(page, at: targetIndex)
        }

        guard outputDocument.write(to: outputURL) else {
            throw PDFCutError.documentWriteFailed("导出 PDF 失败，请检查文件权限。")
        }

        return outputURL
    }
}

enum PDFCutError: LocalizedError {
    case invalidSelection(String)
    case documentOpenFailed(String)
    case documentWriteFailed(String)

    var errorDescription: String? {
        switch self {
        case .invalidSelection(let message),
             .documentOpenFailed(let message),
             .documentWriteFailed(let message):
            return message
        }
    }
}

@MainActor
final class PDFCutViewModel: ObservableObject {
    @Published var selectedURL: URL?
    @Published var pageSelection = ""
    @Published var statusMessage = "请选择一个 PDF 文件。"
    @Published var resultMessage = "输出文件会自动保存在原 PDF 同目录。"
    @Published var showingAlert = false
    @Published var alertMessage = ""

    var fileNameText: String {
        selectedURL?.path ?? "未选择文件"
    }

    func chooseFile() {
        let panel = NSOpenPanel()
        panel.allowedContentTypes = [.pdf]
        panel.allowsMultipleSelection = false
        panel.canChooseDirectories = false
        panel.title = "选择 PDF 文件"

        guard panel.runModal() == .OK, let url = panel.url else {
            return
        }

        guard let document = PDFDocument(url: url) else {
            presentError("无法读取该 PDF 文件。")
            return
        }

        selectedURL = url
        statusMessage = "当前文件：\(url.lastPathComponent)，共 \(document.pageCount) 页。"
        resultMessage = "输出文件会自动保存在原 PDF 同目录。"
    }

    func exportPDF() {
        guard let sourceURL = selectedURL else {
            presentError("请先选择一个 PDF 文件。")
            return
        }

        do {
            let outputURL = try PDFExtractor.extractPages(from: sourceURL, selection: pageSelection)
            resultMessage = "导出完成：\(outputURL.lastPathComponent)"
            statusMessage = "导出成功，可在原文件目录中查看新 PDF。"
            NSWorkspace.shared.activateFileViewerSelecting([outputURL])
        } catch {
            presentError(error.localizedDescription)
        }
    }

    private func presentError(_ message: String) {
        alertMessage = message
        showingAlert = true
    }
}

struct ContentView: View {
    @StateObject private var viewModel = PDFCutViewModel()

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text("PDF 页面截取工具")
                .font(.system(size: 28, weight: .bold))

            VStack(alignment: .leading, spacing: 10) {
                Text("PDF 文件")
                    .font(.headline)

                HStack(spacing: 12) {
                    Text(viewModel.fileNameText)
                        .lineLimit(1)
                        .truncationMode(.middle)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.horizontal, 12)
                        .padding(.vertical, 10)
                        .background(Color(nsColor: .textBackgroundColor))
                        .clipShape(RoundedRectangle(cornerRadius: 10))

                    Button("选择文件") {
                        viewModel.chooseFile()
                    }
                }
            }

            VStack(alignment: .leading, spacing: 10) {
                Text("截取页面")
                    .font(.headline)

                TextField("例如：3 或 5-10 或 1,3,5-10", text: $viewModel.pageSelection)
                    .textFieldStyle(.roundedBorder)
                    .onSubmit {
                        viewModel.exportPDF()
                    }
            }

            VStack(alignment: .leading, spacing: 8) {
                Text(viewModel.statusMessage)
                    .foregroundStyle(.secondary)
                Text(viewModel.resultMessage)
                    .foregroundStyle(.secondary)
                Text("支持单页、连续页和组合页码；导出的页面顺序按输入顺序保留，重复页会自动去重。")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            Button("开始导出") {
                viewModel.exportPDF()
            }
            .buttonStyle(.borderedProminent)

            Spacer()
        }
        .padding(24)
        .frame(minWidth: 680, minHeight: 320)
        .alert("操作失败", isPresented: $viewModel.showingAlert) {
            Button("确定", role: .cancel) {}
        } message: {
            Text(viewModel.alertMessage)
        }
    }
}

@main
struct PDFCutSwiftApp: App {
    var body: some Scene {
        WindowGroup {
            ContentView()
        }
        .windowResizability(.contentSize)
    }
}
