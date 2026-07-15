import AppKit
import WebKit

private struct ServerInfo: Decodable {
    let url: String
}

final class AppDelegate: NSObject, NSApplicationDelegate, WKNavigationDelegate {
    private var window: NSWindow!
    private var webView: WKWebView!
    private var serverProcess: Process?
    private var outputPipe: Pipe?
    private var currentURL: URL?
    private var workspacePath = ""

    func applicationDidFinishLaunching(_ notification: Notification) {
        configureApplication()
        configureMenu()
        configureWindow()

        let saved = UserDefaults.standard.string(forKey: "workspacePath")
        let packaged = Bundle.main.object(forInfoDictionaryKey: "DefaultWorkspace") as? String
        let initial = [saved, packaged].compactMap { $0 }.first { !$0.isEmpty }
        if let initial, FileManager.default.fileExists(atPath: initial) {
            startServer(workspace: initial)
        } else {
            showWorkspacePicker(required: true)
        }
    }

    func applicationWillTerminate(_ notification: Notification) {
        stopServer()
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
        true
    }

    private func configureApplication() {
        if let icon = NSImage(systemSymbolName: "books.vertical.fill", accessibilityDescription: "Codex 小说工作台") {
            let config = NSImage.SymbolConfiguration(paletteColors: [
                NSColor(calibratedRed: 0.30, green: 0.56, blue: 0.66, alpha: 1),
                NSColor(calibratedRed: 0.57, green: 0.76, blue: 0.70, alpha: 1),
            ])
            NSApplication.shared.applicationIconImage = icon.withSymbolConfiguration(config)
        }
    }

