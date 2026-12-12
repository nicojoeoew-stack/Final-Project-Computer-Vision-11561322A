// CameraRecorder.swift
// Native helper that records a guided hand-gesture clip for GestureSense.
// macOS gives camera permission to signed .app bundles, not to CLI children,
// so this is kept separate from the Python application.

import AppKit
import AVFoundation
import QuartzCore

let labels = ["FIST", "POINT", "PEACE", "THREE", "FOUR", "OPEN PALM"]
let hints = ["Palm to camera, fingers folded, thumb across",
             "Index finger only, others folded",
             "Two fingers, spread them apart",
             "Three fingers, spread them apart",
             "Four fingers up, thumb tucked behind",
             "All five fingers, spread wide"]
let holdSeconds: Double = 8.0       // time to hold each gesture
let getReadySeconds: Double = 2.0   // warning before each gesture
let introSeconds: Double = 5.0      // initial countdown
let cycleSeconds = holdSeconds + getReadySeconds

final class PreviewView: NSView {
    let previewLayer = AVCaptureVideoPreviewLayer()
    let guideLayer = CAShapeLayer()

    override init(frame frameRect: NSRect) {
        super.init(frame: frameRect)
        wantsLayer = true
        layer?.backgroundColor = NSColor.black.cgColor

        previewLayer.videoGravity = .resizeAspect
        layer?.addSublayer(previewLayer)

        guideLayer.fillColor = NSColor.clear.cgColor
        guideLayer.strokeColor = NSColor(calibratedRed: 1.0, green: 0.82, blue: 0.1, alpha: 1).cgColor
        guideLayer.lineWidth = 3
        guideLayer.lineDashPattern = [12, 8]
        layer?.addSublayer(guideLayer)
    }

    required init?(coder: NSCoder) { fatalError("init(coder:) has not been implemented") }

    override func layout() {
        super.layout()
        previewLayer.frame = bounds

        // Match final.py's 4:3 centre crop and place the guide box in the
        // exact centre of the recorded frame.  The preview is mirrored, but
        // mirroring preserves the centre line.
        let videoAspect: CGFloat = 16.0 / 9.0
        var videoRect = bounds
        if bounds.width / bounds.height > videoAspect {
            let w = bounds.height * videoAspect
            videoRect = CGRect(x: (bounds.width - w) / 2, y: 0, width: w, height: bounds.height)
        } else {
            let h = bounds.width / videoAspect
            videoRect = CGRect(x: 0, y: (bounds.height - h) / 2, width: bounds.width, height: h)
        }
        let cropW = videoRect.height * 4.0 / 3.0
        let cropX = videoRect.minX + (videoRect.width - cropW) / 2.0
        let boxW = 0.54 * cropW
        let boxH = 0.58 * videoRect.height
        let x1 = cropX + (cropW - boxW) / 2.0
        let x2 = x1 + boxW
        let y1 = videoRect.minY + (videoRect.height - boxH) / 2.0
        let y2 = y1 + boxH
        let path = CGMutablePath()
        path.addRect(CGRect(x: x1, y: y1, width: x2 - x1, height: y2 - y1))
        guideLayer.path = path
        guideLayer.frame = bounds
    }
}

final class AppDelegate: NSObject, NSApplicationDelegate, AVCaptureFileOutputRecordingDelegate {
    var window: NSWindow!
    var previewView: PreviewView!
    var session = AVCaptureSession()
    var movieOutput = AVCaptureMovieFileOutput()

    var promptLabel: NSTextField!
    var subLabel: NSTextField!
    var progress: NSProgressIndicator!
    var recLabel: NSTextField!
    var hintLabel: NSTextField!
    var bottomPanel: NSView!
    var refPanel: NSView!
    var refView: NSImageView!
    var refCaption: NSTextField!

    var outputURL: URL!
    var recordingStart: Date?
    var timer: Timer?
    var lastIndex = -1
    var lastRefIndex = -1
    var completedAll = false

