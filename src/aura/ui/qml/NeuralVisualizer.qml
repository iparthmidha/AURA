import QtQuick
import QtQuick.Layouts

Item {
    id: visualizer

    property string auraState: "INACTIVE"
    property bool isSpeechDetected: false
    property bool isAuraActive: false
    property bool isHovered: coreMouseArea.containsMouse

    signal coreClicked()

    CyberTheme { id: theme }

    // Simulation Clock & Phase
    property real animTime: 0.0
    property real pulsePhase: 0.0
    property real currentEnergy: 0.15

    // Dynamic State Colors
    readonly property color primaryColor: {
        if (auraState === "ERROR") return theme.colorRed;
        if (auraState === "EXECUTING") return theme.colorGreen;
        if (auraState === "PROCESSING") return "#D946EF"; // Electric magenta/purple
        if (auraState === "SPEAKING") return "#F43F5E";   // Vibrant pink
        if (isSpeechDetected || isAuraActive) return "#00F2FE"; // High-glow cyan
        return "#475569";
    }

    readonly property color secondaryColor: {
        if (auraState === "ERROR") return "#FF6B6B";
        if (auraState === "EXECUTING") return "#22D3EE";
        if (auraState === "PROCESSING") return "#8B5CF6"; // Electric violet
        if (auraState === "SPEAKING") return "#A855F7";   // Rich purple
        if (isSpeechDetected) return "#EC4899";          // Hot pink
        if (isAuraActive) return "#9333EA";              // Deep luminous purple
        return "#1E293B";
    }

    readonly property color tertiaryColor: {
        if (auraState === "ERROR") return "#FFA8A8";
        if (auraState === "EXECUTING") return "#34D399";
        if (auraState === "PROCESSING") return "#06B6D4";
        if (auraState === "SPEAKING") return "#FB7185";
        if (isSpeechDetected || isAuraActive) return "#38BDF8";
        return "#0F172A";
    }

    // High-performance 50 FPS Animation Loop
    Timer {
        id: frameTimer
        interval: 20
        running: true
        repeat: true
        onTriggered: {
            var speed = 0.022;
            if (visualizer.auraState === "PROCESSING") speed = 0.060;
            else if (visualizer.auraState === "SPEAKING") speed = 0.045;
            else if (visualizer.isSpeechDetected) speed = 0.050;
            else if (visualizer.isAuraActive) speed = 0.030;
            else speed = 0.012;

            visualizer.animTime += speed;
            visualizer.pulsePhase += speed * 1.8;

            var targetEnergy = 0.15;
            if (visualizer.auraState === "PROCESSING") targetEnergy = 1.0;
            else if (visualizer.auraState === "SPEAKING") targetEnergy = 0.88;
            else if (visualizer.isSpeechDetected) targetEnergy = 0.92;
            else if (visualizer.isAuraActive) targetEnergy = 0.55;

            visualizer.currentEnergy += (targetEnergy - visualizer.currentEnergy) * 0.12;
            orbCanvas.requestPaint();
        }
    }

    // Outer Atmospheric Halo & Glow (Layer 0)
    Rectangle {
        anchors.centerIn: parent
        width: Math.min(parent.width, parent.height) * 0.98
        height: width
        radius: width / 2
        opacity: visualizer.isAuraActive ? 0.45 : 0.15
        color: "transparent"

        gradient: Gradient {
            GradientStop { position: 0.0; color: visualizer.primaryColor }
            GradientStop { position: 0.25; color: visualizer.secondaryColor }
            GradientStop { position: 0.55; color: visualizer.tertiaryColor }
            GradientStop { position: 0.85; color: "#00000000" }
        }

        Behavior on opacity { NumberAnimation { duration: 300 } }
    }

    // 3D Neural Particle Orb & Graphify Neural Network Canvas
    Canvas {
        id: orbCanvas
        anchors.fill: parent
        renderTarget: Canvas.FramebufferObject
        renderStrategy: Canvas.Threaded

        // 3,000 Dynamic 3D Spherical Particles
        property var particles: []
        // 24 Graphify Neural Constellation Nodes around the core
        property var graphNodes: []
        property bool initialized: false

        function initData() {
            // 1. Initialize 3,000 3D Sphere Particles (Vibrant Cyan, Purple, Magenta, Pink, Blue)
            var pts = [];
            var count = 3000;
            var palette = [
                { r: 0, g: 242, b: 254 },   // High-glow Cyan (#00F2FE)
                { r: 168, g: 85, b: 247 },  // Electric Violet (#A855F7)
                { r: 236, g: 72, b: 153 },  // Hot Pink (#EC4899)
                { r: 59, g: 130, b: 246 },  // Radiant Blue (#3B82F6)
                { r: 217, g: 70, b: 239 },  // Luminous Magenta (#D946EF)
                { r: 255, g: 255, b: 255 }  // Pure White core sparks
            ];

            for (var i = 0; i < count; i++) {
                var r = 2.0 * Math.pow(Math.random(), 0.45);
                var theta = Math.random() * Math.PI * 2.0;
                var phi = Math.acos(2.0 * Math.random() - 1.0);

                var x = r * Math.sin(phi) * Math.cos(theta);
                var y = r * Math.sin(phi) * Math.sin(theta);
                var z = r * Math.cos(phi);

                var colorIdx = Math.floor(Math.random() * palette.length);
                var c = palette[colorIdx];

                pts.push({
                    x: x,
                    y: y,
                    z: z,
                    r: c.r,
                    g: c.g,
                    b: c.b,
                    baseSize: (c.r === 255 && c.g === 255) ? (0.6 + Math.random() * 0.8) : (0.9 + Math.random() * 1.6)
                });
            }
            particles = pts;

            // 2. Initialize 24 Graphify Neural Constellation Nodes
            var gNodes = [];
            var numNodes = 24;
            for (var j = 0; j < numNodes; j++) {
                var ring = (j < 10) ? 1 : 2; // Inner orbital (10 nodes), Outer orbital (14 nodes)
                var baseAng = (j / numNodes) * Math.PI * 2.0;
                gNodes.push({
                    ring: ring,
                    baseAngle: baseAng,
                    speed: (ring === 1 ? 0.35 : -0.22) * (0.8 + Math.random() * 0.4),
                    radiusOffset: (Math.random() - 0.5) * 20,
                    phase: Math.random() * Math.PI * 2.0,
                    pulseSpeed: 1.5 + Math.random() * 1.5
                });
            }
            graphNodes = gNodes;

            initialized = true;
        }

        Component.onCompleted: {
            initData();
        }

        onPaint: {
            if (!initialized) initData();
            var ctx = getContext("2d");
            ctx.clearRect(0, 0, width, height);

            var cx = width / 2.0;
            var cy = height / 2.0;
            var maxDim = Math.min(width, height);
            var baseRadius = maxDim * 0.22;
            var time = visualizer.animTime;
            var energy = visualizer.currentEnergy;

            // ====================================================
            // A. GRAPHIFY NEURAL NETWORK NODES & SYNAPTIC LINKS
            // ====================================================
            var rInner = maxDim * (0.34 + 0.05 * Math.sin(time * 1.5) * energy);
            var rOuter = maxDim * (0.45 + 0.08 * Math.sin(time * 1.2 + 1.0) * energy);

            var computedGraph = [];
            for (var k = 0; k < graphNodes.length; k++) {
                var gn = graphNodes[k];
                var bR = gn.ring === 1 ? rInner : rOuter;
                var curAngle = gn.baseAngle + gn.speed * time * 0.6;
                var wobble = Math.sin(time * gn.pulseSpeed + gn.phase) * (4 + 10 * energy);
                var curR = bR + gn.radiusOffset + wobble;

                var nx = cx + curR * Math.cos(curAngle);
                var ny = cy + curR * Math.sin(curAngle);
                computedGraph.push({ x: nx, y: ny, ring: gn.ring, phase: gn.phase });
            }

            // Draw Graphify Synaptic Link Lines (Edges)
            ctx.lineWidth = 1.0;
            var linkMaxDist = maxDim * (0.28 + 0.15 * energy);

            for (var a = 0; a < computedGraph.length; a++) {
                for (var b = a + 1; b < computedGraph.length; b++) {
                    var dx = computedGraph[a].x - computedGraph[b].x;
                    var dy = computedGraph[a].y - computedGraph[b].y;
                    var dist = Math.sqrt(dx * dx + dy * dy);

                    if (dist < linkMaxDist) {
                        var alpha = (1.0 - dist / linkMaxDist) * (visualizer.isAuraActive ? (0.15 + 0.40 * energy) : 0.08);
                        ctx.beginPath();
                        ctx.strokeStyle = (a % 2 === 0) ? visualizer.primaryColor : visualizer.secondaryColor;
                        ctx.globalAlpha = alpha;
                        ctx.moveTo(computedGraph[a].x, computedGraph[a].y);
                        ctx.lineTo(computedGraph[b].x, computedGraph[b].y);
                        ctx.stroke();

                        // Data Energy Pulse along active link
                        if (visualizer.isAuraActive && (a + b) % 3 === 0) {
                            var pulseT = (Math.sin(time * 2.5 + computedGraph[a].phase) + 1.0) * 0.5;
                            var px = computedGraph[a].x + (computedGraph[b].x - computedGraph[a].x) * pulseT;
                            var py = computedGraph[a].y + (computedGraph[b].y - computedGraph[a].y) * pulseT;

                            ctx.beginPath();
                            ctx.fillStyle = visualizer.primaryColor;
                            ctx.globalAlpha = alpha * 2.0;
                            ctx.arc(px, py, 1.8, 0, Math.PI * 2);
                            ctx.fill();
                        }
                    }
                }

                // Spoke lines connecting inner nodes directly to the core
                if (computedGraph[a].ring === 1) {
                    ctx.beginPath();
                    ctx.strokeStyle = visualizer.secondaryColor;
                    ctx.globalAlpha = visualizer.isAuraActive ? (0.10 + 0.25 * energy) : 0.04;
                    ctx.moveTo(cx, cy);
                    ctx.lineTo(computedGraph[a].x, computedGraph[a].y);
                    ctx.stroke();
                }
            }

            // Draw Graph Nodes (Constellation Dots)
            for (var m = 0; m < computedGraph.length; m++) {
                var gNode = computedGraph[m];
                var nSize = (gNode.ring === 1 ? 3.0 : 2.2) * (1.0 + 0.4 * energy);
                ctx.beginPath();
                ctx.arc(gNode.x, gNode.y, nSize, 0, Math.PI * 2);
                ctx.fillStyle = (m % 2 === 0) ? visualizer.primaryColor : visualizer.secondaryColor;
                ctx.globalAlpha = visualizer.isAuraActive ? (0.60 + 0.40 * energy) : 0.20;
                ctx.fill();

                // Outer Node Glow Halo
                if (visualizer.isAuraActive && energy > 0.2) {
                    ctx.beginPath();
                    ctx.arc(gNode.x, gNode.y, nSize * 2.2, 0, Math.PI * 2);
                    ctx.strokeStyle = visualizer.primaryColor;
                    ctx.globalAlpha = 0.25 * energy;
                    ctx.lineWidth = 1;
                    ctx.stroke();
                }
            }

            // ====================================================
            // B. ROTATING ORBITAL RETICLE RINGS (HUD Layer)
            // ====================================================
            var ringAlpha = visualizer.isAuraActive ? (0.18 + 0.20 * energy) : 0.08;
            ctx.lineWidth = 1.0;

            // Reticle Ring 1 (Inner Cyan)
            ctx.beginPath();
            ctx.strokeStyle = visualizer.primaryColor;
            ctx.globalAlpha = ringAlpha;
            var ang1 = time * 0.35;
            ctx.arc(cx, cy, maxDim * 0.29, ang1, ang1 + 2.4);
            ctx.stroke();

            ctx.beginPath();
            ctx.arc(cx, cy, maxDim * 0.29, ang1 + Math.PI, ang1 + Math.PI + 2.4);
            ctx.stroke();

            // Reticle Ring 2 (Outer Purple/Magenta)
            ctx.beginPath();
            ctx.strokeStyle = visualizer.secondaryColor;
            ctx.globalAlpha = ringAlpha * 0.85;
            var ang2 = -time * 0.25;
            ctx.arc(cx, cy, maxDim * 0.41, ang2, ang2 + 1.8);
            ctx.stroke();

            ctx.beginPath();
            ctx.arc(cx, cy, maxDim * 0.41, ang2 + Math.PI, ang2 + Math.PI + 1.8);
            ctx.stroke();

            // Reticle Hairline Crosshairs
            ctx.beginPath();
            ctx.strokeStyle = visualizer.primaryColor;
            ctx.globalAlpha = ringAlpha * 0.6;
            ctx.moveTo(cx - maxDim * 0.45, cy);
            ctx.lineTo(cx + maxDim * 0.45, cy);
            ctx.moveTo(cx, cy - maxDim * 0.45);
            ctx.lineTo(cx, cy + maxDim * 0.45);
            ctx.stroke();

            // ====================================================
            // C. LUMINOUS REACTOR CORE GLOW (Rich Multi-Stage Sphere)
            // ====================================================
            var coreScale = 1.0 + Math.sin(time * 2.2) * 0.06 + 0.20 * energy;
            var coreRadius = baseRadius * 0.65 * coreScale;
            var coreGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, coreRadius);

            if (visualizer.auraState === "ERROR") {
                coreGrad.addColorStop(0.0, "rgba(255, 100, 100, 0.70)");
                coreGrad.addColorStop(0.35, "rgba(220, 38, 38, 0.35)");
                coreGrad.addColorStop(0.70, "rgba(147, 0, 10, 0.15)");
            } else if (visualizer.auraState === "PROCESSING") {
                coreGrad.addColorStop(0.0, "rgba(236, 72, 153, 0.75)");
                coreGrad.addColorStop(0.35, "rgba(168, 85, 247, 0.45)");
                coreGrad.addColorStop(0.70, "rgba(111, 0, 190, 0.20)");
            } else if (visualizer.auraState === "SPEAKING") {
                coreGrad.addColorStop(0.0, "rgba(251, 113, 133, 0.70)");
                coreGrad.addColorStop(0.35, "rgba(244, 63, 94, 0.40)");
                coreGrad.addColorStop(0.70, "rgba(168, 85, 247, 0.15)");
            } else if (visualizer.isAuraActive) {
                coreGrad.addColorStop(0.0, "rgba(138, 235, 255, 0.75)");
                coreGrad.addColorStop(0.30, "rgba(34, 211, 238, 0.45)");
                coreGrad.addColorStop(0.65, "rgba(147, 51, 234, 0.20)");
            } else {
                coreGrad.addColorStop(0.0, "rgba(100, 116, 139, 0.35)");
                coreGrad.addColorStop(0.50, "rgba(30, 41, 59, 0.15)");
            }
            coreGrad.addColorStop(1.0, "rgba(0, 0, 0, 0)");

            ctx.globalAlpha = 1.0;
            ctx.fillStyle = coreGrad;
            ctx.beginPath();
            ctx.arc(cx, cy, coreRadius, 0, Math.PI * 2);
            ctx.fill();

            // ====================================================
            // D. 3D NEURAL PARTICLE CLOUD (3,000 High-Luminosity Points)
            // ====================================================
            var rotY = time * 0.38;
            var rotZ = time * 0.20;
            var cosY = Math.cos(rotY), sinY = Math.sin(rotY);
            var cosZ = Math.cos(rotZ), sinZ = Math.sin(rotZ);
            var cameraZ = 5.0;
            var globalScale = 1.0 + Math.sin(time * 2.0) * 0.05 + 0.12 * energy;

            var baseAlpha = visualizer.isAuraActive ? (0.80 + 0.20 * energy) : 0.35;

            for (var i = 0; i < particles.length; i++) {
                var p = particles[i];

                // Y-axis rotation
                var x1 = p.x * cosY + p.z * sinY;
                var z1 = -p.x * sinY + p.z * cosY;

                // Z-axis rotation
                var y2 = p.y * cosZ - x1 * sinZ;
                var x2 = p.y * sinZ + x1 * cosZ;
                var z2 = z1;

                // Perspective projection
                var pScale = cameraZ / (cameraZ + z2);
                if (pScale <= 0) continue;

                var screenX = cx + x2 * pScale * baseRadius * globalScale;
                var screenY = cy + y2 * pScale * baseRadius * globalScale;
                var dotSize = p.baseSize * pScale * (1.0 + 0.6 * energy);

                // Alpha based on depth
                var depthAlpha = Math.max(0.15, Math.min(1.0, (z2 + 2.6) / 5.2)) * baseAlpha;

                ctx.beginPath();
                ctx.arc(screenX, screenY, dotSize, 0, Math.PI * 2);

                if (visualizer.auraState === "ERROR") {
                    ctx.fillStyle = "rgba(255, 110, 110, " + depthAlpha + ")";
                } else if (visualizer.auraState === "EXECUTING") {
                    ctx.fillStyle = (i % 2 === 0) ? ("rgba(0, 255, 157, " + depthAlpha + ")") : ("rgba(34, 211, 238, " + depthAlpha + ")");
                } else {
                    ctx.fillStyle = "rgba(" + p.r + ", " + p.g + ", " + p.b + ", " + depthAlpha + ")";
                }
                ctx.fill();
            }

            // ====================================================
            // E. SPEAKING SOUNDWAVE SHOCKWAVES (Outward Ripples)
            // ====================================================
            if (visualizer.auraState === "SPEAKING" || visualizer.isSpeechDetected) {
                var shockwaveR = (time * 85.0) % (maxDim * 0.49);
                var waveAlpha = Math.max(0.0, 1.0 - shockwaveR / (maxDim * 0.49)) * 0.70;
                ctx.beginPath();
                ctx.arc(cx, cy, shockwaveR, 0, Math.PI * 2);
                ctx.strokeStyle = visualizer.primaryColor;
                ctx.globalAlpha = waveAlpha;
                ctx.lineWidth = 1.8;
                ctx.stroke();
            }

            ctx.globalAlpha = 1.0;
        }
    }

    // ====================================================
    // F. CENTRAL INTERACTIVE TRIGGER (Crystal Clear Core Button)
    // ====================================================
    Rectangle {
        id: coreButton
        anchors.centerIn: parent
        width: 88
        height: 88
        radius: 44
        color: visualizer.isHovered ? (visualizer.isAuraActive ? "#36121C" : "#0C2A3E") : "transparent"
        border.color: visualizer.isHovered ? Qt.lighter(visualizer.primaryColor, 1.4) : (visualizer.isAuraActive ? visualizer.primaryColor : "transparent")
        border.width: visualizer.isHovered ? 2 : 1

        Behavior on color { ColorAnimation { duration: 150 } }
        Behavior on border.color { ColorAnimation { duration: 150 } }

        // Center Pulsing Pip
        Rectangle {
            anchors.centerIn: parent
            width: (visualizer.isSpeechDetected || visualizer.auraState === "PROCESSING" || visualizer.auraState === "SPEAKING") ? 28 : 22
            height: width
            radius: width / 2
            color: visualizer.primaryColor
            opacity: visualizer.isAuraActive ? 0.95 : 0.50

            Behavior on width { NumberAnimation { duration: 160 } }
            Behavior on color { ColorAnimation { duration: 200 } }

            Rectangle {
                anchors.centerIn: parent
                width: parent.width + 14
                height: width
                radius: width / 2
                color: "transparent"
                border.color: visualizer.primaryColor
                border.width: 1.5
                opacity: visualizer.isAuraActive ? (0.4 + 0.4 * Math.sin(visualizer.pulsePhase * 2.0)) : 0.0
            }

            Text {
                anchors.centerIn: parent
                text: visualizer.isAuraActive ? "⚡" : "⏻"
                font.pixelSize: 12
                color: "#FFFFFF"
            }
        }

        MouseArea {
            id: coreMouseArea
            anchors.fill: parent
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: visualizer.coreClicked()
        }
    }
}
