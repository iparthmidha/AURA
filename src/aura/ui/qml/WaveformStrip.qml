import QtQuick
import QtQuick.Layouts

Rectangle {
    id: strip

    property string auraState: "INACTIVE"
    property bool isSpeechDetected: false
    property bool isAuraActive: false

    CyberTheme { id: theme }

    height: 38
    radius: theme.radiusSm
    color: theme.colorGlassSurfaceTrans
    border.color: theme.hudBorder
    border.width: 1

    property real wavePhase: 0.0
    property real shimmerPos: 0.0

    Timer {
        interval: 30
        running: true
        repeat: true
        onTriggered: {
            var speed = strip.isSpeechDetected ? 0.20 : (strip.isAuraActive ? 0.09 : 0.03);
            strip.wavePhase += speed;
            strip.shimmerPos = (strip.shimmerPos + 0.008) % 1.0;
        }
    }

    // Top Shimmering Neon Line
    Rectangle {
        anchors.top: parent.top
        anchors.left: parent.left
        anchors.right: parent.right
        height: 1
        color: "transparent"

        Rectangle {
            x: parent.width * strip.shimmerPos - 120
            width: 160
            height: 1
            gradient: Gradient {
                orientation: Gradient.Horizontal
                GradientStop { position: 0.0; color: "transparent" }
                GradientStop { position: 0.5; color: theme.primaryCyan }
                GradientStop { position: 1.0; color: "transparent" }
            }
        }
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: 16
        anchors.rightMargin: 16
        spacing: 16

        // Hardware / WASAPI Status Pill
        RowLayout {
            spacing: 6

            Rectangle {
                width: 6
                height: 6
                radius: 3
                color: strip.isAuraActive ? theme.primaryCyan : theme.colorInkDim
            }

            Text {
                text: strip.isAuraActive ? "MIC STREAM: WASAPI ACTIVE" : "MIC ENGINE: ZERO CAPTURE"
                font.family: theme.fontMono
                font.pixelSize: 10
                font.weight: Font.DemiBold
                font.letterSpacing: 0.8
                color: strip.isAuraActive ? theme.primaryCyan : theme.colorInkDim
            }
        }

        // Animated Audio Waveform Bars (24 bands)
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 18

            Row {
                anchors.centerIn: parent
                spacing: 3

                Repeater {
                    model: 24

                    Rectangle {
                        id: bar
                        width: 3
                        radius: 1.5

                        property real baseH: {
                            if (strip.isSpeechDetected) {
                                return 4 + 12 * Math.abs(Math.sin(strip.wavePhase * 1.5 + index * 0.45));
                            } else if (strip.auraState === "SPEAKING") {
                                return 3 + 10 * Math.abs(Math.sin(strip.wavePhase * 1.2 + index * 0.35));
                            } else if (strip.isAuraActive) {
                                return 3 + 4 * Math.abs(Math.sin(strip.wavePhase * 0.8 + index * 0.25));
                            } else {
                                return 2 + 1.2 * Math.abs(Math.sin(strip.wavePhase * 0.5 + index * 0.15));
                            }
                        }

                        height: baseH
                        anchors.verticalCenter: parent.verticalCenter

                        color: {
                            if (strip.auraState === "ERROR") return theme.colorRed;
                            if (strip.auraState === "SPEAKING") return theme.tertiaryPink;
                            if (strip.isSpeechDetected) return theme.primaryCyan;
                            if (strip.isAuraActive) return theme.secondaryPurple;
                            return theme.colorBorderSubtle;
                        }

                        opacity: strip.isAuraActive ? 0.85 : 0.35
                    }
                }
            }
        }

        // Privacy & Telemetry Status
        RowLayout {
            spacing: 12

            Text {
                text: "LOCK GUARD: OK"
                font.family: theme.fontMono
                font.pixelSize: 9
                font.letterSpacing: 0.5
                color: theme.colorInkDim
            }

            Rectangle {
                width: 1
                height: 10
                color: theme.hudBorder
            }

            Text {
                text: "INSTANCE: GUARDED"
                font.family: theme.fontMono
                font.pixelSize: 9
                font.letterSpacing: 0.5
                color: theme.colorInkDim
            }

            Rectangle {
                width: 1
                height: 10
                color: theme.hudBorder
            }

            Text {
                text: strip.isAuraActive ? strip.auraState : "AWAITING INPUT"
                font.family: theme.fontMono
                font.pixelSize: 9
                font.weight: Font.Bold
                font.letterSpacing: 0.8
                color: strip.isAuraActive ? theme.primaryCyan : theme.colorInkDim
            }
        }
    }
}
