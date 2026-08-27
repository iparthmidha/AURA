import QtQuick
import QtQuick.Layouts

Rectangle {
    id: card

    property string headerTitle: ""
    property string headerBadge: ""
    property color headerBadgeColor: "#8AEBFF"
    property color glowColor: "#2022D3EE"
    property color activeBorderColor: theme.hudBorder
    property bool showBrackets: true
    property bool isHoverable: false
    property alias contentData: container.data

    default property alias content: container.data

    CyberTheme { id: theme }

    radius: theme.radiusSm
    color: isHoverable && mouseArea.containsMouse ? theme.colorGlassSurfaceHover : theme.colorGlassSurfaceTrans
    border.color: isHoverable && mouseArea.containsMouse ? Qt.lighter(activeBorderColor, 1.3) : activeBorderColor
    border.width: 1

    Behavior on color { ColorAnimation { duration: 180 } }
    Behavior on border.color { ColorAnimation { duration: 180 } }

    // Subtle inner gradient overlay for glassy look
    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: Math.max(0, card.radius - 1)
        gradient: Gradient {
            GradientStop { position: 0.0; color: "#14FFFFFF" }
            GradientStop { position: 0.08; color: "#04FFFFFF" }
            GradientStop { position: 1.0; color: "#00000000" }
        }
        color: "transparent"
        border.color: "transparent"
    }

    // Tech Corner Brackets (HUD Styling matching Stitch design)
    Item {
        anchors.fill: parent
        visible: card.showBrackets
        z: 2

        // Top-Left bracket
        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            width: 8
            height: 1
            color: card.headerBadgeColor
            opacity: 0.6
        }
        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            width: 1
            height: 8
            color: card.headerBadgeColor
            opacity: 0.6
        }

        // Top-Right bracket
        Rectangle {
            anchors.right: parent.right
            anchors.top: parent.top
            width: 8
            height: 1
            color: card.headerBadgeColor
            opacity: 0.6
        }
        Rectangle {
            anchors.right: parent.right
            anchors.top: parent.top
            width: 1
            height: 8
            color: card.headerBadgeColor
            opacity: 0.6
        }

        // Bottom-Left bracket
        Rectangle {
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            width: 8
            height: 1
            color: card.headerBadgeColor
            opacity: 0.4
        }
        Rectangle {
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            width: 1
            height: 8
            color: card.headerBadgeColor
            opacity: 0.4
        }

        // Bottom-Right bracket
        Rectangle {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            width: 8
            height: 1
            color: card.headerBadgeColor
            opacity: 0.4
        }
        Rectangle {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            width: 1
            height: 8
            color: card.headerBadgeColor
            opacity: 0.4
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 8

        // Optional Header Bar
        RowLayout {
            Layout.fillWidth: true
            visible: card.headerTitle.length > 0 || card.headerBadge.length > 0
            spacing: 8

            Rectangle {
                width: 6
                height: 6
                radius: 3
                color: card.headerBadgeColor
                visible: card.headerBadge.length > 0
            }

            Text {
                text: card.headerBadge
                visible: card.headerBadge.length > 0
                font.family: theme.fontMono
                font.pixelSize: 10
                font.weight: Font.Bold
                font.letterSpacing: 1.2
                color: card.headerBadgeColor
            }

            Text {
                Layout.fillWidth: true
                text: card.headerTitle
                visible: card.headerTitle.length > 0
                font.family: theme.fontSans
                font.pixelSize: 12
                font.weight: Font.DemiBold
                font.letterSpacing: 0.8
                color: theme.colorInk
                elide: Text.ElideRight
            }
        }

        // Child Content Host
        Item {
            id: container
            Layout.fillWidth: true
            Layout.fillHeight: true
        }
    }

    MouseArea {
        id: mouseArea
        anchors.fill: parent
        enabled: card.isHoverable
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
    }
}
