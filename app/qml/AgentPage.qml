import QtQuick
import QtQuick.Controls
import QtQuick.Controls.impl
import QtQuick.Layouts

Column {
    id: root
    property bool piOpen: false
    property bool toolsOpen: false
    property bool pluginsOpen: false
    property bool desktopOpen: false
    property bool requestHeadersOpen: false
    property real availableHeight: 600
    readonly property bool piExpanded: piOpen || search.text.trim().length > 0
    signal reveal(Item header)
    function openPlugins(identifier, importZip) {
        pluginsOpen = true
        reveal(pluginsHeader)
        if (identifier) pluginManager.selectedId = identifier
        if (importZip) Qt.callLater(() => pluginManager.openImport())
    }
    onPiExpandedChanged: if (piExpanded) backend.piManagement.scan()
    onToolsOpenChanged: reveal(piHeader)
    onRequestHeadersOpenChanged: reveal(desktopHeader)
    spacing: 10

    component SectionHeader: Button {
        id: header
        required property string summary
        required property Component artwork
        required property bool expanded
        width: parent.width
        implicitHeight: Math.max(Theme.control(60), implicitContentHeight + 16)
        leftPadding: 16; rightPadding: 16; topPadding: 8; bottomPadding: 8
        focusPolicy: Qt.StrongFocus
        hoverEnabled: true
        Accessible.name: text
        Accessible.description: summary
        Accessible.checkable: true
        Accessible.checked: expanded
        Keys.onReturnPressed: event => { if (!event.isAutoRepeat) click(); event.accepted = true }
        Keys.onEnterPressed: event => { if (!event.isAutoRepeat) click(); event.accepted = true }
        HoverHandler { cursorShape: Qt.PointingHandCursor }
        background: Rectangle {
            radius: 9
            color: header.hovered ? Theme.hover : Theme.surface
            border.color: header.activeFocus ? Theme.accent : Theme.line
            border.width: header.activeFocus ? 2 : 1
        }
        contentItem: RowLayout {
            spacing: 12
            Loader { sourceComponent: header.artwork; Layout.preferredWidth: Theme.icon(30); Layout.preferredHeight: Theme.icon(30) }
            ColumnLayout {
                Layout.fillWidth: true; spacing: 2
                Text { text: header.text; font.family: Theme.fontFamily; font.pixelSize: Theme.font(14, visible); font.weight: Font.DemiBold; color: Theme.ink }
                Text { text: header.summary; Layout.fillWidth: true; wrapMode: Text.Wrap; font.family: Theme.fontFamily; font.pixelSize: Theme.font(11, visible); color: Theme.muted }
            }
            Glyph { name: "chevron-right"; color: Theme.muted; rotation: header.expanded ? 90 : 0; Layout.preferredWidth: Theme.icon(15); Layout.preferredHeight: width }
        }
    }

    InputField { id: search; objectName: "piSettingsSearch"; width: parent.width; placeholderText: I18n.t("搜索 Pi 配置、工具、扩展…"); onTextChanged: if (text.trim()) root.toolsOpen = false }
    SectionHeader {
        id: piHeader; objectName: "openPiSettingsButton"
        text: "Pi Coding Agent"; summary: "v" + backend.kernelVersion + " · " + I18n.t("能力、扩展、MCP 与运行配置")
        expanded: root.piExpanded
        artwork: Image { source: "../icons/pi.svg"; sourceSize: Qt.size(96,96); fillMode: Image.PreserveAspectFit }
        onClicked: {
            const wasOpen = expanded
            if (search.text.trim()) search.clear()
            root.piOpen = !wasOpen
            if (root.piOpen) root.reveal(piHeader)
        }
    }
    Column {
        id: piSettingsBody
        width: parent.width; visible: root.piExpanded && !root.toolsOpen; spacing: 18
        // The settings page is preloaded. Only marshal the catalog when the
        // visible Pi page is actually searching it.
        readonly property bool searching: visible && search.text.trim().length > 0
        readonly property string resourceSearchText: searching ? JSON.stringify(backend.agentResources) : ""
        readonly property string extensionSearchText: searching ? JSON.stringify(backend.piManagement.extensions) : ""
        ActionButton { anchors.right: parent.right; text: "GitHub"; glyph: "external-link"; quiet: true; onClicked: backend.openPiGithub() }
        SettingsFold {
            objectName: "piFold_kernel"; width: parent.width; title: I18n.t("内核与连接"); expanded: true; query: search.text
            searchTerms: I18n.t("版本 更新 version kernel npm 镜像 网络 证书 registry CA npmrc ") + JSON.stringify(backend.piManagement.npmConfig)
            SettingsFold { objectName: "piFold_version"; width: parent.width; title: I18n.t("版本与更新"); nested: true; expanded: true; query: search.text; searchTerms: I18n.t("version kernel 内核 升级"); PiVersionCard { width: parent.width } }
            SettingsFold { objectName: "piFold_npm"; width: parent.width; title: I18n.t("npm 与网络"); nested: true; query: search.text; searchTerms: I18n.t("镜像 源 证书 registry CA npmrc 连接 ") + JSON.stringify(backend.piManagement.npmConfig); PiNpmSettings { width: parent.width } }
        }
        SettingsFold {
            objectName: "piFold_extensions"; width: parent.width; title: I18n.t("扩展与工具"); query: search.text
            searchTerms: I18n.t("安装 Skills MCP 服务器 builtin extensions 工具 资源 ") + piSettingsBody.extensionSearchText + piSettingsBody.resourceSearchText
            SettingsFold { objectName: "piFold_mcp"; width: parent.width; title: I18n.t("MCP 服务器"); nested: true; query: search.text; searchTerms: I18n.t("builtin:mcp 全局 项目 配置服务器 JSON"); McpSettings { width: parent.width } }
            SettingsFold { objectName: "piFold_tools"; width: parent.width; title: I18n.t("工具与资源"); nested: true; query: search.text; searchTerms: I18n.t("原生 工具 Skills 提示模板 命令 资源 ") + piSettingsBody.resourceSearchText
                SectionCard { width: parent.width; ActionButton { objectName: "openToolCatalogButton"; text: I18n.t("查看工具与资源"); glyph: "layers"; enabled: !backend.piManagement.busy && !backend.kernelBusy; onClicked: root.toolsOpen = true } }
            }
        }
        SettingsFold {
            objectName: "piFold_runtime"; width: parent.width; title: I18n.t("运行与资源"); query: search.text
            searchTerms: I18n.t("上下文 自动压缩 compaction 资源 路径 Skills 提示词 自定义指令 instructions token 回答 上限 运行 ") + I18n.t("会话缓存 后台 空闲 内存 session cache memory ") + [backend.config.agent.agentDir, backend.config.agent.instructions, ...(backend.config.agent.skillPaths || []), ...(backend.config.agent.extensionPaths || [])].join(" ")
            AgentSettings { width: parent.width; query: search.text; enabled: !backend.busy; opacity: enabled ? 1 : 0.6 }
            SettingsFold {
                objectName: "piFold_sessionCache"; width: parent.width; title: I18n.t("会话缓存"); nested: true; query: search.text
                searchTerms: I18n.t("会话缓存 后台 空闲 内存 session cache memory ")
                SessionCacheSettings { width: parent.width }
            }
        }
        SettingsFold {
            objectName: "piFold_management"; width: parent.width; title: I18n.t("管理与恢复"); query: search.text; searchTerms: I18n.t("终端 terminal 恢复出厂 备份 reset 恢复模式")
            SettingsFold { objectName: "piFold_recovery"; width: parent.width; title: I18n.t("终端与恢复"); nested: true; query: search.text; searchTerms: I18n.t("管理 terminal 恢复出厂 备份 reset 恢复模式"); PiKernelManagement { width: parent.width } }
        }

    }
    Column {
        width: parent.width; visible: root.piExpanded && root.toolsOpen; spacing: 14
        RowLayout {
            width: parent.width; spacing: 8
            ActionButton { objectName: "backToPiButton"; text: I18n.t("Pi 配置"); glyph: "arrow-left"; quiet: true; onClicked: root.toolsOpen = false }
            Glyph { name: "chevron-right"; width: Theme.icon(13); height: Theme.icon(13) }
            Text { font.family: Theme.fontFamily; text: I18n.t("工具与资源"); color: Theme.ink; font.pixelSize: Theme.font(14, visible); font.weight: Font.Medium }
            Item { Layout.fillWidth: true }
        }
        ToolCatalog { width: parent.width; height: Math.max(360, root.availableHeight - 64) }
    }
    SectionHeader {
        id: pluginsHeader; objectName: "openDesktopPluginsButton"
        text: I18n.t("Widgets"); summary: I18n.t("管理已安装的 Widgets 和导入包")
        expanded: root.pluginsOpen
        artwork: IconImage { objectName: "pluginManagerArtwork"; source: "../icons/widget-manager.svg"; color: Theme.ink; sourceSize: Qt.size(96,96); fillMode: Image.PreserveAspectFit }
        onClicked: { root.pluginsOpen = !root.pluginsOpen; if (root.pluginsOpen) root.reveal(pluginsHeader) }
    }
    DesktopPluginsPage {
        id: pluginManager; visible: root.pluginsOpen; width: parent.width
        height: Math.max(300, root.availableHeight - pluginsHeader.height - root.spacing)
    }
    SectionHeader {
        id: desktopHeader; objectName: "openUmekoDesktopSettingsButton"
        text: "Umeko Desktop"; summary: I18n.t("桌面行为、浏览器和自定义请求")
        expanded: root.desktopOpen
        artwork: CharacterArt {
            objectName: "umekoDesktopSettingsArtwork"; fallbackSource: "../icons/app.png"
            artwork: Character.personalityEnabled ? fallbackSource : Character.asset("avatarSmile", fallbackSource)
            sourceSize: Qt.size(256,256); fillMode: Image.PreserveAspectFit; mipmap: true
        }
        onClicked: { root.desktopOpen = !root.desktopOpen; if (root.desktopOpen) root.reveal(desktopHeader) }
    }
    Column {
        width: parent.width; visible: root.desktopOpen && !root.requestHeadersOpen; spacing: 14
        DesktopSettings { width: parent.width; onRequestHeadersRequested: root.requestHeadersOpen = true }
    }
    Column {
        objectName: "customRequestsPage"
        width: parent.width; visible: root.desktopOpen && root.requestHeadersOpen; spacing: 14
        RowLayout {
            width: parent.width; spacing: 8
            ActionButton { objectName: "backFromRequestHeaders"; text: "Umeko Desktop"; glyph: "arrow-left"; quiet: true; onClicked: root.requestHeadersOpen = false }
            Glyph { name: "chevron-right"; width: Theme.icon(13); height: Theme.icon(13) }
            Text { Layout.fillWidth: true; text: I18n.t("自定义请求"); color: Theme.ink; font.family: Theme.fontFamily; font.pixelSize: Theme.font(14); font.weight: Font.Medium; elide: Text.ElideRight }
        }
        RequestHeadersSettings { width: parent.width }
    }
    PluginSessionModels { width: parent.width; visible: profiles.length > 0 }
}
