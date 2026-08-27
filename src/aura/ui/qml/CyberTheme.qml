import QtQuick

QtObject {
    id: theme

    // Deep Void & Atmospheric Surfaces (Stitch Design)
    readonly property color deepVoid: "#050505"
    readonly property color surfaceLowest: "#0E0E0E"
    readonly property color surfaceLow: "#1C1B1B"
    readonly property color surfaceContainer: "#201F1F"
    readonly property color surfaceHigh: "#2A2A2A"
    readonly property color surfaceHighest: "#353534"
    readonly property color surfaceBright: "#3A3939"
    readonly property color onSurface: "#E5E2E1"
    readonly property color onSurfaceVariant: "#BBC9CD"
    readonly property color pureWhite: "#FFFFFF"

    // Background & Canvas (Backward-Compatible)
    readonly property color colorCanvas: "#050505"
    readonly property color colorCanvasSubtle: "#0A0A0A"
    readonly property color colorGridLine: "#141A26"

    // Glass Surface Hierarchy (HUD Glassmorphism)
    readonly property color colorGlassSurface: "#0E0E0E"
    readonly property color colorGlassSurfaceTrans: "#B80E0E0E" // ~72% opacity
    readonly property color colorGlassSurfaceHover: "#D01A1A1A" // ~82% opacity
    readonly property color colorGlassSurfaceActive: "#E5252525"

    // Borders & Dividers (Stitch Hairline HUD borders)
    readonly property color hudBorder: "#1AFFFFFF" // 10% white
    readonly property color hudBorderMedium: "#26FFFFFF" // 15% white
    readonly property color hudBorderBright: "#40FFFFFF" // 25% white
    readonly property color colorBorder: "#1AFFFFFF"
    readonly property color colorBorderSubtle: "#26FFFFFF"
    readonly property color colorBorderGlow: "#4022D3EE"
    readonly property color colorBorderPurple: "#40DDB7FF"

    // Luminous Accents (Stitch Palette)
    readonly property color primaryCyan: "#8AEBFF"
    readonly property color primaryContainer: "#22D3EE"
    readonly property color primaryFixed: "#A2EEFF"
    readonly property color primaryFixedDim: "#2FD9F4"
    readonly property color onPrimary: "#00363E"
    readonly property color cyanGlow: "#6622D3EE"

    readonly property color secondaryPurple: "#DDB7FF"
    readonly property color secondaryContainer: "#6F00BE"
    readonly property color secondaryFixed: "#F0DBFF"
    readonly property color onSecondary: "#490080"
    readonly property color purpleGlow: "#66DDB7FF"

    readonly property color tertiaryPink: "#FFD0E3"
    readonly property color tertiaryContainer: "#FFA6CF"
    readonly property color tertiaryFixed: "#FFD8E7"
    readonly property color onTertiary: "#620040"
    readonly property color pinkGlow: "#66FFD0E3"

    readonly property color electricBlue: "#4338CA"
    readonly property color pureBlue: "#0088FF"

    readonly property color colorCyan: "#8AEBFF"
    readonly property color colorCyanGlow: "#6622D3EE"
    readonly property color colorPurple: "#DDB7FF"
    readonly property color colorPurpleGlow: "#66DDB7FF"
    readonly property color colorPink: "#FFD0E3"
    readonly property color colorPinkGlow: "#66FFD0E3"
    readonly property color colorGreen: "#00FF9D"
    readonly property color colorGreenGlow: "#6600FF9D"
    readonly property color colorAmber: "#F59E0B"
    readonly property color colorAmberGlow: "#66F59E0B"
    readonly property color colorRed: "#FFB4AB"
    readonly property color colorRedContainer: "#93000A"
    readonly property color colorRedGlow: "#66FFB4AB"

    // Typography Colors
    readonly property color colorInk: "#E5E2E1"
    readonly property color colorInkMuted: "#BBC9CD"
    readonly property color colorInkDim: "#64748B"
    readonly property color colorInkAccent: "#8AEBFF"

    // Font Families
    readonly property string fontDisplay: "Inter, Segoe UI, -apple-system, sans-serif"
    readonly property string fontSans: "Inter, Segoe UI, -apple-system, sans-serif"
    readonly property string fontMono: "JetBrains Mono, Cascadia Code, Consolas, Courier New, monospace"

    // Radii (Stitch Subtle 0.25rem - 0.5rem)
    readonly property real radiusSm: 4
    readonly property real radiusMd: 8
    readonly property real radiusLg: 12
    readonly property real radiusXl: 16
    readonly property real radiusFull: 9999
}
