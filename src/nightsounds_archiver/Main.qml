import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 1180
    height: 760
    minimumWidth: 820
    minimumHeight: 560
    visible: true
    title: qsTr("Nightsounds Archiver")
    color: colors.background
    Material.theme: colors.mode === "light" ? Material.Light : Material.Dark
    Material.accent: colors.accent
    Material.background: colors.background
    Material.foreground: colors.foreground

    readonly property var program: backend.selected
    readonly property bool hasSelection: program.id !== undefined
    onClosing: function(close) {
        if (backend.busy) {
            close.accepted = false
            busyDialog.open()
        }
    }

    Shortcut { sequence: "Ctrl+R"; enabled: !backend.busy; onActivated: backend.refresh() }
    Shortcut { sequence: "Ctrl+Q"; onActivated: win.close() }

    component SectionTitle: Label {
        font.pixelSize: 11
        font.bold: true
        font.letterSpacing: 1.3
        color: colors.dark_foreground
    }

    component PrimaryButton: Button {
        id: primary
        contentItem: Label {
            text: primary.text
            font: primary.font
            color: colors.accent_text
            horizontalAlignment: Text.AlignHCenter
            verticalAlignment: Text.AlignVCenter
        }
        background: Rectangle {
            color: colors.accent
            opacity: primary.enabled ? (primary.down ? 0.75 : 1) : 0.45
            radius: 4
        }
    }

    component InfoCard: Rectangle {
        id: infoCard
        property string heading: ""
        property string value: ""
        Layout.fillWidth: true
        implicitHeight: 100
        color: colors.lighter_background
        radius: 4
        ColumnLayout {
            anchors.fill: parent
            anchors.margins: 16
            spacing: 8
            SectionTitle { text: infoCard.heading }
            Label {
                Layout.fillWidth: true
                text: infoCard.value
                color: colors.foreground
                font.pixelSize: 14
                wrapMode: Text.Wrap
            }
            Item { Layout.fillHeight: true }
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        Rectangle {
            Layout.preferredWidth: 310
            Layout.fillHeight: true
            color: colors.dark_background

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 24
                spacing: 12

                Label {
                    text: qsTr("NIGHT / SOUNDS")
                    color: colors.accent
                    font.pixelSize: 12
                    font.bold: true
                    font.letterSpacing: 2
                }
                Label {
                    text: qsTr("Archiver")
                    font.pixelSize: 29
                    font.bold: true
                }
                Label {
                    Layout.fillWidth: true
                    text: qsTr("A quieter place for every broadcast.")
                    color: colors.dark_foreground
                    font.pixelSize: 13
                    wrapMode: Text.Wrap
                }
                Item { Layout.preferredHeight: 20 }
                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: qsTr("BROADCASTS"); Layout.fillWidth: true }
                    Label { text: backend.programs.length; color: colors.dark_foreground }
                }
                Rectangle {
                    Layout.fillWidth: true
                    Layout.preferredHeight: 1
                    color: colors.selection
                }
                Item {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    ListView {
                        id: list
                        anchors.fill: parent
                        clip: true
                        spacing: 5
                        model: backend.programs
                        delegate: Rectangle {
                            required property var modelData
                            width: list.width
                            height: 66
                            radius: 4
                            color: win.hasSelection && win.program.id === modelData.id
                                   ? colors.selection : "transparent"
                            Column {
                                anchors.fill: parent
                                anchors.leftMargin: 12
                                anchors.rightMargin: 12
                                anchors.verticalCenter: parent.verticalCenter
                                spacing: 4
                                Label {
                                    width: parent.width
                                    text: modelData.title
                                    elide: Text.ElideRight
                                    font.bold: true
                                    font.pixelSize: 14
                                }
                                Label {
                                    text: modelData.broadcast_date
                                    color: colors.dark_foreground
                                    font.pixelSize: 12
                                }
                            }
                            MouseArea { anchors.fill: parent; onClicked: backend.select(modelData.id) }
                        }
                        ScrollBar.vertical: ScrollBar {}
                    }
                    Label {
                        anchors.centerIn: parent
                        width: parent.width - 24
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        visible: backend.programs.length === 0
                        color: colors.dark_foreground
                        text: qsTr("Your library is empty.\nCheck the site to get started.")
                    }
                }
                PrimaryButton {
                    Layout.fillWidth: true
                    text: backend.busy ? qsTr("Working…") : qsTr("Check for broadcasts")
                    enabled: !backend.busy
                    onClicked: backend.refresh()
                }
                Label {
                    Layout.fillWidth: true
                    text: qsTr("Ctrl+R to refresh")
                    color: colors.dark_foreground
                    font.pixelSize: 11
                    horizontalAlignment: Text.AlignHCenter
                }
            }
        }

        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 40
                spacing: 18

                RowLayout {
                    Layout.fillWidth: true
                    SectionTitle { text: qsTr("YOUR LIBRARY"); Layout.fillWidth: true }
                    Label {
                        text: backend.busy ? qsTr("IN PROGRESS") : qsTr("LOCAL CATALOG")
                        color: colors.accent
                        font.pixelSize: 11
                        font.bold: true
                        font.letterSpacing: 1
                    }
                }
                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: colors.selection }

                StackLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: win.hasSelection ? 1 : 0
                    Item {
                        Column {
                            anchors.centerIn: parent
                            width: Math.min(parent.width, 420)
                            spacing: 12
                            Label {
                                width: parent.width
                                text: qsTr("A home for the voices\nworth keeping.")
                                font.pixelSize: 32
                                font.bold: true
                                wrapMode: Text.Wrap
                                horizontalAlignment: Text.AlignHCenter
                            }
                            Label {
                                width: parent.width
                                text: qsTr("Check for available broadcasts, then choose one to download and transcribe.")
                                color: colors.dark_foreground
                                wrapMode: Text.Wrap
                                horizontalAlignment: Text.AlignHCenter
                                lineHeight: 1.3
                            }
                        }
                    }
                    Flickable {
                        id: details
                        clip: true
                        contentWidth: width
                        contentHeight: detailColumn.implicitHeight
                        ScrollBar.vertical: ScrollBar {}
                        ColumnLayout {
                            id: detailColumn
                            width: details.width
                            spacing: 16
                            Item { Layout.preferredHeight: 12 }
                            SectionTitle { text: qsTr("BROADCAST · %1").arg(win.program.broadcast_date || "") }
                            Label {
                                Layout.fillWidth: true
                                text: win.program.title || ""
                                font.pixelSize: 36
                                font.bold: true
                                wrapMode: Text.Wrap
                            }
                            Label {
                                Layout.fillWidth: true
                                text: qsTr("With Bill Pearce")
                                color: colors.dark_foreground
                                font.pixelSize: 15
                            }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 10
                                PrimaryButton {
                                    text: win.program.audio_path ? qsTr("Audio downloaded") : qsTr("Download audio")
                                    enabled: !backend.busy && !win.program.audio_path
                                    onClicked: backend.download_selected()
                                }
                                Button {
                                    id: transcribeButton
                                    text: backend.transcribing ? qsTr("Transcribing…") :
                                          win.program.transcript ? qsTr("Transcript saved") : qsTr("Transcribe")
                                    enabled: !backend.busy && !!win.program.audio_path && !win.program.transcript
                                    onClicked: backend.transcribe_selected()
                                    contentItem: Item {
                                        implicitWidth: transcriptionContent.implicitWidth
                                        implicitHeight: transcriptionContent.implicitHeight
                                        Row {
                                            id: transcriptionContent
                                            anchors.centerIn: parent
                                            spacing: 8
                                            Canvas {
                                                id: transcriptionSpinner
                                                objectName: "transcriptionSpinner"
                                                width: 18
                                                height: 18
                                                anchors.verticalCenter: parent.verticalCenter
                                                property bool running: backend.transcribing
                                                property color ringColor: colors.accent
                                                visible: running
                                                onRingColorChanged: requestPaint()
                                                onPaint: {
                                                    const ctx = getContext("2d")
                                                    ctx.clearRect(0, 0, width, height)
                                                    ctx.beginPath()
                                                    ctx.arc(width / 2, height / 2, 6, -Math.PI / 2, Math.PI)
                                                    ctx.lineWidth = 2.5
                                                    ctx.lineCap = "round"
                                                    ctx.strokeStyle = ringColor
                                                    ctx.stroke()
                                                }
                                                NumberAnimation on rotation {
                                                    from: 0
                                                    to: 360
                                                    duration: 850
                                                    loops: Animation.Infinite
                                                    running: transcriptionSpinner.running
                                                }
                                            }
                                            Label {
                                                anchors.verticalCenter: parent.verticalCenter
                                                text: transcribeButton.text
                                                color: transcribeButton.enabled ? colors.foreground : colors.dark_foreground
                                            }
                                        }
                                    }
                                }
                                Item { Layout.fillWidth: true }
                            }
                            Item { Layout.preferredHeight: 4 }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 12
                                InfoCard {
                                    heading: qsTr("ORIGINAL AIR DATE")
                                    value: win.program.original_air_date || qsTr("Not established")
                                }
                                InfoCard {
                                    heading: qsTr("MUSIC")
                                    value: win.program.music_status === "unidentified" ? qsTr("Unidentified") :
                                           win.program.music_status === "identified" ? qsTr("Identified") :
                                           qsTr("Not analyzed yet")
                                }
                            }
                            InfoCard {
                                heading: qsTr("TOPIC")
                                value: win.program.topic || qsTr("Not researched yet")
                            }
                            SectionTitle { text: qsTr("TRANSCRIPT") }
                            Rectangle {
                                Layout.fillWidth: true
                                implicitHeight: Math.max(130, transcriptText.implicitHeight + 36)
                                color: colors.lighter_background
                                radius: 4
                                Label {
                                    id: transcriptText
                                    anchors.left: parent.left
                                    anchors.right: parent.right
                                    anchors.top: parent.top
                                    anchors.margins: 18
                                    text: win.program.transcript || qsTr("Download the audio and transcribe it locally to read it here.")
                                    color: win.program.transcript ? colors.foreground : colors.dark_foreground
                                    wrapMode: Text.Wrap
                                    textFormat: Text.PlainText
                                    lineHeight: 1.35
                                }
                            }
                            SectionTitle { text: qsTr("AUDIO SOURCE") }
                            Label {
                                Layout.fillWidth: true
                                text: win.program.audio_url || ""
                                color: colors.dark_foreground
                                font.pixelSize: 12
                                wrapMode: Text.WrapAnywhere
                            }
                        }
                    }
                }
                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: colors.selection }
                Label {
                    Layout.fillWidth: true
                    text: backend.error ? qsTr("Error: %1").arg(backend.error) : backend.status
                    color: backend.error ? colors.red || "#d94b4b" : colors.dark_foreground
                    wrapMode: Text.Wrap
                    font.pixelSize: 12
                }
            }
        }
    }
    Dialog {
        id: busyDialog
        anchors.centerIn: Overlay.overlay
        modal: true
        title: qsTr("Work in progress")
        standardButtons: Dialog.Ok
        contentItem: Item {
            implicitWidth: 360
            implicitHeight: busyMessage.implicitHeight
            Label {
                id: busyMessage
                width: parent.width
                text: qsTr("Please wait for the current operation to finish before closing.")
                wrapMode: Text.Wrap
            }
        }
    }
}