    private func configureMenu() {
        let mainMenu = NSMenu()

        let appItem = NSMenuItem()
        let appMenu = NSMenu()
        appMenu.addItem(withTitle: "关于 Codex 小说工作台", action: #selector(NSApplication.orderFrontStandardAboutPanel(_:)), keyEquivalent: "")
        appMenu.addItem(.separator())
        appMenu.addItem(withTitle: "退出", action: #selector(NSApplication.terminate(_:)), keyEquivalent: "q")
        appItem.submenu = appMenu
        mainMenu.addItem(appItem)

        let fileItem = NSMenuItem()
        let fileMenu = NSMenu(title: "文件")
        fileMenu.addItem(withTitle: "选择小说工作区…", action: #selector(chooseWorkspace), keyEquivalent: "o")
        fileMenu.addItem(withTitle: "在 Finder 中显示工作区", action: #selector(revealWorkspace), keyEquivalent: "")
        fileMenu.addItem(.separator())
        fileMenu.addItem(withTitle: "在浏览器中打开", action: #selector(openInBrowser), keyEquivalent: "b")
        fileItem.submenu = fileMenu
        mainMenu.addItem(fileItem)

        let viewItem = NSMenuItem()
        let viewMenu = NSMenu(title: "显示")
        viewMenu.addItem(withTitle: "刷新工作台", action: #selector(reloadWorkspace), keyEquivalent: "r")
        viewItem.submenu = viewMenu
        mainMenu.addItem(viewItem)

        NSApplication.shared.mainMenu = mainMenu
    }

    private func configureWindow() {
        let configuration = WKWebViewConfiguration()
        configuration.websiteDataStore = .default()
        webView = WKWebView(frame: .zero, configuration: configuration)
        webView.navigationDelegate = self
        webView.setValue(false, forKey: "drawsBackground")

        window = NSWindow(
            contentRect: NSRect(x: 0, y: 0, width: 1280, height: 820),
            styleMask: [.titled, .closable, .miniaturizable, .resizable, .fullSizeContentView],
            backing: .buffered,
            defer: false
        )
        window.title = "Codex 小说工作台"
        window.titlebarAppearsTransparent = true
        window.titleVisibility = .hidden
        window.minSize = NSSize(width: 900, height: 640)
        window.contentView = webView
        window.center()
        window.makeKeyAndOrderFront(nil)
        showLoading("正在启动本地创作引擎…")
    }

    private func pythonExecutable() -> String? {
        var candidates: [String] = []
        if let packaged = Bundle.main.object(forInfoDictionaryKey: "PythonExecutable") as? String {
            candidates.append(packaged)
        }
        candidates.append(contentsOf: [
            "/opt/homebrew/bin/python3",
            "/usr/local/bin/python3",
            "/Library/Frameworks/Python.framework/Versions/3.12/bin/python3",
            "/usr/bin/python3",
        ])
        return candidates.first { FileManager.default.isExecutableFile(atPath: $0) }
    }

    private func startServer(workspace: String) {
        stopServer()
        workspacePath = workspace
        UserDefaults.standard.set(workspace, forKey: "workspacePath")
        showLoading("正在连接：\(workspace)")

        guard let python = pythonExecutable() else {
            showFailure("未找到 Python 3。请安装 Python 3 后重新打开应用。")
            return
        }
        guard let script = Bundle.main.resourceURL?.appendingPathComponent("novel-workflow/scripts/novel_project.py"),
              FileManager.default.fileExists(atPath: script.path) else {
            showFailure("应用资源不完整：缺少小说工程引擎。")
            return
        }

        let process = Process()
        let pipe = Pipe()
        process.executableURL = URL(fileURLWithPath: python)
        process.arguments = [script.path, "serve", workspace, "--port", "0"]
        process.currentDirectoryURL = URL(fileURLWithPath: workspace, isDirectory: true)
        process.standardOutput = pipe
        process.standardError = FileHandle.nullDevice
        serverProcess = process
        outputPipe = pipe

        do {
            try process.run()
        } catch {
            showFailure("无法启动本地服务：\(error.localizedDescription)")
            return
        }

        DispatchQueue.global(qos: .userInitiated).async { [weak self, weak process] in
            let data = pipe.fileHandleForReading.availableData
            guard !data.isEmpty,
                  let line = String(data: data, encoding: .utf8)?.split(separator: "\n").first,
                  let lineData = String(line).data(using: .utf8),
                  let info = try? JSONDecoder().decode(ServerInfo.self, from: lineData),
                  let url = URL(string: info.url) else {
                DispatchQueue.main.async {
                    if process?.isRunning == false {
                        self?.showFailure("本地服务未能正常启动。")
                    }
                }
                return
            }
            DispatchQueue.main.async {
                self?.currentURL = url
                self?.webView.load(URLRequest(url: url))
                self?.window.title = "Codex 小说工作台 · \(URL(fileURLWithPath: workspace).lastPathComponent)"
            }
        }
    }

    private func stopServer() {
        outputPipe?.fileHandleForReading.closeFile()
        outputPipe = nil
        if let process = serverProcess, process.isRunning {
            process.terminate()
            process.waitUntilExit()
        }
        serverProcess = nil
        currentURL = nil
    }

    private func showLoading(_ message: String) {
        let safe = message
            .replacingOccurrences(of: "&", with: "&amp;")
            .replacingOccurrences(of: "<", with: "&lt;")
            .replacingOccurrences(of: ">", with: "&gt;")
        webView.loadHTMLString("""
        <!doctype html><meta charset="utf-8"><style>
        html,body{height:100%;margin:0;background:#f3f8fa;font-family:-apple-system,"PingFang SC",sans-serif;color:#20343e}
        body{display:grid;place-items:center}.box{text-align:center}.mark{width:44px;height:44px;margin:0 auto 16px;border:3px solid #cfdee5;border-top-color:#4d8fa8;border-radius:50%;animation:spin .8s linear infinite}
        p{color:#6a7d86;font-size:14px}@keyframes spin{to{transform:rotate(360deg)}}
        </style><div class="box"><div class="mark"></div><strong>Codex 小说工作台</strong><p>\(safe)</p></div>
        """, baseURL: nil)
    }

    private func showFailure(_ message: String) {
        let alert = NSAlert()
        alert.messageText = "工作台启动失败"
        alert.informativeText = message
        alert.alertStyle = .warning
        alert.addButton(withTitle: "选择工作区")
        alert.addButton(withTitle: "退出")
        if alert.runModal() == .alertFirstButtonReturn {
            showWorkspacePicker(required: true)
        } else {
            NSApplication.shared.terminate(nil)
        }
    }

    private func showWorkspacePicker(required: Bool) {
        let panel = NSOpenPanel()
        panel.title = "选择小说工作区"
        panel.message = "选择包含各本小说工程的文件夹"
        panel.canChooseDirectories = true
        panel.canChooseFiles = false
        panel.allowsMultipleSelection = false
        let result = panel.runModal()
        if result == .OK, let path = panel.url?.path {
            startServer(workspace: path)
        } else if required && workspacePath.isEmpty {
            NSApplication.shared.terminate(nil)
        }
    }

    @objc private func chooseWorkspace() {
        showWorkspacePicker(required: false)
    }

    @objc private func revealWorkspace() {
        guard !workspacePath.isEmpty else { return }
        NSWorkspace.shared.activateFileViewerSelecting([URL(fileURLWithPath: workspacePath)])
    }

    @objc private func openInBrowser() {
        guard let currentURL else { return }
        NSWorkspace.shared.open(currentURL)
    }

    @objc private func reloadWorkspace() {
        webView.evaluateJavaScript("typeof refreshWorkspace === 'function' ? refreshWorkspace(false) : null") { [weak self] _, error in
            if error != nil {
                self?.webView.reload()
            }
        }
    }
}

@main
enum CodexNovelMain {
    static func main() {
        let application = NSApplication.shared
        let delegate = AppDelegate()
        application.setActivationPolicy(.regular)
        application.delegate = delegate
        application.activate(ignoringOtherApps: true)
        application.run()
    }
}
