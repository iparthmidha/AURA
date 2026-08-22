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
    color: "#161618"

    // Design Tokens (Derived from DESIGN.md)
    readonly property color colorCanvas: "#161618"
    readonly property color colorSurface: "#1c1c1e"
    readonly property color colorSurfaceSubtle: "#242426"
    readonly property color colorBorder: "#2c2c2e"
    readonly property color colorBorderSubtle: "#3a3a3c"
    readonly property color colorInk: "#f5f5f7"
    readonly property color colorInkMuted: "#86868b"
    readonly property color colorInkDim: "#545458"
    readonly property string defaultFontFamily: "Segoe UI, Inter, -apple-system, sans-serif"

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

        // Center Assistant Presence & Static State
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            ColumnLayout {
                anchors.centerIn: parent
                spacing: 24

                // Restrained Presence Mark
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    width: 120
                    height: 120
                    radius: 60
                    color: root.colorSurface
                    border.color: root.colorBorder
                    border.width: 1

                    Rectangle {
                        anchors.centerIn: parent
                        width: 64
                        height: 64
                        radius: 32
                        color: root.colorSurfaceSubtle
                        border.color: root.colorBorderSubtle
                        border.width: 1

                        Rectangle {
                            anchors.centerIn: parent
                            width: 12
                            height: 12
                            radius: 6
                            color: root.colorInkDim
                        }
                    }
                }

                // State Typography
                ColumnLayout {
                    Layout.alignment: Qt.AlignHCenter
                    spacing: 8

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: "INACTIVE"
                        font.family: root.defaultFontFamily
                        font.pixelSize: 17
                        font.weight: Font.DemiBold
                        font.letterSpacing: 1.5
                        color: root.colorInk
                    }

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: "Microphone and system actions isolated"
                        font.family: root.defaultFontFamily
                        font.pixelSize: 13
                        font.weight: Font.Normal
                        color: root.colorInkMuted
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
                    text: "Windows 11 Native Assistant"
                    font.family: root.defaultFontFamily
                    font.pixelSize: 11
                    font.weight: Font.Normal
                    color: root.colorInkDim
                }
            }
        }
    }
}
