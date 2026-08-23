import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    title: "AURA"
    visible: true
    width: 440
    height: 600
    minimumWidth: 380
    minimumHeight: 520
    color: root.colorCanvas

    // Design Tokens (Derived from DESIGN.md)
    readonly property color colorCanvas: "#161618"
    readonly property color colorSurface: "#1c1c1e"
    readonly property color colorSurfaceSubtle: "#242426"
    readonly property color colorBorder: "#2c2c2e"
    readonly property color colorBorderSubtle: "#3a3a3c"
    readonly property color colorInk: "#f5f5f7"
    readonly property color colorInkMuted: "#86868b"
    readonly property color colorInkDim: "#545458"
    readonly property color colorAccent: "#0066cc"
    readonly property color colorAccentActive: "#2997ff"
    readonly property color colorError: "#ff453a"
    readonly property string defaultFontFamily: "Segoe UI, Inter, -apple-system, sans-serif"

    // Safe fallback controller properties if running isolated
    readonly property bool isAuraActive: typeof controller !== "undefined" ? controller.isActive : false
    readonly property bool isSpeechDetected: typeof controller !== "undefined" ? controller.speechDetected : false
    readonly property string auraState: typeof controller !== "undefined" ? controller.currentState : "INACTIVE"
    readonly property string auraMessage: typeof controller !== "undefined" ? controller.statusMessage : "Microphone and system actions isolated"
    readonly property string latestTranscript: typeof controller !== "undefined" ? controller.latestTranscript : ""
    readonly property string latestResponse: typeof controller !== "undefined" ? controller.latestResponse : ""

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 32
        spacing: 0

        // Header / Identity
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 40

            Text {
                anchors.centerIn: parent
                text: "A U R A"
                font.family: root.defaultFontFamily
                font.pixelSize: 13
                font.weight: Font.DemiBold
                font.letterSpacing: 3.0
                color: root.colorInkMuted
            }
        }

        // Center Assistant Presence & Interactive State Control
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 20

                // Interactive Presence Mark / Toggle Control
                Rectangle {
                    id: presenceButton
                    Layout.alignment: Qt.AlignHCenter
                    width: 128
                    height: 128
                    radius: 64
                    color: root.colorSurface
                    border.color: {
                        if (root.auraState === "ERROR") return root.colorError;
                        if (root.auraState === "PROCESSING" || root.auraState === "SPEAKING") return root.colorAccentActive;
                        if (root.isSpeechDetected) return root.colorAccentActive;
                        if (root.isAuraActive) return root.colorAccent;
                        return presenceMouseArea.containsMouse ? root.colorBorderSubtle : root.colorBorder;
                    }
                    border.width: root.isAuraActive ? 2 : 1

                    Behavior on border.color {
                        ColorAnimation { duration: 200 }
                    }

                    Rectangle {
                        anchors.centerIn: parent
                        width: 72
                        height: 72
                        radius: 36
                        color: root.colorSurfaceSubtle
                        border.color: root.isAuraActive ? root.colorAccent : root.colorBorderSubtle
                        border.width: 1

                        Behavior on border.color {
                            ColorAnimation { duration: 200 }
                        }

                        Rectangle {
                            id: centralPip
                            anchors.centerIn: parent
                            width: (root.isSpeechDetected || root.auraState === "PROCESSING" || root.auraState === "SPEAKING") ? 18 : 12
                            height: (root.isSpeechDetected || root.auraState === "PROCESSING" || root.auraState === "SPEAKING") ? 18 : 12
                            radius: width / 2
                            color: {
                                if (root.auraState === "ERROR") return root.colorError;
                                if (root.auraState === "PROCESSING" || root.auraState === "SPEAKING") return root.colorAccentActive;
                                if (root.isSpeechDetected) return root.colorAccentActive;
                                if (root.isAuraActive) return root.colorAccent;
                                return root.colorInkDim;
                            }

                            Behavior on width {
                                NumberAnimation { duration: 150 }
                            }
                            Behavior on height {
                                NumberAnimation { duration: 150 }
                            }
                            Behavior on color {
                                ColorAnimation { duration: 200 }
                            }
                        }
                    }

                    MouseArea {
                        id: presenceMouseArea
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

                // State Typography
                ColumnLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 6

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: root.auraState
                        font.family: root.defaultFontFamily
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        font.letterSpacing: 1.5
                        color: {
                            if (root.auraState === "ERROR") return root.colorError;
                            if (root.auraState === "PROCESSING" || root.auraState === "SPEAKING") return root.colorAccentActive;
                            if (root.isSpeechDetected) return root.colorAccentActive;
                            if (root.isAuraActive) return root.colorInk;
                            return root.colorInkMuted;
                        }

                        Behavior on color {
                            ColorAnimation { duration: 200 }
                        }
                    }

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.maximumWidth: 320
                        wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter
                        text: root.auraMessage
                        font.family: root.defaultFontFamily
                        font.pixelSize: 13
                        font.weight: Font.Normal
                        color: root.colorInkMuted
                    }
                }

                // Ephemeral Transcript Display
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 320
                    implicitHeight: transcriptText.implicitHeight + 20
                    visible: root.latestTranscript.length > 0 && root.isAuraActive
                    radius: 10
                    color: root.colorSurface
                    border.color: root.colorBorder
                    border.width: 1

                    Text {
                        id: transcriptText
                        anchors.fill: parent
                        anchors.margins: 10
                        text: root.latestTranscript
                        font.family: root.defaultFontFamily
                        font.pixelSize: 13
                        font.weight: Font.Normal
                        color: root.colorInk
                        wrapMode: Text.WordWrap
                        horizontalAlignment: Text.AlignHCenter
                        verticalAlignment: Text.AlignVCenter
                    }
                }
            }
        }

        // Footer Metadata
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 36

            Rectangle {
                anchors.centerIn: parent
                height: 24
                width: badgeText.implicitWidth + 24
                radius: 12
                color: root.colorSurface
                border.color: root.colorBorder
                border.width: 1

                Text {
                    id: badgeText
                    anchors.centerIn: parent
                    text: root.isAuraActive ? "Microphone Active (WASAPI)" : "Microphone Closed & Isolated"
                    font.family: root.defaultFontFamily
                    font.pixelSize: 11
                    font.weight: Font.Normal
                    color: root.isAuraActive ? root.colorAccentActive : root.colorInkDim

                    Behavior on color {
                        ColorAnimation { duration: 200 }
                    }
                }
            }
        }
    }
}
