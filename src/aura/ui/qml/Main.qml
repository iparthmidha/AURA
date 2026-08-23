import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: root
    title: "AURA"
    visible: true
    width: 460
    height: 680
    minimumWidth: 400
    minimumHeight: 600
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
    readonly property color colorWarning: "#ff9f0a"
    readonly property color colorSuccess: "#30d158"
    readonly property string defaultFontFamily: "Segoe UI, Inter, -apple-system, sans-serif"

    // Safe fallback controller properties if running isolated
    readonly property bool isAuraActive: typeof controller !== "undefined" ? controller.isActive : false
    readonly property bool isSpeechDetected: typeof controller !== "undefined" ? controller.speechDetected : false
    readonly property string auraState: typeof controller !== "undefined" ? controller.currentState : "INACTIVE"
    readonly property string auraMessage: typeof controller !== "undefined" ? controller.statusMessage : "Microphone and system actions isolated"
    readonly property string latestTranscript: typeof controller !== "undefined" ? controller.latestTranscript : ""
    readonly property string latestResponse: typeof controller !== "undefined" ? controller.latestResponse : ""

    // Stage 5 Confirmation Properties
    readonly property bool isConfirmationPending: typeof controller !== "undefined" ? controller.confirmationPending : false
    readonly property string pendingSummary: typeof controller !== "undefined" ? controller.pendingActionSummary : ""
    readonly property string pendingToolName: typeof controller !== "undefined" ? controller.pendingToolName : ""
    readonly property string pendingDetails: typeof controller !== "undefined" ? controller.pendingActionDetails : ""

    // Stage 7 Properties
    readonly property bool hasActiveReminder: typeof controller !== "undefined" ? controller.hasActiveReminder : false
    readonly property string activeReminderTitle: typeof controller !== "undefined" ? controller.activeReminderTitle : ""
    readonly property string activeReminderType: typeof controller !== "undefined" ? controller.activeReminderType : ""

    // UI View State
    property string activeOverlay: "" // "", "SETTINGS", "MEMORIES"

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 24
        spacing: 0

        // Header / Navigation & Emergency STOP
        Item {
            Layout.fillWidth: true
            Layout.preferredHeight: 40

            RowLayout {
                anchors.left: parent.left
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8

                // Settings Toggle Button
                Rectangle {
                    width: 30
                    height: 30
                    radius: 6
                    color: setBtnArea.containsMouse ? root.colorSurfaceSubtle : root.colorSurface
                    border.color: root.activeOverlay === "SETTINGS" ? root.colorAccentActive : root.colorBorder
                    border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "⚙"
                        font.pixelSize: 14
                        color: root.activeOverlay === "SETTINGS" ? root.colorAccentActive : root.colorInkMuted
                    }

                    MouseArea {
                        id: setBtnArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            root.activeOverlay = (root.activeOverlay === "SETTINGS") ? "" : "SETTINGS";
                        }
                    }
                }

                // Memories Toggle Button
                Rectangle {
                    width: 30
                    height: 30
                    radius: 6
                    color: memBtnArea.containsMouse ? root.colorSurfaceSubtle : root.colorSurface
                    border.color: root.activeOverlay === "MEMORIES" ? root.colorAccentActive : root.colorBorder
                    border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "🧠"
                        font.pixelSize: 13
                    }

                    MouseArea {
                        id: memBtnArea
                        anchors.fill: parent
                        hoverEnabled: true
                        cursorShape: Qt.PointingHandCursor
                        onClicked: {
                            root.activeOverlay = (root.activeOverlay === "MEMORIES") ? "" : "MEMORIES";
                            if (root.activeOverlay === "MEMORIES") {
                                refreshMemories();
                            }
                        }
                    }
                }
            }

            Text {
                anchors.centerIn: parent
                text: "A U R A"
                font.family: root.defaultFontFamily
                font.pixelSize: 13
                font.weight: Font.DemiBold
                font.letterSpacing: 3.0
                color: root.colorInkMuted
            }

            // Emergency STOP button visible when active
            Rectangle {
                anchors.right: parent.right
                anchors.verticalCenter: parent.verticalCenter
                visible: root.isAuraActive
                width: 64
                height: 26
                radius: 6
                color: stopMouseArea.containsMouse ? "#331616" : "#241818"
                border.color: stopMouseArea.containsMouse ? root.colorError : "#552020"
                border.width: 1

                Text {
                    anchors.centerIn: parent
                    text: "STOP"
                    font.family: root.defaultFontFamily
                    font.pixelSize: 11
                    font.weight: Font.Bold
                    font.letterSpacing: 1.0
                    color: root.colorError
                }

                MouseArea {
                    id: stopMouseArea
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

        // Active Reminder Toast Banner
        Rectangle {
            Layout.fillWidth: true
            Layout.topMargin: 8
            implicitHeight: 40
            visible: root.hasActiveReminder
            radius: 8
            color: "#2a2215"
            border.color: root.colorWarning
            border.width: 1

            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: 12
                anchors.rightMargin: 12
                spacing: 8

                Text {
                    text: "⏰"
                    font.pixelSize: 14
                }

                Text {
                    Layout.fillWidth: true
                    text: (root.activeReminderType ? root.activeReminderType + ": " : "") + root.activeReminderTitle
                    font.family: root.defaultFontFamily
                    font.pixelSize: 12
                    font.weight: Font.DemiBold
                    color: root.colorInk
                    elide: Text.ElideRight
                }

                Rectangle {
                    width: 60
                    height: 24
                    radius: 4
                    color: dismissArea.containsMouse ? "#44341c" : "#362a18"
                    border.color: root.colorWarning
                    border.width: 1

                    Text {
                        anchors.centerIn: parent
                        text: "Dismiss"
                        font.family: root.defaultFontFamily
                        font.pixelSize: 11
                        font.weight: Font.Medium
                        color: root.colorInk
                    }

                    MouseArea {
                        id: dismissArea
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

        // Center Area (Main Voice or Overlays)
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            // 1. Standard Voice Assistant Canvas
            ColumnLayout {
                anchors.centerIn: parent
                visible: root.activeOverlay === ""
                spacing: 16

                // Interactive Presence Mark / Toggle Control
                Rectangle {
                    id: presenceButton
                    Layout.alignment: Qt.AlignHCenter
                    width: 124
                    height: 124
                    radius: 62
                    color: root.colorSurface
                    border.color: {
                        if (root.auraState === "ERROR") return root.colorError;
                        if (root.isConfirmationPending) return root.colorWarning;
                        if (root.auraState === "EXECUTING") return root.colorSuccess;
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
                        width: 68
                        height: 68
                        radius: 34
                        color: root.colorSurfaceSubtle
                        border.color: {
                            if (root.isConfirmationPending) return root.colorWarning;
                            if (root.auraState === "EXECUTING") return root.colorSuccess;
                            if (root.isAuraActive) return root.colorAccent;
                            return root.colorBorderSubtle;
                        }
                        border.width: 1

                        Behavior on border.color {
                            ColorAnimation { duration: 200 }
                        }

                        Rectangle {
                            id: centralPip
                            anchors.centerIn: parent
                            width: (root.isSpeechDetected || root.auraState === "PROCESSING" || root.auraState === "SPEAKING" || root.auraState === "EXECUTING") ? 18 : 12
                            height: (root.isSpeechDetected || root.auraState === "PROCESSING" || root.auraState === "SPEAKING" || root.auraState === "EXECUTING") ? 18 : 12
                            radius: width / 2
                            color: {
                                if (root.auraState === "ERROR") return root.colorError;
                                if (root.isConfirmationPending) return root.colorWarning;
                                if (root.auraState === "EXECUTING") return root.colorSuccess;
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
                    spacing: 4

                    Text {
                        Layout.alignment: Qt.AlignHCenter
                        text: root.auraState
                        font.family: root.defaultFontFamily
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                        font.letterSpacing: 1.5
                        color: {
                            if (root.auraState === "ERROR") return root.colorError;
                            if (root.isConfirmationPending) return root.colorWarning;
                            if (root.auraState === "EXECUTING") return root.colorSuccess;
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

                // Stage 5 Physical On-Screen Confirmation Card
                Rectangle {
                    id: confirmationCard
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 350
                    implicitHeight: confirmCol.implicitHeight + 24
                    visible: root.isConfirmationPending
                    radius: 12
                    color: root.colorSurface
                    border.color: root.colorWarning
                    border.width: 1

                    ColumnLayout {
                        id: confirmCol
                        anchors.fill: parent
                        anchors.margins: 14
                        spacing: 10

                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 8

                            Rectangle {
                                width: 8
                                height: 8
                                radius: 4
                                color: root.colorWarning
                            }

                            Text {
                                text: "CONFIRMATION REQUIRED"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 11
                                font.weight: Font.Bold
                                font.letterSpacing: 1.0
                                color: root.colorWarning
                            }
                        }

                        Text {
                            Layout.fillWidth: true
                            text: root.pendingSummary
                            font.family: root.defaultFontFamily
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            color: root.colorInk
                            wrapMode: Text.WordWrap
                        }

                        Text {
                            Layout.fillWidth: true
                            visible: root.pendingDetails.length > 0 && root.pendingDetails !== "{}"
                            text: root.pendingDetails
                            font.family: root.defaultFontFamily
                            font.pixelSize: 11
                            font.weight: Font.Normal
                            color: root.colorInkMuted
                            wrapMode: Text.WordWrap
                        }

                        // Physical Click Approval Buttons (Spoken words are ignored)
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.topMargin: 4
                            spacing: 10

                            Rectangle {
                                Layout.fillWidth: true
                                height: 32
                                radius: 6
                                color: cancelBtnMouse.containsMouse ? root.colorSurfaceSubtle : root.colorSurface
                                border.color: root.colorBorderSubtle
                                border.width: 1

                                Text {
                                    anchors.centerIn: parent
                                    text: "Cancel"
                                    font.family: root.defaultFontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.Medium
                                    color: root.colorInkMuted
                                }

                                MouseArea {
                                    id: cancelBtnMouse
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
                                height: 32
                                radius: 6
                                color: confirmBtnMouse.containsMouse ? "#2080e0" : root.colorAccent
                                border.color: root.colorAccentActive
                                border.width: 1

                                Text {
                                    anchors.centerIn: parent
                                    text: "Confirm"
                                    font.family: root.defaultFontFamily
                                    font.pixelSize: 12
                                    font.weight: Font.DemiBold
                                    color: "#ffffff"
                                }

                                MouseArea {
                                    id: confirmBtnMouse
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

                // Ephemeral Transcript Display
                Rectangle {
                    Layout.alignment: Qt.AlignHCenter
                    Layout.preferredWidth: 340
                    implicitHeight: transcriptText.implicitHeight + 18
                    visible: root.latestTranscript.length > 0 && root.isAuraActive && !root.isConfirmationPending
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

            // 2. Settings Overlay
            Rectangle {
                anchors.fill: parent
                visible: root.activeOverlay === "SETTINGS"
                color: root.colorSurface
                radius: 12
                border.color: root.colorBorder
                border.width: 1

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 14

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "SETTINGS"
                            font.family: root.defaultFontFamily
                            font.pixelSize: 12
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: root.colorInkMuted
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: "✕"
                            font.pixelSize: 14
                            color: root.colorInkMuted
                            MouseArea {
                                anchors.fill: parent
                                cursorShape: Qt.PointingHandCursor
                                onClicked: root.activeOverlay = ""
                            }
                        }
                    }

                    // Long-Term Memory Switch
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: "Long-Term Memory"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                color: root.colorInk
                            }
                            Text {
                                text: "Save and recall user facts & preferences"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 11
                                color: root.colorInkMuted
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

                    // Reminder Sound Switch
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: "Reminder Sounds"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                color: root.colorInk
                            }
                            Text {
                                text: "Play audible alerts when reminders fire"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 11
                                color: root.colorInkMuted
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

                    // Notification Preview Switch
                    RowLayout {
                        Layout.fillWidth: true
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Text {
                                text: "Notification Previews"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 13
                                font.weight: Font.Medium
                                color: root.colorInk
                            }
                            Text {
                                text: "Show reminder details on notifications"
                                font.family: root.defaultFontFamily
                                font.pixelSize: 11
                                color: root.colorInkMuted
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

            // 3. Memory Management Overlay
            Rectangle {
                anchors.fill: parent
                visible: root.activeOverlay === "MEMORIES"
                color: root.colorSurface
                radius: 12
                border.color: root.colorBorder
                border.width: 1

                ListModel {
                    id: memoryListModel
                }

                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 16
                    spacing: 12

                    RowLayout {
                        Layout.fillWidth: true
                        Text {
                            text: "SAVED MEMORIES"
                            font.family: root.defaultFontFamily
                            font.pixelSize: 12
                            font.weight: Font.Bold
                            font.letterSpacing: 1.0
                            color: root.colorInkMuted
                        }
                        Item { Layout.fillWidth: true }
                        Text {
                            text: "✕"
                            font.pixelSize: 14
                            color: root.colorInkMuted
                            MouseArea {
                                anchors.fill: parent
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
                            implicitHeight: memCol.implicitHeight + 16
                            radius: 8
                            color: root.colorSurfaceSubtle
                            border.color: root.colorBorderSubtle
                            border.width: 1

                            RowLayout {
                                id: memCol
                                anchors.fill: parent
                                anchors.margins: 10
                                spacing: 8

                                ColumnLayout {
                                    Layout.fillWidth: true
                                    spacing: 2

                                    RowLayout {
                                        spacing: 6
                                        Rectangle {
                                            height: 16
                                            width: catTxt.implicitWidth + 8
                                            radius: 4
                                            color: root.colorBorder
                                            Text {
                                                id: catTxt
                                                anchors.centerIn: parent
                                                text: model.category
                                                font.family: root.defaultFontFamily
                                                font.pixelSize: 9
                                                font.weight: Font.Bold
                                                color: root.colorAccentActive
                                            }
                                        }

                                        Text {
                                            text: model.topic
                                            font.family: root.defaultFontFamily
                                            font.pixelSize: 12
                                            font.weight: Font.DemiBold
                                            color: root.colorInk
                                        }
                                    }

                                    Text {
                                        Layout.fillWidth: true
                                        text: model.value
                                        font.family: root.defaultFontFamily
                                        font.pixelSize: 11
                                        color: root.colorInkMuted
                                        wrapMode: Text.WordWrap
                                    }
                                }

                                Text {
                                    text: "🗑"
                                    font.pixelSize: 13
                                    MouseArea {
                                        anchors.fill: parent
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
                        text: "No saved memories found."
                        font.family: root.defaultFontFamily
                        font.pixelSize: 12
                        color: root.colorInkDim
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