    func applicationDidFinishLaunching(_ notification: Notification) {
        let path = CommandLine.arguments.count > 1
            ? CommandLine.arguments[1]
            : (NSHomeDirectory() + "/Desktop/gesture_demo.mov")
        outputURL = URL(fileURLWithPath: path)
        try? FileManager.default.createDirectory(at: outputURL.deletingLastPathComponent(),
                                                 withIntermediateDirectories: true)
        buildWindow()
        updateReference(0)
        requestCamera()
    }

    func buildWindow() {
        let rect = NSRect(x: 0, y: 0, width: 1100, height: 760)
        window = NSWindow(contentRect: rect,
                          styleMask: [.titled, .closable, .miniaturizable, .resizable],
                          backing: .buffered, defer: false)
        window.title = "GestureSense Camera Recorder"
        window.center()
        window.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary]
        window.makeKeyAndOrderFront(nil)
        NSApp.activate(ignoringOtherApps: true)

        previewView = PreviewView(frame: rect)
        previewView.autoresizingMask = [.width, .height]
        window.contentView = previewView

        // Dark, readable panel across the bottom of the preview.
        bottomPanel = NSView(frame: NSRect(x: 0, y: 0, width: rect.width, height: 150))
        bottomPanel.wantsLayer = true
        bottomPanel.layer?.backgroundColor = NSColor(calibratedWhite: 0.06, alpha: 0.82).cgColor
        bottomPanel.autoresizingMask = [.width, .maxYMargin]
        previewView.addSubview(bottomPanel)

        promptLabel = makeLabel("", size: 42, weight: .bold,
                                color: NSColor(calibratedRed: 1, green: 0.82, blue: 0.1, alpha: 1))
        promptLabel.frame = NSRect(x: 20, y: 76, width: rect.width - 40, height: 58)
        promptLabel.autoresizingMask = [.width]
        bottomPanel.addSubview(promptLabel)

        subLabel = makeLabel("", size: 19, weight: .medium, color: .white)
        subLabel.frame = NSRect(x: 20, y: 48, width: rect.width - 40, height: 28)
        subLabel.autoresizingMask = [.width]
        bottomPanel.addSubview(subLabel)

        progress = NSProgressIndicator(frame: NSRect(x: 40, y: 24, width: rect.width - 80, height: 12))
        progress.isIndeterminate = false
        progress.minValue = 0
        progress.maxValue = 1
        progress.doubleValue = 0
        progress.autoresizingMask = [.width]
        bottomPanel.addSubview(progress)

        hintLabel = makeLabel("Plain ceiling/wall behind hand  •  whole hand in the yellow box  •  palm to camera",
                              size: 17, weight: .semibold, color: NSColor(calibratedRed: 1, green: 0.85, blue: 0.3, alpha: 1))
        hintLabel.frame = NSRect(x: 20, y: rect.height - 44, width: rect.width - 40, height: 28)
        hintLabel.autoresizingMask = [.width, .minYMargin]
        hintLabel.drawsBackground = true
        hintLabel.backgroundColor = NSColor(calibratedWhite: 0.05, alpha: 0.55)
        previewView.addSubview(hintLabel)

        refPanel = NSView(frame: NSRect(x: rect.width - 268, y: rect.height - 370, width: 252, height: 300))
        refPanel.wantsLayer = true
        refPanel.layer?.backgroundColor = NSColor(calibratedWhite: 0.04, alpha: 0.72).cgColor
        refPanel.layer?.cornerRadius = 14
        refPanel.autoresizingMask = [.minXMargin, .minYMargin]
        previewView.addSubview(refPanel)

        refView = NSImageView(frame: NSRect(x: 6, y: 48, width: 240, height: 240))
        refView.imageScaling = .scaleProportionallyUpOrDown
        refView.wantsLayer = true
        refView.layer?.cornerRadius = 10
        refView.layer?.masksToBounds = true
        refPanel.addSubview(refView)

