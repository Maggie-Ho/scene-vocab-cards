#!/usr/bin/env swift
import AppKit
import Foundation
import ImageIO
import PDFKit
import Vision

struct Line: Encodable {
    let text: String
    let confidence: Float
    let bounds: [CGFloat]
}

struct Page: Encodable {
    let page: Int
    let method: String
    let text: String?
    let lines: [Line]?
    let issue: String?
}

enum InputError: LocalizedError {
    case unreadable
    var errorDescription: String? { "无法读取输入文件或图片" }
}

func recognize(_ handler: VNImageRequestHandler) throws -> [Line] {
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.recognitionLanguages = ["en-US", "zh-Hans"]
    request.usesLanguageCorrection = false
    if #available(macOS 13.0, *) {
        request.automaticallyDetectsLanguage = true
    } else {
        request.recognitionLanguages = ["zh-Hans", "en-US"]
    }
    try handler.perform([request])
    return (request.results ?? []).compactMap { observation in
        guard let candidate = observation.topCandidates(1).first else { return nil }
        let box = observation.boundingBox
        return Line(text: candidate.string, confidence: candidate.confidence,
                    bounds: [box.minX, 1 - box.maxY, box.width, box.height])
    }
}

func scan(_ page: PDFPage) throws -> [Line] {
    let bounds = page.bounds(for: .cropBox)
    guard bounds.width > 0 && bounds.height > 0 else { throw InputError.unreadable }
    let scale = 2000 / max(bounds.width, bounds.height)
    let size = NSSize(width: bounds.width * scale, height: bounds.height * scale)
    let thumbnail = page.thumbnail(of: size, for: .cropBox)
    guard let image = thumbnail.cgImage(forProposedRect: nil, context: nil, hints: nil)
    else { throw InputError.unreadable }
    return try recognize(VNImageRequestHandler(cgImage: image))
}

func read(_ url: URL, forceOCR: Bool) throws -> [Page] {
    if url.pathExtension.lowercased() != "pdf" {
        let lines = try recognize(VNImageRequestHandler(url: url))
        return [Page(page: 1, method: "ocr", text: nil, lines: lines,
                     issue: lines.isEmpty ? "未识别到文字" : nil)]
    }

    guard let document = PDFDocument(url: url), document.pageCount > 0, !document.isLocked
    else { throw InputError.unreadable }
    return (0..<document.pageCount).map { index in
        guard let page = document.page(at: index) else {
            return Page(page: index + 1, method: "unreadable", text: nil, lines: nil, issue: "无法读取页面")
        }
        let text = (page.string ?? "").trimmingCharacters(in: .whitespacesAndNewlines)
        if !forceOCR && text.filter({ !$0.isWhitespace }).count >= 20 {
            return Page(page: index + 1, method: "text", text: text, lines: nil, issue: nil)
        }
        do {
            let lines = try scan(page)
            return Page(page: index + 1, method: "ocr", text: nil, lines: lines,
                        issue: lines.isEmpty ? "未识别到文字" : nil)
        } catch {
            return Page(page: index + 1, method: "ocr", text: nil, lines: nil,
                        issue: error.localizedDescription)
        }
    }
}

let args = Array(CommandLine.arguments.dropFirst())
let files = args.filter { $0 != "--ocr" }
guard files.count == 1, !files[0].hasPrefix("-") else {
    FileHandle.standardError.write(Data("Usage: swift read_source.swift [--ocr] <image-or-pdf>\n".utf8))
    exit(2)
}
do {
    let pages = try read(URL(fileURLWithPath: files[0]), forceOCR: args.contains("--ocr"))
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    FileHandle.standardOutput.write(try encoder.encode(pages))
    FileHandle.standardOutput.write(Data("\n".utf8))
} catch {
    FileHandle.standardError.write(Data((error.localizedDescription + "\n").utf8))
    exit(1)
}
