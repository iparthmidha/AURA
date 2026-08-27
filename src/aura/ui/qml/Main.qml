import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    title: "AURA"
    visible: true
    width: 1080
    height: 700
    minimumWidth: 800
    minimumHeight: 560
    color: theme.deepVoid

    CyberTheme { id: theme }

    // Safe fallback controller properties if running isolated
    readonly property bool isAuraActive: typeof controller !== "undefined" ? controller.isActive : false
    readonly property bool isSpeechDetected: typeof controller !== "undefined" ? controller.speechDetected : false
    readonly property string auraState: typeof controller !== "undefined" ? controller.currentState : "INACTIVE"
    readonly property string auraMessage: typeof controller !== "undefined" ? controller.statusMessage : "Microphone and system actions isolated"
    readonly property string latestTranscript: typeof controller !== "undefined" ? controller.latestTranscript : ""
    readonly property string latestResponse: typeof controller !== "undefined" ? controller.latestResponse : ""

    // Real Engine & Model Metadata from Controller
    readonly property string activeModel: typeof controller !== "undefined" && typeof controller.activeModelName !== "undefined" ? controller.activeModelName : "Gemini Live (gemini-3.1-flash)"
    readonly property string activeVoice: typeof controller !== "undefined" && typeof controller.activeVoiceName !== "undefined" ? controller.activeVoiceName : "Aoede"
    readonly property string audioEngine: typeof controller !== "undefined" && typeof controller.audioEngineInfo !== "undefined" ? controller.audioEngineInfo : "Silero VAD + WASAPI (16kHz)"

    // Confirmation Safety Properties
    readonly property bool isConfirmationPending: typeof controller !== "undefined" ? controller.confirmationPending : false
    readonly property string pendingSummary: typeof controller !== "undefined" ? controller.pendingActionSummary : ""
    readonly property string pendingToolName: typeof controller !== "undefined" ? controller.pendingToolName : ""
    readonly property string pendingDetails: typeof controller !== "undefined" ? controller.pendingActionDetails : ""

    // Stage 7 Reminder Properties
    readonly property bool hasActiveReminder: typeof controller !== "undefined" ? controller.hasActiveReminder : false
    readonly property string activeReminderTitle: typeof controller !== "undefined" ? controller.activeReminderTitle : ""
    readonly property string activeReminderType: typeof controller !== "undefined" ? controller.activeReminderType : ""

    // Active View Mode: "" (DASHBOARD), "MEMORIES", "SETTINGS"
    property string activeOverlay: ""

    // Dynamic State Accent Color
    readonly property color stateAccentColor: {
        if (root.auraState === "ERROR") return theme.colorRed;
        if (root.isConfirmationPending) return theme.colorAmber;
        if (root.auraState === "EXECUTING") return theme.colorGreen;
        if (root.auraState === "PROCESSING") return theme.secondaryPurple;
        if (root.auraState === "SPEAKING") return theme.tertiaryPink;
        if (root.isSpeechDetected || root.isAuraActive) return theme.primaryCyan;
        return theme.colorInkDim;
    }

    // ==========================================
    // LAYER 0: ATMOSPHERIC SHADER BACKGROUND
    // ==========================================
    Canvas {
        id: atmosphericCanvas
        anchors.fill: parent
        renderTarget: Canvas.FramebufferObject
        renderStrategy: Canvas.Threaded

        property real shaderTime: 0.0

        Timer {
            interval: 40
            running: true
            repeat: true
            onTriggered: {
                atmosphericCanvas.shaderTime += 0.025;
                atmosphericCanvas.requestPaint();
            }
        }

        onPaint: {
            var ctx = getContext("2d");
            ctx.clearRect(0, 0, width, height);

            // Deep void background
            ctx.fillStyle = "#050505";
            ctx.fillRect(0, 0, width, height);

            var cx = width / 2;
            var cy = height / 2;

            // Rich multi-stop nebula radial gradient
            var maxR = Math.max(width, height) * 0.70;
            var grad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR);

            if (root.auraState === "PROCESSING") {
                grad.addColorStop(0.0, "rgba(80, 15, 120, 0.40)");
                grad.addColorStop(0.35, "rgba(30, 8, 55, 0.22)");
            } else if (root.auraState === "SPEAKING") {
                grad.addColorStop(0.0, "rgba(90, 20, 75, 0.38)");
                grad.addColorStop(0.35, "rgba(35, 8, 40, 0.20)");
            } else if (root.isAuraActive) {
                grad.addColorStop(0.0, "rgba(10, 60, 85, 0.38)");
                grad.addColorStop(0.35, "rgba(20, 15, 55, 0.20)");
            } else {
                grad.addColorStop(0.0, "rgba(15, 20, 35, 0.28)");
                grad.addColorStop(0.35, "rgba(8, 12, 22, 0.14)");
            }
            grad.addColorStop(1.0, "rgba(5, 5, 5, 0.0)");

            ctx.fillStyle = grad;
            ctx.fillRect(0, 0, width, height);

            // Subtle hairline technical grid
            ctx.lineWidth = 0.5;
            ctx.strokeStyle = "#151B28";
            ctx.globalAlpha = 0.30;

            var step = 50;
            for (var x = 0; x < width; x += step) {
                ctx.beginPath();
                ctx.moveTo(x, 0);
                ctx.lineTo(x, height);
                ctx.stroke();
            }
            for (var y = 0; y < height; y += step) {
                ctx.beginPath();
                ctx.moveTo(0, y);
                ctx.lineTo(width, y);
                ctx.stroke();
            }
            ctx.globalAlpha = 1.0;
        }
    }

    // ==========================================
    // LAYER 1 & 2: 3D NEURAL PARTICLE ORB (CENTERPIECE)
    // ==========================================
    NeuralVisualizer {
        id: neuralOrb
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height) * 0.85
        height: width
        auraState: root.auraState
        isSpeechDetected: root.isSpeechDetected
        isAuraActive: root.isAuraActive
        visible: root.activeOverlay === ""

        onCoreClicked: {
            if (typeof controller !== "undefined") {
                controller.toggleActive();
            }
        }
    }

    // ==========================================
    // LAYER 3: HUD LAYOUT OVERLAY
    // ==========================================
    ColumnLayout {
        anchors.fill: parent
        spacing: 0

        // ----------------------------------------------------
        // 1. FIXED TOP CINEMATIC HEADER BAR
        // ----------------------------------------------------
        Rectangle {
            Layout.fillWidth: true
            Layout.preferredHeight: 52
            color: "#80050505"
            border.color: theme.hudBorder
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 24
                anchors.rightMargin: 24
                spacing: 20

                // Left: Real AURA Brand & Status Pip
                RowLayout {
                    spacing: 10

                    Rectangle {
                        width: 8
                        height: 8
                        radius: 4
                        color: root.stateAccentColor

                        Behavior on color { ColorAnimation { duration: 250 } }

                        Rectangle {
                            anchors.centerIn: parent
                            width: parent.width + 8
                            height: width
                            radius: width / 2
                            color: "transparent"
                            border.color: root.stateAccentColor
                            border.width: 1
                            opacity: root.isAuraActive ? 0.7 : 0.0
                        }
                    }

                    Text {
                        text: "AURA"
                        font.family: theme.fontSans
                        font.pixelSize: 14
                        font.weight: Font.Black
                        font.letterSpacing: 3.0
                        color: theme.pureWhite
                    }

                    Text {
                        text: "// " + root.auraState
                        font.family: theme.fontMono
                        font.pixelSize: 11
                        font.weight: Font.Bold
                        font.letterSpacing: 1.5
                        color: root.stateAccentColor
                    }
                }

                // Center Navigation Tabs (Real System Views)
                RowLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 24

                    // Dashboard Tab
                    Text {
                        text: "DASHBOARD"
                        font.family: theme.fontMono
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.letterSpacing: 1.2
                        color: root.activeOverlay === "" ? theme.primaryCyan : theme.onSurfaceVariant
                        opacity: root.activeOverlay === "" ? 1.0 : 0.65

                        Rectangle {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: -4
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: parent.implicitWidth
                            height: 1.5
                            color: theme.primaryCyan
                            visible: root.activeOverlay === ""
                        }

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: root.activeOverlay = ""
                        }
                    }

                    // Memories Vault Tab
                    Text {
                        text: "MEMORIES"
                        font.family: theme.fontMono
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.letterSpacing: 1.2
                        color: root.activeOverlay === "MEMORIES" ? theme.secondaryPurple : theme.onSurfaceVariant
                        opacity: root.activeOverlay === "MEMORIES" ? 1.0 : 0.65

                        Rectangle {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: -4
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: parent.implicitWidth
                            height: 1.5
                            color: theme.secondaryPurple
                            visible: root.activeOverlay === "MEMORIES"
                        }

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                root.activeOverlay = (root.activeOverlay === "MEMORIES") ? "" : "MEMORIES";
                                if (root.activeOverlay === "MEMORIES") refreshMemories();
                            }
                        }
                    }

                    // Settings Tab
                    Text {
                        text: "SETTINGS"
                        font.family: theme.fontMono
                        font.pixelSize: 10
                        font.weight: Font.Bold
                        font.letterSpacing: 1.2
                        color: root.activeOverlay === "SETTINGS" ? theme.tertiaryPink : theme.onSurfaceVariant
                        opacity: root.activeOverlay === "SETTINGS" ? 1.0 : 0.65

                        Rectangle {
                            anchors.bottom: parent.bottom
                            anchors.bottomMargin: -4
                            anchors.horizontalCenter: parent.horizontalCenter
                            width: parent.implicitWidth
                            height: 1.5
                            color: theme.tertiaryPink
                            visible: root.activeOverlay === "SETTINGS"
                        }

                        MouseArea {
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                root.activeOverlay = (root.activeOverlay === "SETTINGS") ? "" : "SETTINGS";
                            }
                        }
                    }
                }

                Item { Layout.fillWidth: true }

                // Right: Real State Readout & Prominent Emergency STOP Button
                RowLayout {
                    spacing: 14

                    // Real System Status
                    ColumnLayout {
                        spacing: 1
                        Text {
                            text: "STATE"
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            color: theme.onSurfaceVariant
                            Layout.alignment: Qt.AlignRight
                        }
                        Text {
                            text: root.isAuraActive ? root.auraState : "INACTIVE"
                            font.family: theme.fontMono
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: root.stateAccentColor
                            Layout.alignment: Qt.AlignRight
                        }
                    }

                    // Highly Visible Emergency STOP Button (Instant abort)
                    Rectangle {
                        id: emergencyStopBtn
                        visible: root.isAuraActive
                        width: 120
                        height: 30
                        radius: theme.radiusSm
                        color: stopArea.containsMouse ? "#5A0F1E" : "#360A13"
                        border.color: stopArea.containsMouse ? "#FF4D6D" : "#EF4444"
                        border.width: 1.5

                        Behavior on color { ColorAnimation { duration: 120 } }

                        RowLayout {
                            anchors.centerIn: parent
                            spacing: 6

                            Text {
                                text: "◼"
                                font.pixelSize: 10
                                color: "#FF4D6D"
                            }

                            Text {
                                text: "EMERGENCY STOP"
                                font.family: theme.fontMono
                                font.pixelSize: 9
                                font.weight: Font.Bold
                                font.letterSpacing: 0.8
                                color: "#FFB4AB"
                            }
                        }

                        MouseArea {
                            id: stopArea
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                if (typeof controller !== "undefined") {
                                    controller.emergencyStop();
                                }
                            }
                        }
                    }
                }
            }
        }

        // ----------------------------------------------------
        // ACTIVE REMINDER BANNER (SCHEDULED ALERT)
        // ----------------------------------------------------
        Rectangle {
            Layout.fillWidth: true
            implicitHeight: 38
            visible: root.hasActiveReminder
            color: "#2B1A04"
            border.color: theme.colorAmber
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 20
                anchors.rightMargin: 20
                spacing: 12

                Text { text: "⏰"; font.pixelSize: 13 }
                Text {
                    text: "SCHEDULED ALERT:"
                    font.family: theme.fontMono
                    font.pixelSize: 10
                    font.weight: Font.Bold
                    color: theme.colorAmber
                }
                Text {
                    Layout.fillWidth: true
                    text: (root.activeReminderType ? "[" + root.activeReminderType + "] " : "") + root.activeReminderTitle
                    font.family: theme.fontSans
                    font.pixelSize: 12
                    font.weight: Font.Medium
                    color: theme.colorInk
                    elide: Text.ElideRight
                }
                Rectangle {
                    width: 70
                    height: 22
                    radius: theme.radiusSm
                    color: dismissReminderArea.containsMouse ? "#5A380A" : "#3D2406"
                    border.color: theme.colorAmber
                    border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "DISMISS"
                        font.family: theme.fontMono
                        font.pixelSize: 9
                        font.weight: Font.Bold
                        color: theme.colorAmber
                    }
                    MouseArea {
                        id: dismissReminderArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            if (typeof controller !== "undefined") {
                                controller.dismissActiveReminder();
                            }
                        }
                    }
                }
            }
        }

        // ----------------------------------------------------
        // 2. MAIN VIEWPORT & FLOATING HUD MODULES
        // ----------------------------------------------------
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            // ================================================
            // VIEW A: DASHBOARD VIEW
            // ================================================
            Item {
                anchors.fill: parent
                visible: root.activeOverlay === ""

                // --------------------------------------------
                // TOP-LEFT: REAL SYSTEM & TELEMETRY MODULE
                // --------------------------------------------
                ColumnLayout {
                    anchors.top: parent.top
                    anchors.left: parent.left
                    anchors.margins: 24
                    spacing: 10

                    // Core Status Badge
                    Rectangle {
                        width: 200
                        height: 52
                        radius: theme.radiusSm
                        color: theme.colorGlassSurfaceTrans
                        border.color: theme.hudBorder
                        border.width: 1

                        RowLayout {
                            anchors.fill: parent
                            anchors.leftMargin: 12
                            anchors.rightMargin: 12
                            spacing: 10

                            Rectangle {
                                width: 28
                                height: 28
                                radius: 14
                                color: root.isAuraActive ? "#0A2535" : "#1A1C24"
                                border.color: root.stateAccentColor
                                border.width: 1

                                Text {
                                    anchors.centerIn: parent
                                    text: root.isAuraActive ? "⚡" : "⏻"
                                    font.pixelSize: 13
                                    color: root.stateAccentColor
                                }
                            }

                            ColumnLayout {
                                spacing: 1
                                Text {
                                    text: "SYSTEM CORE"
                                    font.family: theme.fontMono
                                    font.pixelSize: 9
                                    color: theme.onSurfaceVariant
                                }
                                Text {
                                    text: root.isAuraActive ? ("ACTIVE // " + root.auraState) : "INACTIVE (ISOLATED)"
                                    font.family: theme.fontMono
                                    font.pixelSize: 11
                                    font.weight: Font.Bold
                                    font.letterSpacing: 0.8
                                    color: root.stateAccentColor
                                }
                            }
                        }
                    }

                    // Real Telemetry Invariants Status
                    ColumnLayout {
                        Layout.topMargin: 4
                        spacing: 3
                        opacity: 0.75
                        Text {
                            text: "MIC: " + (root.isAuraActive ? "WASAPI 16kHz STREAM" : "ZERO CAPTURE (CLOSED)")
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            color: root.isAuraActive ? theme.primaryCyan : theme.colorInkDim
                        }
                        Text {
                            text: "LOCK SAFETY: ENFORCED"
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            color: theme.primaryCyan
                        }
                        Text {
                            text: "SINGLE-INSTANCE: GUARDED"
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            color: theme.primaryCyan
                        }
                    }
                }

                // --------------------------------------------
                // TOP-RIGHT: REAL ENGINE & MODEL METADATA MODULE
                // --------------------------------------------
                ColumnLayout {
                    anchors.top: parent.top
                    anchors.right: parent.right
                    anchors.margins: 24
                    spacing: 10

                    // Clear Primary Activation / Toggle Button
                    ColumnLayout {
                        Layout.alignment: Qt.AlignRight
                        spacing: 3

                        Text {
                            text: "PRIMARY CONTROL"
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            color: theme.onSurfaceVariant
                            Layout.alignment: Qt.AlignRight
                        }

                        Rectangle {
                            id: mainActivationBtn
                            width: 160
                            height: 40
                            radius: 20
                            color: micArea.containsMouse ? (root.isAuraActive ? "#4D0F1C" : "#0E3854") : (root.isAuraActive ? "#300A14" : theme.colorGlassSurfaceTrans)
                            border.color: root.isAuraActive ? theme.colorRed : theme.primaryCyan
                            border.width: 1.5

                            Behavior on color { ColorAnimation { duration: 150 } }

                            RowLayout {
                                anchors.centerIn: parent
                                spacing: 8

                                Text {
                                    text: root.isAuraActive ? "DEACTIVATE" : "ACTIVATE AURA"
                                    font.family: theme.fontMono
                                    font.pixelSize: 10
                                    font.weight: Font.Bold
                                    font.letterSpacing: 1.0
                                    color: root.isAuraActive ? theme.colorRed : theme.primaryCyan
                                }

                                Rectangle {
                                    width: 22
                                    height: 22
                                    radius: 11
                                    color: root.isAuraActive ? theme.colorRed : theme.primaryCyan

                                    Text {
                                        anchors.centerIn: parent
                                        text: root.isAuraActive ? "◼" : "⚡"
                                        font.pixelSize: 10
                                        color: "#050505"
                                    }
                                }
                            }

                            MouseArea {
                                id: micArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    if (typeof controller !== "undefined") {
                                        controller.toggleActive();
                                    }
                                }
                            }
                        }
                    }

                    // Real Model & Engine Readout Box
                    Rectangle {
                        Layout.alignment: Qt.AlignRight
                        Layout.topMargin: 4
                        width: 210
                        height: 48
                        color: "#40050505"
                        border.color: theme.hudBorder
                        border.width: 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 8
                            anchors.rightMargin: 12
                            spacing: 1

                            Text {
                                text: "ACTIVE CONVERSATIONAL MODEL"
                                font.family: theme.fontMono
                                font.pixelSize: 8
                                font.letterSpacing: 1.0
                                color: theme.primaryFixedDim
                                Layout.alignment: Qt.AlignRight
                            }
                            Text {
                                text: root.activeModel
                                font.family: theme.fontMono
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                color: theme.onSurface
                                Layout.alignment: Qt.AlignRight
                                elide: Text.ElideRight
                            }
                            Text {
                                text: "VOICE PERSONA: " + root.activeVoice
                                font.family: theme.fontMono
                                font.pixelSize: 8
                                color: theme.onSurfaceVariant
                                Layout.alignment: Qt.AlignRight
                            }
                        }

                        Rectangle {
                            anchors.right: parent.right
                            anchors.top: parent.top
                            anchors.bottom: parent.bottom
                            width: 2
                            color: theme.primaryCyan
                        }
                    }
                }

                // --------------------------------------------
                // BOTTOM CENTER: CINEMATIC TRANSCRIPT & RESPONSE HUD BOX
                // --------------------------------------------
                Item {
                    anchors.bottom: parent.bottom
                    anchors.horizontalCenter: parent.horizontalCenter
                    anchors.bottomMargin: 16
                    width: Math.min(parent.width - 48, 860)
                    height: transcriptBox.implicitHeight

                    // Real Action Vector / Current Action Indicator
                    RowLayout {
                        anchors.bottom: parent.top
                        anchors.right: parent.right
                        anchors.bottomMargin: 8
                        spacing: 8
                        opacity: 0.90

                        Row {
                            spacing: 2
                            Repeater {
                                model: 4
                                Rectangle {
                                    width: 2
                                    height: 4 + index * 2
                                    color: theme.primaryCyan
                                    opacity: root.isAuraActive ? 0.9 : 0.3
                                }
                            }
                        }

                        Text {
                            text: "CURRENT ACTION: " + (root.auraMessage.length > 0 ? root.auraMessage : "STANDBY")
                            font.family: theme.fontMono
                            font.pixelSize: 9
                            font.letterSpacing: 1.0
                            color: root.stateAccentColor
                        }
                    }

                    // Main HUD Card
                    Rectangle {
                        id: transcriptBox
                        width: parent.width
                        implicitHeight: contentCol.implicitHeight + 36
                        radius: theme.radiusSm
                        color: "#D90E0E0E"
                        border.color: theme.hudBorder
                        border.width: 1

                        // Corner Tech Bracket Accents
                        Item {
                            anchors.fill: parent
                            z: 2

                            // Top-Left
                            Rectangle { anchors.left: parent.left; anchors.top: parent.top; width: 10; height: 1; color: theme.primaryCyan; opacity: 0.7 }
                            Rectangle { anchors.left: parent.left; anchors.top: parent.top; width: 1; height: 10; color: theme.primaryCyan; opacity: 0.7 }

                            // Top-Right
                            Rectangle { anchors.right: parent.right; anchors.top: parent.top; width: 10; height: 1; color: theme.primaryCyan; opacity: 0.7 }
                            Rectangle { anchors.right: parent.right; anchors.top: parent.top; width: 1; height: 10; color: theme.primaryCyan; opacity: 0.7 }

                            // Bottom-Left
                            Rectangle { anchors.left: parent.left; anchors.bottom: parent.bottom; width: 10; height: 1; color: theme.primaryCyan; opacity: 0.5 }
                            Rectangle { anchors.left: parent.left; anchors.bottom: parent.bottom; width: 1; height: 10; color: theme.primaryCyan; opacity: 0.5 }

                            // Bottom-Right
                            Rectangle { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 10; height: 1; color: theme.primaryCyan; opacity: 0.5 }
                            Rectangle { anchors.right: parent.right; anchors.bottom: parent.bottom; width: 1; height: 10; color: theme.primaryCyan; opacity: 0.5 }
                        }

                        ColumnLayout {
                            id: contentCol
                            anchors.fill: parent
                            anchors.margins: 18
                            spacing: 12

                            // Section 1: User Transcript
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 4

                                RowLayout {
                                    spacing: 6
                                    Text { text: "👤"; font.pixelSize: 11; opacity: 0.7 }
                                    Text {
                                        text: "USER TRANSCRIPT"
                                        font.family: theme.fontMono
                                        font.pixelSize: 9
                                        font.letterSpacing: 1.5
                                        color: theme.onSurfaceVariant
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    text: root.latestTranscript.length > 0 ? ("\"" + root.latestTranscript + "\"") : (root.isAuraActive ? "\"Listening for your voice...\"" : "\"Voice input is currently inactive.\"")
                                    font.family: theme.fontDisplay
                                    font.pixelSize: 15
                                    font.weight: Font.Light
                                    font.italic: root.latestTranscript.length === 0
                                    color: root.latestTranscript.length > 0 ? theme.colorInk : theme.colorInkDim
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 3
                                    elide: Text.ElideRight
                                }
                            }

                            // Glowing Gradient Divider
                            Rectangle {
                                Layout.fillWidth: true
                                height: 1
                                gradient: Gradient {
                                    orientation: Gradient.Horizontal
                                    GradientStop { position: 0.0; color: "transparent" }
                                    GradientStop { position: 0.5; color: theme.cyanGlow }
                                    GradientStop { position: 1.0; color: "transparent" }
                                }
                            }

                            // Section 2: Aura Output Synthesis
                            ColumnLayout {
                                Layout.fillWidth: true
                                spacing: 6

                                RowLayout {
                                    spacing: 6
                                    Rectangle {
                                        width: 12
                                        height: 12
                                        radius: 6
                                        color: "#153040"
                                        border.color: theme.primaryCyan
                                        border.width: 1

                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 4
                                            height: 4
                                            radius: 2
                                            color: theme.primaryCyan
                                        }
                                    }
                                    Text {
                                        text: "AURA OUTPUT"
                                        font.family: theme.fontMono
                                        font.pixelSize: 9
                                        font.letterSpacing: 1.5
                                        color: theme.primaryCyan
                                    }
                                }

                                Text {
                                    Layout.fillWidth: true
                                    text: root.latestResponse.length > 0 ? root.latestResponse : (root.isAuraActive ? "Ready to assist." : "AURA standby.")
                                    font.family: theme.fontDisplay
                                    font.pixelSize: 18
                                    font.weight: Font.Normal
                                    color: theme.pureWhite
                                    wrapMode: Text.WordWrap
                                    maximumLineCount: 4
                                    elide: Text.ElideRight
                                }

                                // Typing / Processing Indicator Dots
                                Row {
                                    spacing: 4
                                    visible: root.auraState === "PROCESSING" || root.auraState === "SPEAKING"
                                    Layout.topMargin: 2

                                    Repeater {
                                        model: 3
                                        Rectangle {
                                            width: 4
                                            height: 4
                                            radius: 2
                                            color: theme.primaryCyan
                                            opacity: 0.85

                                            SequentialAnimation on opacity {
                                                loops: Animation.Infinite
                                                PauseAnimation { duration: index * 180 }
                                                NumberAnimation { from: 0.2; to: 1.0; duration: 300 }
                                                NumberAnimation { from: 1.0; to: 0.2; duration: 300 }
                                                PauseAnimation { duration: (2 - index) * 180 }
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // ================================================
            // VIEW B: MEMORIES MANAGEMENT (VAULT)
            // ================================================
            GlassCard {
                anchors.fill: parent
                anchors.margins: 24
                visible: root.activeOverlay === "MEMORIES"
                headerTitle: "SEMANTIC MEMORY VAULT"
                headerBadge: "VAULT"
                headerBadgeColor: theme.secondaryPurple
                activeBorderColor: theme.secondaryPurple

                ListModel {
                    id: memoryListModel
                }

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "STORED USER FACTS & PREFERENCES"
                            font.family: theme.fontMono
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: theme.colorInkMuted
                        }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            width: 26
                            height: 26
                            radius: 13
                            color: closeMemArea.containsMouse ? theme.colorGlassSurfaceActive : theme.colorGlassSurfaceTrans
                            border.color: theme.hudBorder
                            border.width: 1

                            Text { anchors.centerIn: parent; text: "✕"; font.pixelSize: 11; color: theme.colorInkMuted }
                            MouseArea {
                                id: closeMemArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.activeOverlay = ""
                            }
                        }
                    }

                    ListView {
                        id: memoryListView
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        clip: true
                        model: memoryListModel
                        spacing: 8

                        delegate: Rectangle {
                            width: memoryListView.width
                            implicitHeight: memItemCol.implicitHeight + 16
                            radius: theme.radiusSm
                            color: theme.colorGlassSurfaceTrans
                            border.color: theme.hudBorder
                            border.width: 1

                            RowLayout {
                                id: memItemCol
                                anchors.fill: parent
                                anchors.margins: 12
                                spacing: 10

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 4

                                    RowLayout {
                                        spacing: 8
                                        Rectangle {
                                            height: 18
                                            width: catItemTxt.implicitWidth + 10
                                            radius: 4
                                            color: "#2A1840"
                                            border.color: theme.secondaryPurple
                                            border.width: 1

                                            Text {
                                                id: catItemTxt
                                                anchors.centerIn: parent
                                                text: model.category
                                                font.family: theme.fontMono
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                color: theme.secondaryPurple
                                            }
                                        }

                                        Text {
                                            text: model.topic
                                            font.family: theme.fontSans
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            color: theme.colorInk
                                        }
                                    }

                                    Text {
                                        Layout.fillWidth: true
                                        text: model.value
                                        font.family: theme.fontSans
                                        font.pixelSize: 12
                                        color: theme.colorInkMuted
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                Rectangle {
                                    width: 28
                                    height: 28
                                    radius: 6
                                    color: delMemArea.containsMouse ? "#3A101A" : "transparent"
                                    border.color: delMemArea.containsMouse ? theme.colorRed : theme.hudBorder
                                    border.width: 1

                                    Text { anchors.centerIn: parent; text: "🗑"; font.pixelSize: 11 }
                                    MouseArea {
                                        id: delMemArea
                                        anchors.fill: parent
                                        hoverEnabled: true
                                        cursorShape: Qt.PointingHandCursor
                                        onClicked: {
                                            if (typeof controller !== "undefined") {
                                                controller.deleteMemory(model.id);
                                                refreshMemories();
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        visible: memoryListModel.count === 0
                        text: "No saved memories found in database."
                        font.family: theme.fontMono
                        font.pixelSize: 11
                        color: theme.colorInkDim
                    }
                }
            }

            // ================================================
            // VIEW C: SETTINGS CONFIGURATION
            // ================================================
            GlassCard {
                anchors.fill: parent
                anchors.margins: 24
                visible: root.activeOverlay === "SETTINGS"
                headerTitle: "SYSTEM CONFIGURATION"
                headerBadge: "SETTINGS"
                headerBadgeColor: theme.tertiaryPink
                activeBorderColor: theme.tertiaryPink

                ColumnLayout {
                    anchors.fill: parent
                    spacing: 16

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "AURA PREFERENCES & PERSISTENCE"
                            font.family: theme.fontMono
                            font.pixelSize: 11
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: theme.colorInkMuted
                        }
                        Item { Layout.fillWidth: true }
                        Rectangle {
                            width: 26
                            height: 26
                            radius: 13
                            color: closeSetArea.containsMouse ? theme.colorGlassSurfaceActive : theme.colorGlassSurfaceTrans
                            border.color: theme.hudBorder
                            border.width: 1

                            Text { anchors.centerIn: parent; text: "✕"; font.pixelSize: 11; color: theme.colorInkMuted }
                            MouseArea {
                                id: closeSetArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.activeOverlay = ""
                            }
                        }
                    }

                    Rectangle {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        radius: theme.radiusSm
                        color: theme.colorGlassSurfaceTrans
                        border.color: theme.hudBorder
                        border.width: 1

                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 20
                            spacing: 16

                            // Toggle 1: Long-Term Memory
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: "Long-Term Memory Vault"
                                        font.family: theme.fontSans
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        color: theme.colorInk
                                    }
                                    Text {
                                        text: "Save and recall semantic user facts & preferences across sessions"
                                        font.family: theme.fontSans
                                        font.pixelSize: 11
                                        color: theme.colorInkMuted
                                    }
                                }
                                Switch {
                                    checked: typeof controller !== "undefined" ? controller.memoryEnabled : true
                                    onToggled: {
                                        if (typeof controller !== "undefined") {
                                            controller.setMemoryEnabled(checked);
                                        }
                                    }
                                }
                            }

                            Rectangle { Layout.fillWidth: true; height: 1; color: theme.hudBorder }

                            // Toggle 2: Reminder Sound
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: "Audible Reminder Chimes"
                                        font.family: theme.fontSans
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        color: theme.colorInk
                                    }
                                    Text {
                                        text: "Play synthesized alerts when scheduled reminders trigger"
                                        font.family: theme.fontSans
                                        font.pixelSize: 11
                                        color: theme.colorInkMuted
                                    }
                                }
                                Switch {
                                    checked: typeof controller !== "undefined" ? controller.reminderSoundEnabled : true
                                    onToggled: {
                                        if (typeof controller !== "undefined") {
                                            controller.setReminderSoundEnabled(checked);
                                        }
                                    }
                                }
                            }

                            Rectangle { Layout.fillWidth: true; height: 1; color: theme.hudBorder }

                            // Toggle 3: Notification Previews
                            RowLayout {
                                Layout.fillWidth: true
                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2
                                    Text {
                                        text: "Desktop Notification Previews"
                                        font.family: theme.fontSans
                                        font.pixelSize: 13
                                        font.weight: Font.DemiBold
                                        color: theme.colorInk
                                    }
                                    Text {
                                        text: "Display rich alert details on system toast notifications"
                                        font.family: theme.fontSans
                                        font.pixelSize: 11
                                        color: theme.colorInkMuted
                                    }
                                }
                                Switch {
                                    checked: typeof controller !== "undefined" ? controller.notificationPreviewEnabled : true
                                    onToggled: {
                                        if (typeof controller !== "undefined") {
                                            controller.setNotificationPreviewEnabled(checked);
                                        }
                                    }
                                }
                            }

                            Item { Layout.fillHeight: true }
                        }
                    }
                }
            }

            // ================================================
            // HIGH-PRIORITY PHYSICAL CONFIRMATION SAFETY GATE MODAL
            // ================================================
            Rectangle {
                anchors.centerIn: parent
                width: Math.min(parent.width - 64, 480)
                implicitHeight: confirmCol.implicitHeight + 28
                visible: root.isConfirmationPending
                z: 100
                radius: theme.radiusSm
                color: "#F01E1404"
                border.color: theme.colorAmber
                border.width: 1.5

                ColumnLayout {
                    id: confirmCol
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 10

                    RowLayout {
                        spacing: 8
                        Rectangle { width: 8; height: 8; radius: 4; color: theme.colorAmber }
                        Text {
                            text: "PHYSICAL AUTHORIZATION REQUIRED"
                            font.family: theme.fontMono
                            font.pixelSize: 10
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: theme.colorAmber
                        }
                    }

                    Text {
                        Layout.fillWidth: true
                        text: root.pendingSummary
                        font.family: theme.fontSans
                        font.pixelSize: 13
                        font.weight: Font.Bold
                        color: theme.colorInk
                        wrapMode: Text.WordWrap
                    }

                    Text {
                        Layout.fillWidth: true
                        visible: root.pendingDetails.length > 0 && root.pendingDetails !== "{}"
                        text: root.pendingDetails
                        font.family: theme.fontMono
                        font.pixelSize: 10
                        color: theme.colorInkMuted
                        wrapMode: Text.WordWrap
                    }

                    // Physical on-screen click buttons (ambient speech strictly ignored)
                    RowLayout {
                        Layout.fillWidth: true
                        Layout.topMargin: 4
                        spacing: 10

                        Rectangle {
                            Layout.fillWidth: true
                            height: 30
                            radius: theme.radiusSm
                            color: abortBtnArea.containsMouse ? theme.colorGlassSurfaceHover : theme.colorGlassSurface
                            border.color: theme.hudBorder
                            border.width: 1

                            Text {
                                anchors.centerIn: parent
                                text: "ABORT"
                                font.family: theme.fontMono
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                color: theme.colorInkMuted
                            }

                            MouseArea {
                                id: abortBtnArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    if (typeof controller !== "undefined") {
                                        controller.rejectConfirmation();
                                    }
                                }
                            }
                        }

                        Rectangle {
                            Layout.fillWidth: true
                            height: 30
                            radius: theme.radiusSm
                            color: authBtnArea.containsMouse ? "#E08E00" : theme.colorAmber
                            border.color: "#FFAE1A"
                            border.width: 1

                            Text {
                                anchors.centerIn: parent
                                text: "AUTHORIZE"
                                font.family: theme.fontMono
                                font.pixelSize: 10
                                font.weight: Font.Bold
                                color: "#050505"
                            }

                            MouseArea {
                                id: authBtnArea
                                anchors.fill: parent
                                hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: {
                                    if (typeof controller !== "undefined") {
                                        controller.approveConfirmation();
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }

        // ----------------------------------------------------
        // 3. BOTTOM TELEMETRY FOOTER & WAVEFORM STRIP
        // ----------------------------------------------------
        WaveformStrip {
            Layout.fillWidth: true
            auraState: root.auraState
            isSpeechDetected: root.isSpeechDetected
            isAuraActive: root.isAuraActive
        }
    }

    function refreshMemories() {
        if (typeof controller === "undefined") return;
        memoryListModel.clear();
        var jsonStr = controller.getSavedMemoriesJson();
        try {
            var arr = JSON.parse(jsonStr);
            for (var i = 0; i < arr.length; i++) {
                memoryListModel.append({
                    "id": arr[i].id,
                    "category": arr[i].category,
                    "topic": arr[i].topic,
                    "value": arr[i].value
                });
            }
        } catch (e) {
            console.error("Failed to parse memories:", e);
        }
    }
}