        refCaption = makeLabel("MATCH THIS POSE", size: 15, weight: .bold,
                               color: NSColor(calibratedRed: 1, green: 0.85, blue: 0.3, alpha: 1))
        refCaption.frame = NSRect(x: 4, y: 8, width: 244, height: 30)
        refPanel.addSubview(refCaption)

        recLabel = makeLabel("● REC", size: 18, weight: .bold,
                             color: NSColor(calibratedRed: 0.95, green: 0.2, blue: 0.2, alpha: 1))
        recLabel.frame = NSRect(x: 18, y: rect.height - 82, width: 140, height: 26)
        recLabel.autoresizingMask = [.maxXMargin, .minYMargin]
        recLabel.drawsBackground = true
        recLabel.backgroundColor = NSColor(calibratedWhite: 0.05, alpha: 0.55)
        recLabel.isHidden = true
        previewView.addSubview(recLabel)
    }

    func makeLabel(_ text: String, size: CGFloat, weight: NSFont.Weight, color: NSColor) -> NSTextField {
        let label = NSTextField(labelWithString: text)
        label.alignment = .center
        label.font = NSFont.systemFont(ofSize: size, weight: weight)
        label.textColor = color
        label.drawsBackground = false
        label.isBezeled = false
        label.isEditable = false
        label.lineBreakMode = .byWordWrapping
        return label
    }

    func updateReference(_ index: Int) {
        let names = ["fist", "point", "peace", "three", "four", "open"]
        let name = names[max(0, min(index, names.count - 1))]
        if let path = Bundle.main.path(forResource: name, ofType: "png", inDirectory: "refs"),
           let image = NSImage(contentsOfFile: path) {
            refView.image = image
        }
    }

    func requestCamera() {
        AVCaptureDevice.requestAccess(for: .video) { granted in
            DispatchQueue.main.async {
                if !granted {
                    self.alert("Camera access was denied.\n\nOpen System Settings → Privacy & Security → Camera and enable CameraRecorder, then run this app again.")
                    return
                }
                self.startSession()
            }
        }
    }

    func startSession() {
        guard let device = AVCaptureDevice.default(for: .video) else {
            alert("No camera was found.")
            return
        }
        do {
            let input = try AVCaptureDeviceInput(device: device)
            session.beginConfiguration()
            session.sessionPreset = .hd1280x720
            if session.canAddInput(input) { session.addInput(input) }
            if session.canAddOutput(movieOutput) { session.addOutput(movieOutput) }
            session.commitConfiguration()

            previewView.previewLayer.session = session
            if let conn = previewView.previewLayer.connection {
                conn.automaticallyAdjustsVideoMirroring = false
                conn.isVideoMirrored = true
                // No rotation here: the preview already appears upright.
                // The movie output needs 180 degrees because the sensor's
                // raw buffer is stored upside down.
            }
            if let conn = movieOutput.connection(with: .video) {
                conn.automaticallyAdjustsVideoMirroring = false
                conn.isVideoMirrored = true
                if conn.isVideoRotationAngleSupported(180) {
                    conn.videoRotationAngle = 180
                }
            }

            DispatchQueue.global(qos: .userInitiated).async {
                self.session.startRunning()
                DispatchQueue.main.async { self.prepare() }
            }
        } catch {
            alert("Could not start the camera: \(error.localizedDescription)")
        }
    }

    func prepare() {
        promptLabel.stringValue = "GET READY"
        subLabel.stringValue = "Match the reference pose. NEXT = get ready, SHOW = hold for 8 seconds."
        recLabel.isHidden = true
        progress.doubleValue = 0
        updateReference(0)
        var n = Int(introSeconds)
        Timer.scheduledTimer(withTimeInterval: 1.0, repeats: true) { t in
            if n > 1 {
                n -= 1
                self.promptLabel.stringValue = "STARTING IN \(n)"
            } else {
                t.invalidate()
                self.startRecording()
            }
        }
    }

    func startRecording() {
        try? FileManager.default.removeItem(at: outputURL)
        movieOutput.startRecording(to: outputURL, recordingDelegate: self)
        recordingStart = Date()
        recLabel.isHidden = false
        NSSound(named: NSSound.Name("Tink"))?.play()
        timer = Timer.scheduledTimer(withTimeInterval: 0.08, repeats: true) { _ in self.tick() }
    }

    func tick() {
        guard let start = recordingStart else { return }
        let elapsed = Date().timeIntervalSince(start)
        let total = Double(labels.count) * cycleSeconds
        progress.doubleValue = min(1.0, elapsed / total)

        if elapsed >= total {
            completedAll = true
            promptLabel.stringValue = "FINISHED"
            subLabel.stringValue = "Thank you — saving the recording…"
            recLabel.isHidden = true
            timer?.invalidate()
            timer = nil
            movieOutput.stopRecording()
            return
        }

        let index = min(labels.count - 1, Int(elapsed / cycleSeconds))
        let inCycle = elapsed.truncatingRemainder(dividingBy: cycleSeconds)
        let gesture = labels[index]

        if index != lastRefIndex {
            lastRefIndex = index
            updateReference(index)
        }

        if inCycle < getReadySeconds {
            // Warning phase: the previous gesture can relax now.
            promptLabel.textColor = NSColor(calibratedWhite: 0.92, alpha: 1)
            promptLabel.stringValue = "NEXT: \(gesture)"
            subLabel.stringValue = String(format: "Get ready   •   %.0f", ceil(getReadySeconds - inCycle))
        } else {
            // Hold phase: this is the part that is evaluated.
            promptLabel.textColor = NSColor(calibratedRed: 1, green: 0.82, blue: 0.1, alpha: 1)
            promptLabel.stringValue = "SHOW: \(gesture)"
            let remaining = holdSeconds - (inCycle - getReadySeconds)
            subLabel.stringValue = String(format: "%@   •   %.0f seconds left",
                                          hints[index], ceil(remaining))
            if index != lastIndex {
                lastIndex = index
                NSSound(named: NSSound.Name("Tink"))?.play()
            }
        }
    }

    func fileOutput(_ output: AVCaptureFileOutput,
                    didFinishRecordingTo outputFileURL: URL,
                    from connections: [AVCaptureConnection],
                    error: Error?) {
        if let error = error {
            alert("Recording failed: \(error.localizedDescription)")
            return
        }

        var segments: [[String: Any]] = []
        if completedAll {
            segments = labels.enumerated().map { i, label in
                let start = Double(i) * cycleSeconds + getReadySeconds
                return ["label": label,
                        "start": start,
                        "end": start + holdSeconds]
            }
        }
        let data: [String: Any] = ["segments": segments, "fps": 30,
                                   "width": 1280, "height": 720,
                                   "complete": completedAll]
        let jsonURL = outputFileURL.deletingPathExtension().appendingPathExtension("json")
        if let json = try? JSONSerialization.data(withJSONObject: data, options: [.prettyPrinted]) {
            try? json.write(to: jsonURL)
        }

        promptLabel.stringValue = completedAll ? "SAVED" : "RECORDING INCOMPLETE"
        subLabel.stringValue = completedAll
            ? "You can close this window."
            : "The clip was saved, but the full sequence was not completed."
        DispatchQueue.main.asyncAfter(deadline: .now() + 3.0) {
            self.session.stopRunning()
            NSApp.terminate(nil)
        }
    }

    func alert(_ message: String) {
        let a = NSAlert()
        a.messageText = "GestureSense Recorder"
        a.informativeText = message
        a.alertStyle = .warning
        a.addButton(withTitle: "OK")
        a.runModal()
        NSApp.terminate(nil)
    }

    func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool { true }
}

let app = NSApplication.shared
app.setActivationPolicy(.regular)
let delegate = AppDelegate()
app.delegate = delegate
app.run()
